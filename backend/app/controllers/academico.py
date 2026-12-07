# -*- coding: utf-8 -*-
"""AcademicoController: residentes y vinculación (CU-11), evaluación (CU-12, CU-15) y participación en cirugías (CU-14)."""
from decimal import Decimal
from flask import g
from flask_smorest import Blueprint
from app.controllers import obtener
from app.controllers.quirofano import cirugia_dict
from app.db import db
from app.errores import NegocioError, mensaje
from app.models.dominio import id_estado
from app.schemas import ResidenteIn, ResidenteCambio, VincularConsultasIn, EvaluacionIn, ParticipacionIn
from app.security import requiere, hash_contrasena, medico_actual, residente_actual, DOCENTE, RESIDENTE
from app.services.bitacora import registrar
from app.util import fila, filas, ahora, hoy, nombre_completo

blp = Blueprint("academico", __name__, url_prefix="/api", description="AcademicoController — residentes, evaluaciones y participación")


def _T():
    from app.models import tablas as T
    return T


def vinculacion_vigente(id_residente, id_docente):
    T = _T()
    V = T.VinculacionAcademica
    return V.query.filter(V.id_residente == id_residente, V.id_docente == id_docente, V.inicio <= hoy(),
                          db.or_(V.fin.is_(None), V.fin >= hoy())).order_by(V.inicio.desc()).first()


def _residente_propio(id_residente):
    T = _T()
    r = obtener(T.Residente, id_residente)
    v = vinculacion_vigente(id_residente, medico_actual().id_medico)
    if v is None:
        raise NegocioError("ERR-28")                      # RN-17
    return r, v


def _res_dict(r, v=None):
    return {**fila(r), "nombre": nombre_completo(r), "vinculacion": fila(v)}


# ------------------------------------------------------------------ gestión de residentes (RF-15, RF-21)
@blp.route("/docentes/me/residentes", methods=["GET"])
@requiere(DOCENTE)
def mis_residentes():
    T = _T()
    m = medico_actual()
    V = T.VinculacionAcademica
    vs = V.query.filter(V.id_docente == m.id_medico, db.or_(V.fin.is_(None), V.fin >= hoy())).all()
    return {"residentes": [_res_dict(db.session.get(T.Residente, v.id_residente), v) for v in vs]}


@blp.route("/residentes", methods=["POST"])
@requiere(DOCENTE)
@blp.arguments(ResidenteIn)
def crear_residente(d):
    T = _T()
    m = medico_actual()
    obtener(T.Especialidad, d["id_especialidad"])
    rol = T.Rol.query.filter_by(nombre="RESIDENTE").one()
    u = T.Usuario(correo=d.pop("correo").lower(), hash_contrasena=hash_contrasena(d.pop("contrasena")), id_rol=rol.id_rol)
    db.session.add(u)
    db.session.flush()
    actividad = d.pop("actividad")
    r = T.Residente(id_usuario=u.id_usuario, **d)
    db.session.add(r)
    db.session.flush()
    v = T.VinculacionAcademica(id_residente=r.id_residente, id_docente=m.id_medico, actividad=actividad, inicio=hoy())
    db.session.add(v)
    db.session.flush()
    registrar("ALTA", "residente", r.id_residente)
    db.session.commit()
    return {**_res_dict(r, v), **mensaje("MSG-01")}, 201


@blp.route("/residentes/<int:id_residente>", methods=["PUT"])
@requiere(DOCENTE)
@blp.arguments(ResidenteCambio)
def cambiar_residente(d, id_residente):
    r, v = _residente_propio(id_residente)
    for k, val in d.items():
        setattr(r, k, val)
    registrar("CAMBIO", "residente", r.id_residente)
    db.session.commit()
    return {**_res_dict(r, v), **mensaje("MSG-01")}


@blp.route("/residentes/<int:id_residente>", methods=["DELETE"])
@requiere(DOCENTE)
def baja_residente(id_residente):
    T = _T()
    r, v = _residente_propio(id_residente)
    r.fecha_baja = hoy()                                  # RN-18: baja lógica, evaluaciones conservadas
    v.fin = hoy()
    db.session.get(T.Usuario, r.id_usuario).activo = False
    registrar("BAJA", "residente", r.id_residente)
    db.session.commit()
    return mensaje("MSG-01")


@blp.route("/residentes/<int:id_residente>/vinculaciones", methods=["POST"])
@requiere(DOCENTE)
def nueva_vinculacion(id_residente):
    """Nueva actividad formativa con el mismo docente (el residente debe estar ya bajo su tutela)."""
    from flask import request
    T = _T()
    r, v = _residente_propio(id_residente)
    actividad = (request.get_json(silent=True) or {}).get("actividad", "").strip()
    if not actividad:
        raise NegocioError("ERR-03", detalle={"faltante": "actividad"})
    nv = T.VinculacionAcademica(id_residente=r.id_residente, id_docente=v.id_docente, actividad=actividad[:120], inicio=hoy())
    db.session.add(nv)
    db.session.commit()
    return {**fila(nv), **mensaje("MSG-01")}, 201


@blp.route("/residentes/<int:id_residente>/consultas", methods=["POST"])
@requiere(DOCENTE)
@blp.arguments(VincularConsultasIn)
def vincular_consultas(d, id_residente):
    """RF-21: asocia al residente a consultas del propio docente."""
    T = _T()
    r, v = _residente_propio(id_residente)
    m = medico_actual()
    agregadas = []
    for idc in d["ids_consulta"]:
        con = obtener(T.Consulta, idc)
        if db.session.get(T.Cita, con.id_cita).id_medico != m.id_medico:
            raise NegocioError("ERR-02")
        if not T.ResidenteConsulta.query.filter_by(id_vinculacion=v.id_vinculacion, id_consulta=idc).first():
            db.session.add(T.ResidenteConsulta(id_vinculacion=v.id_vinculacion, id_consulta=idc))
            agregadas.append(idc)
    db.session.commit()
    return {"vinculadas": agregadas, **mensaje("MSG-01")}, 201


# ------------------------------------------------------------------ evaluación (RF-22, RF-18)
@blp.route("/evaluaciones", methods=["POST"])
@requiere(DOCENTE)
@blp.arguments(EvaluacionIn)
def evaluar(d):
    T = _T()
    r, v = _residente_propio(d["id_residente"])
    if not (Decimal(0) <= d["calificacion"] <= Decimal(10)):
        raise NegocioError("ERR-27")
    e = T.Evaluacion(id_vinculacion=v.id_vinculacion, calificacion=d["calificacion"], comentarios=d["comentarios"])
    db.session.add(e)
    registrar("ALTA", "evaluacion", r.id_residente)
    db.session.commit()
    return {**fila(e), **mensaje("MSG-10")}, 201


def _evaluaciones(id_residente):
    T = _T()
    V, E = T.VinculacionAcademica, T.Evaluacion
    out = []
    for e, v in db.session.query(E, V).join(V, V.id_vinculacion == E.id_vinculacion).filter(V.id_residente == id_residente).order_by(E.evaluada_en.desc()):
        out.append({**fila(e), "actividad": v.actividad, "docente": nombre_completo(db.session.get(T.Medico, v.id_docente))})
    prom = round(sum(float(x["calificacion"]) for x in out) / len(out), 2) if out else None
    return {"evaluaciones": out, "promedio": prom}


@blp.route("/residentes/me/evaluaciones", methods=["GET"])
@requiere(RESIDENTE)
def mis_evaluaciones():
    return _evaluaciones(residente_actual().id_residente)


@blp.route("/residentes/<int:id_residente>/evaluaciones", methods=["GET"])
@requiere(DOCENTE)
def evaluaciones_de(id_residente):
    _residente_propio(id_residente)
    return _evaluaciones(id_residente)


# ------------------------------------------------------------------ participación en cirugías (RF-16)
@blp.route("/cirugias/disponibles-residentes", methods=["GET"])
@requiere(RESIDENTE)
def cirugias_disponibles():
    T = _T()
    r = residente_actual()
    if not r.puede_entrar_a_quirofano():
        raise NegocioError("ERR-19")
    S, P = T.SolicitudQuirofano, T.ProgramacionQuirofano
    q = db.session.query(S).join(P, P.id_solicitud == S.id_solicitud).filter(
        S.permite_residentes.is_(True), P.vigente.is_(True), P.inicio > ahora(),
        S.id_estado_cirugia.in_([id_estado("estado_cirugia", "PROGRAMADA"), id_estado("estado_cirugia", "REPROGRAMADA")])).order_by(P.inicio)
    return {"cirugias": [cirugia_dict(s) for s in q.all()]}


@blp.route("/participaciones", methods=["POST"])
@requiere(RESIDENTE)
@blp.arguments(ParticipacionIn)
def solicitar_participacion(d):
    T = _T()
    r = residente_actual()
    if not r.puede_entrar_a_quirofano():
        raise NegocioError("ERR-19")                       # RN-12
    s = obtener(T.SolicitudQuirofano, d["id_solicitud"])
    prog = T.ProgramacionQuirofano.query.filter_by(id_solicitud=s.id_solicitud, vigente=True).first()
    if not s.permite_residentes or prog is None or prog.inicio <= ahora():
        raise NegocioError("ERR-20")
    if T.ParticipacionResidente.query.filter_by(id_solicitud=s.id_solicitud, id_residente=r.id_residente).first():
        raise NegocioError("ERR-23", campo="participación", valor=f"cirugía {s.id_solicitud}")
    p = T.ParticipacionResidente(id_solicitud=s.id_solicitud, id_residente=r.id_residente, rol=d["rol"], estado="SOLICITADA")
    db.session.add(p)
    db.session.commit()
    return {**fila(p), **mensaje("MSG-09")}, 201


@blp.route("/residentes/me/participaciones", methods=["GET"])
@requiere(RESIDENTE)
def mis_participaciones():
    T = _T()
    r = residente_actual()
    return {"participaciones": [{**fila(p), "cirugia": cirugia_dict(db.session.get(T.SolicitudQuirofano, p.id_solicitud))}
                                for p in T.ParticipacionResidente.query.filter_by(id_residente=r.id_residente).all()]}
