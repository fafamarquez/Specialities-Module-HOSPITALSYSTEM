# -*- coding: utf-8 -*-
"""AdminController: catálogo de especialidades y tarifas (CU-18), médicos (CU-19) y disponibilidad (CU-20)."""
import datetime as dt
from flask import g
from flask_smorest import Blueprint
from sqlalchemy import func
from app.controllers import obtener, validar_tarifa
from app.db import db
from app.errores import NegocioError, mensaje
from app.models.dominio import id_estado, CitaMixin
from app.schemas import (EspecialidadIn, EspecialidadCambio, TarifaIn, TarifaHospIn, TarifaCamaIn, ProcedimientoIn, MedicoIn, MedicoCambio,
                         AusenciaIn, DisponibilidadQuery)
from app.security import requiere, hash_contrasena, medico_actual, ADMIN, ESPECIALISTA, RECEPCION
from app.services import disponibilidad as disp
from app.services.bitacora import registrar
from app.services.reasignador import ReasignadorCitas
from app.util import fila, filas, ahora, hoy, nombre_completo

blp = Blueprint("admin", __name__, url_prefix="/api", description="AdminController — especialidades, tarifas, médicos y disponibilidad")


def _T():
    from app.models import tablas as T
    return T


def _tarifa_vigente(id_especialidad):
    T = _T()
    t = T.TarifaConsulta.query.filter(T.TarifaConsulta.id_especialidad == id_especialidad, T.TarifaConsulta.vigente_desde <= hoy()) \
        .order_by(T.TarifaConsulta.vigente_desde.desc()).first()
    return t


def _compromisos_futuros(ids_medicos):
    """Citas activas y cirugías vigentes futuras (RN-18, ERR-24)."""
    T = _T()
    if not ids_medicos:
        return 0
    activos = [id_estado("estado_cita", n) for n in CitaMixin.ACTIVAS]
    citas = T.Cita.query.filter(T.Cita.id_medico.in_(ids_medicos), T.Cita.inicio > ahora(), T.Cita.id_estado_cita.in_(activos)).count()
    cir = db.session.query(T.ProgramacionQuirofano).join(T.SolicitudQuirofano, T.SolicitudQuirofano.id_solicitud == T.ProgramacionQuirofano.id_solicitud) \
        .filter(T.SolicitudQuirofano.id_medico.in_(ids_medicos), T.ProgramacionQuirofano.vigente.is_(True), T.ProgramacionQuirofano.inicio > ahora()).count()
    return citas + cir


# ------------------------------------------------------------------ especialidades (RF-7, RF-8)
@blp.route("/especialidades", methods=["GET"])
@requiere(ADMIN, ESPECIALISTA, RECEPCION)
def listar_especialidades():
    T = _T()
    out = []
    for e in T.Especialidad.query.order_by(T.Especialidad.nombre).all():
        t = _tarifa_vigente(e.id_especialidad)
        out.append({**fila(e), "tarifa_vigente": t.monto if t else None, "tarifa_desde": t.vigente_desde if t else None})
    return {"especialidades": out}


@blp.route("/especialidades", methods=["POST"])
@requiere(ADMIN)
@blp.arguments(EspecialidadIn)
def crear_especialidad(d):
    T = _T()
    if d.get("tarifa") is not None:
        validar_tarifa(d["tarifa"])
    e = T.Especialidad(nombre=d["nombre"], tipo=d["tipo"], descripcion=d.get("descripcion"))
    db.session.add(e)
    db.session.flush()
    if d.get("tarifa") is not None:
        db.session.add(T.TarifaConsulta(id_especialidad=e.id_especialidad, monto=d["tarifa"], vigente_desde=d.get("vigente_desde") or hoy()))
    registrar("ALTA", "especialidad", e.id_especialidad)
    db.session.commit()
    return {**fila(e), **mensaje("MSG-01")}, 201


@blp.route("/especialidades/<int:id_especialidad>", methods=["PUT"])
@requiere(ADMIN)
@blp.arguments(EspecialidadCambio)
def cambiar_especialidad(d, id_especialidad):
    T = _T()
    e = obtener(T.Especialidad, id_especialidad)
    for k, v in d.items():
        setattr(e, k, v)
    registrar("CAMBIO", "especialidad", e.id_especialidad)
    db.session.commit()
    return {**fila(e), **mensaje("MSG-01")}


@blp.route("/especialidades/<int:id_especialidad>", methods=["DELETE"])
@requiere(ADMIN)
def deshabilitar_especialidad(id_especialidad):
    T = _T()
    e = obtener(T.Especialidad, id_especialidad)
    ids = [m.id_medico for m in T.Medico.query.filter_by(id_especialidad=id_especialidad).all()]
    n = _compromisos_futuros(ids)
    if n:
        raise NegocioError("ERR-24", n=n)
    from app.models.dominio import MINIMO_ESPECIALIDADES
    activas = T.Especialidad.query.filter_by(activa=True).count()
    if e.activa and activas <= MINIMO_ESPECIALIDADES:             # RN-04
        raise NegocioError("ERR-30")
    e.activa = False             # RN-18: baja lógica
    registrar("BAJA", "especialidad", e.id_especialidad)
    db.session.commit()
    return mensaje("MSG-01")


@blp.route("/especialidades/<int:id_especialidad>/tarifas", methods=["POST"])
@requiere(ADMIN)
@blp.arguments(TarifaIn)
def nueva_tarifa(d, id_especialidad):
    T = _T()
    obtener(T.Especialidad, id_especialidad)
    validar_tarifa(d["monto"])
    t = T.TarifaConsulta(id_especialidad=id_especialidad, monto=d["monto"], vigente_desde=d["vigente_desde"])
    db.session.add(t)
    registrar("ALTA", "tarifa_consulta", id_especialidad)
    db.session.commit()
    return {**fila(t), **mensaje("MSG-01")}, 201


@blp.route("/especialidades/<int:id_especialidad>/tarifa-hospitalizacion", methods=["POST"])
@requiere(ADMIN)
@blp.arguments(TarifaHospIn)
def tarifa_hospitalizacion(d, id_especialidad):
    T = _T()
    obtener(T.Especialidad, id_especialidad)
    t = T.TarifaHospitalizacion(id_especialidad=id_especialidad, **d)
    db.session.add(t)
    db.session.commit()
    return {**fila(t), **mensaje("MSG-01")}, 201


@blp.route("/tarifas-cama", methods=["GET"])
@requiere(ADMIN)
def tarifas_cama():
    """RN-13: historial del costo base de cama por día."""
    T = _T()
    return {"tarifas": filas(T.TarifaCama.query.order_by(T.TarifaCama.vigente_desde.desc()).all())}


@blp.route("/tarifas-cama", methods=["POST"])
@requiere(ADMIN)
@blp.arguments(TarifaCamaIn)
def nueva_tarifa_cama(d):
    T = _T()
    t = T.TarifaCama(**d)
    db.session.add(t)
    db.session.flush()                      # vigente_desde único: ERR-23
    registrar("ALTA", "tarifa_cama", t.id_tarifa_cama)
    db.session.commit()
    return {**fila(t), **mensaje("MSG-01")}, 201


# ------------------------------------------------------------------ procedimientos y tarifa quirúrgica (RF-24)
@blp.route("/procedimientos", methods=["GET"])
@requiere(ADMIN, ESPECIALISTA)
def listar_procedimientos():
    T = _T()
    out = []
    for p in T.Procedimiento.query.order_by(T.Procedimiento.nombre).all():
        t = T.TarifaProcedimiento.query.filter(T.TarifaProcedimiento.id_procedimiento == p.id_procedimiento,
                                               T.TarifaProcedimiento.vigente_desde <= hoy()).order_by(T.TarifaProcedimiento.vigente_desde.desc()).first()
        out.append({**fila(p), "tarifa_vigente": t.monto if t else None})
    return {"procedimientos": out}


@blp.route("/procedimientos", methods=["POST"])
@requiere(ADMIN)
@blp.arguments(ProcedimientoIn)
def crear_procedimiento(d):
    T = _T()
    obtener(T.Especialidad, d["id_especialidad"])
    p = T.Procedimiento(nombre=d["nombre"], id_especialidad=d["id_especialidad"], duracion_estimada_min=d["duracion_estimada_min"])
    db.session.add(p)
    db.session.flush()
    db.session.add(T.TarifaProcedimiento(id_procedimiento=p.id_procedimiento, monto=d["tarifa"], vigente_desde=d["vigente_desde"]))
    db.session.commit()
    return {**fila(p), **mensaje("MSG-01")}, 201


@blp.route("/procedimientos/<int:id_procedimiento>/tarifas", methods=["POST"])
@requiere(ADMIN)
@blp.arguments(TarifaIn)
def tarifa_procedimiento(d, id_procedimiento):
    T = _T()
    obtener(T.Procedimiento, id_procedimiento)
    if d["monto"] <= 0:
        raise NegocioError("ERR-04", campo="monto", formato="mayor que 0")
    t = T.TarifaProcedimiento(id_procedimiento=id_procedimiento, monto=d["monto"], vigente_desde=d["vigente_desde"])
    db.session.add(t)
    db.session.commit()
    return {**fila(t), **mensaje("MSG-01")}, 201


# ------------------------------------------------------------------ médicos (RF-12)
def _medico_dict(m):
    T = _T()
    u = db.session.get(T.Usuario, m.id_usuario)
    return {**fila(m), "nombre": nombre_completo(m), "correo": u.correo,
            "especialidad": db.session.get(T.Especialidad, m.id_especialidad).nombre,
            "jornada": db.session.get(T.Jornada, m.id_jornada).nombre, "activo": m.fecha_baja is None}


@blp.route("/medicos", methods=["GET"])
@requiere(ADMIN, RECEPCION, ESPECIALISTA)
def listar_medicos():
    from flask import request
    T = _T()
    q = T.Medico.query
    if request.args.get("id_especialidad"):
        q = q.filter_by(id_especialidad=int(request.args["id_especialidad"]))
    if request.args.get("activos", "1") == "1":
        q = q.filter(T.Medico.fecha_baja.is_(None))
    return {"medicos": [_medico_dict(m) for m in q.order_by(T.Medico.primer_apellido).all()]}


@blp.route("/medicos", methods=["POST"])
@requiere(ADMIN)
@blp.arguments(MedicoIn)
def crear_medico(d):
    T = _T()
    obtener(T.Especialidad, d["id_especialidad"])
    obtener(T.Jornada, d["id_jornada"])
    rol = T.Rol.query.filter_by(nombre="ESPECIALISTA").one()
    u = T.Usuario(correo=d.pop("correo").lower(), hash_contrasena=hash_contrasena(d.pop("contrasena")), id_rol=rol.id_rol)
    db.session.add(u)
    db.session.flush()
    m = T.Medico(id_usuario=u.id_usuario, **d)
    db.session.add(m)
    db.session.flush()
    registrar("ALTA", "medico", m.id_medico)
    db.session.commit()
    return {**_medico_dict(m), **mensaje("MSG-01")}, 201


@blp.route("/medicos/<int:id_medico>", methods=["GET"])
@requiere(ADMIN)
def ver_medico(id_medico):
    return _medico_dict(obtener(_T().Medico, id_medico))


@blp.route("/medicos/<int:id_medico>", methods=["PUT"])
@requiere(ADMIN)
@blp.arguments(MedicoCambio)
def cambiar_medico(d, id_medico):
    T = _T()
    m = obtener(T.Medico, id_medico)
    if "id_jornada" in d and d["id_jornada"] != m.id_jornada:
        obtener(T.Jornada, d["id_jornada"])
        # RN-15: las citas activas futuras deben seguir siendo válidas con la nueva jornada
        nueva = db.session.get(T.Jornada, d["id_jornada"])
        activos = [id_estado("estado_cita", n) for n in CitaMixin.ACTIVAS]
        afectadas = [c.id_cita for c in T.Cita.query.filter(T.Cita.id_medico == id_medico, T.Cita.inicio > ahora(), T.Cita.id_estado_cita.in_(activos))
                     if not any(a <= c.inicio < b for a, b in nueva.intervalos_consulta(c.inicio.date()))]
        if afectadas:
            raise NegocioError("ERR-24", detalle={"citas": afectadas}, n=len(afectadas))
    for k, v in d.items():
        setattr(m, k, v)
    registrar("CAMBIO", "medico", m.id_medico)
    db.session.commit()
    return {**_medico_dict(m), **mensaje("MSG-01")}


@blp.route("/medicos/<int:id_medico>", methods=["DELETE"])
@requiere(ADMIN)
def baja_medico(id_medico):
    T = _T()
    m = obtener(T.Medico, id_medico)
    n = _compromisos_futuros([id_medico])
    if n:
        raise NegocioError("ERR-24", n=n)
    m.fecha_baja = hoy()                         # RN-18: baja lógica; los registros clínicos se conservan
    db.session.get(T.Usuario, m.id_usuario).activo = False
    registrar("BAJA", "medico", m.id_medico)
    db.session.commit()
    return mensaje("MSG-01")


# ------------------------------------------------------------------ disponibilidad (RF-14)
@blp.route("/medicos/<int:id_medico>/ausencias", methods=["GET"])
@requiere(ADMIN)
def listar_ausencias(id_medico):
    T = _T()
    return {"ausencias": filas(T.Ausencia.query.filter_by(id_medico=id_medico).order_by(T.Ausencia.inicio.desc()).all())}


@blp.route("/medicos/<int:id_medico>/ausencias", methods=["POST"])
@requiere(ADMIN)
@blp.arguments(AusenciaIn)
def registrar_ausencia(d, id_medico):
    T = _T()
    obtener(T.Medico, id_medico)
    obtener(T.TipoAusencia, d["id_tipo_ausencia"])
    a = T.Ausencia(id_medico=id_medico, **d)
    db.session.add(a)
    db.session.flush()
    resumen = ReasignadorCitas().reasignar_afectadas(a)       # RN-03
    registrar("ALTA", "ausencia", a.id_ausencia)
    db.session.commit()
    return {"ausencia": fila(a), "resumen": resumen,
            **mensaje("MSG-12", n=len(resumen["reasignadas"]), m=len(resumen["pendientes"]))}, 201


@blp.route("/medicos/<int:id_medico>/disponibilidad", methods=["GET"])
@requiere(ADMIN, RECEPCION, ESPECIALISTA)
@blp.arguments(DisponibilidadQuery, location="query")
def disponibilidad(q, id_medico):
    T = _T()
    m = obtener(T.Medico, id_medico)
    desde = dt.datetime.combine(q["desde"] or hoy(), dt.time())
    bloques = disp.bloques(m, desde, desde + dt.timedelta(days=q["dias"]))
    return {"id_medico": id_medico, "jornada": db.session.get(T.Jornada, m.id_jornada).nombre, "bloques": bloques}


@blp.route("/catalogos", methods=["GET"])
@requiere(ADMIN, RECEPCION, ESPECIALISTA)
def catalogos():
    T = _T()
    return {"jornadas": filas(T.Jornada.query.all()), "tipos_ausencia": filas(T.TipoAusencia.query.all()),
            "quirofanos": filas(T.Quirofano.query.all())}
