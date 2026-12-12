# -*- coding: utf-8 -*-
"""Autenticación (JWT), contraseñas con Argon2id (RT-9) y control de acceso por roles (RNF-1, RT-8)."""
import datetime as dt
from functools import wraps
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from flask import request, g
from app.config import Configuracion
from app.errores import NegocioError

_ph = PasswordHasher()   # Argon2id con sal individual por defecto

ESPECIALISTA, DOCENTE, RESIDENTE, PACIENTE, RECEPCION, ADMIN = "ESPECIALISTA", "DOCENTE", "RESIDENTE", "PACIENTE", "RECEPCION", "ADMINISTRADOR"


def hash_contrasena(texto):
    return _ph.hash(texto)


def verificar_contrasena(hash_guardado, texto):
    try:
        return _ph.verify(hash_guardado, texto)
    except (VerifyMismatchError, InvalidHashError):
        return False


def emitir_token(usuario, rol):
    cfg = Configuracion.get_instancia()
    ahora = dt.datetime.now(dt.timezone.utc)
    datos = {"sub": str(usuario.id_usuario), "rol": rol, "iat": ahora, "exp": ahora + dt.timedelta(minutes=cfg.jwt_minutos)}
    return jwt.encode(datos, cfg.jwt_secreto, algorithm="HS256")


def _usuario_actual():
    if request.environ.get("especialidades.usuario") is not None:      # caché por petición
        g.usuario, g.rol = request.environ["especialidades.usuario"]
        return g.usuario
    from app.models.tablas import Usuario, Rol
    from app.db import db
    cab = request.headers.get("Authorization", "")
    if not cab.startswith("Bearer "):
        raise NegocioError("ERR-01")
    try:
        datos = jwt.decode(cab[7:], Configuracion.get_instancia().jwt_secreto, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise NegocioError("ERR-01")
    u = db.session.get(Usuario, int(datos["sub"]))
    if u is None or not u.activo:
        raise NegocioError("ERR-01")
    g.usuario = u
    g.rol = db.session.get(Rol, u.id_rol).nombre
    request.environ["especialidades.usuario"] = (u, g.rol)
    return u


def requiere(*roles):
    """Decorador: exige sesión válida y uno de los roles indicados. DOCENTE equivale a un especialista con es_docente."""
    def deco(f):
        @wraps(f)
        def envoltura(*a, **k):
            _usuario_actual()
            rol = ESPECIALISTA if g.rol == DOCENTE else g.rol
            if rol in roles:
                pass
            elif rol == ESPECIALISTA and DOCENTE in roles:
                m = medico_actual(obligatorio=False)
                if m is None or not m.es_docente:
                    _denegar()
            else:
                _denegar()
            return f(*a, **k)
        return envoltura
    return deco


def _denegar():
    from app.services.bitacora import registrar
    registrar("INTENTO_DENEGADO", "endpoint", request.path, commit=True)
    if g.rol == RESIDENTE and request.method != "GET":
        raise NegocioError("ERR-21")          # RN-12: perfil de solo lectura
    raise NegocioError("ERR-02")


def medico_actual(obligatorio=True):
    from app.models.tablas import Medico
    m = Medico.query.filter_by(id_usuario=g.usuario.id_usuario).first()
    if (m is None or m.fecha_baja is not None) and obligatorio:
        raise NegocioError("ERR-02")
    return m


def residente_actual():
    from app.models.tablas import Residente
    r = Residente.query.filter_by(id_usuario=g.usuario.id_usuario).first()
    if r is None or r.fecha_baja is not None:
        raise NegocioError("ERR-02")
    return r


def paciente_actual():
    from app.models.tablas import Paciente
    p = Paciente.query.filter_by(id_usuario=g.usuario.id_usuario).first()
    if p is None:
        raise NegocioError("ERR-02")
    return p


def requiere_modulo(*modulos):
    """Para llamadas de los módulos hermanos: cabecera X-API-Key configurada en API_KEYS."""
    def deco(f):
        @wraps(f)
        def envoltura(*a, **k):
            mod = Configuracion.get_instancia().api_keys.get(request.headers.get("X-API-Key", ""))
            if mod is None or mod not in modulos:
                raise NegocioError("ERR-02")
            g.modulo = mod
            return f(*a, **k)
        return envoltura
    return deco
