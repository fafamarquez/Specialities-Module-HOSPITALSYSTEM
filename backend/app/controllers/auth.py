# -*- coding: utf-8 -*-
"""AuthController: inicio de sesión con JWT (RT-8) y renovación de sesión (RNF-3)."""
from flask import g
from flask_smorest import Blueprint
from app.db import db
from app.errores import NegocioError
from app.schemas import Login
from app.security import emitir_token, verificar_contrasena, requiere, ESPECIALISTA, RESIDENTE, PACIENTE, RECEPCION, ADMIN, DOCENTE
from app.util import fila

blp = Blueprint("auth", __name__, url_prefix="/api/auth", description="AuthController — sesión y token")


@blp.route("/login", methods=["POST"])
@blp.arguments(Login)
def login(d):
    from app.models.tablas import Usuario, Rol
    u = Usuario.query.filter_by(correo=d["correo"].lower()).first()
    if u is None or not u.activo or not verificar_contrasena(u.hash_contrasena, d["contrasena"]):
        raise NegocioError("ERR-01")
    rol = db.session.get(Rol, u.id_rol).nombre
    return {"token": emitir_token(u, rol), "rol": rol, "id_usuario": u.id_usuario}


@blp.route("/refresh", methods=["POST"])
@requiere(ESPECIALISTA, DOCENTE, RESIDENTE, PACIENTE, RECEPCION, ADMIN)
def refresh():
    return {"token": emitir_token(g.usuario, g.rol), "rol": g.rol}


@blp.route("/yo", methods=["GET"])
@requiere(ESPECIALISTA, DOCENTE, RESIDENTE, PACIENTE, RECEPCION, ADMIN)
def yo():
    from app.models.tablas import Medico, Residente, Paciente
    perfil = None
    for modelo in (Medico, Residente, Paciente):
        p = modelo.query.filter_by(id_usuario=g.usuario.id_usuario).first()
        if p:
            perfil = fila(p)
    return {"usuario": fila(g.usuario, excluir=("hash_contrasena",)), "rol": g.rol, "perfil": perfil}
