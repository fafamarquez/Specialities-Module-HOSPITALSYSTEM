# -*- coding: utf-8 -*-
"""QuirofanoController: solicitud y programación de quirófano (CU-07), consulta de cirugías y resolución
de la participación de residentes (CU-08)."""
from flask_smorest import Blueprint
from app.controllers import obtener
from app.controllers.expediente import ids_pacientes_medico
from app.db import db
from app.errores import NegocioError, mensaje
from app.models.dominio import id_estado, nombre_estado
from app.schemas import SolicitudQuirofanoIn, CirugiasQuery, ResolucionIn
from app.security import requiere, medico_actual, ESPECIALISTA
from app.services.bitacora import registrar
from app.services.motor_quirofano import MotorQuirofano
from app.util import fila, filas, ahora, nombre_completo

blp = Blueprint("quirofano", __name__, url_prefix="/api", description="QuirofanoController — quirófanos y cirugías")


def _T():
    from app.models import tablas as T
    return T


def cirugia_dict(s):
    T = _T()
    prog = T.ProgramacionQuirofano.query.filter_by(id_solicitud=s.id_solicitud, vigente=True).first()
    q = db.session.get(T.Quirofano, prog.id_quirofano).nombre if prog else None
    return {**fila(s), "estado": nombre_estado("estado_cirugia", s.id_estado_cirugia),
            "procedimiento": db.session.get(T.Procedimiento, s.id_procedimiento).nombre,
            "paciente": nombre_completo(db.session.get(T.Paciente, s.id_paciente)),
            "cirujano": nombre_completo(db.session.get(T.Medico, s.id_medico)),
            "insumos": filas(T.InsumoSolicitud.query.filter_by(id_solicitud=s.id_solicitud).all()),
            "programacion": {**fila(prog), "quirofano": q} if prog else None}


@blp.route("/solicitudes-quirofano", methods=["POST"])
@requiere(ESPECIALISTA)                       # RN-08
@blp.arguments(SolicitudQuirofanoIn)
def solicitar(d):
    T = _T()
    m = medico_actual()
    if d["id_paciente"] not in ids_pacientes_medico(m.id_medico):
        raise NegocioError("ERR-02")
    obtener(T.Procedimiento, d["id_procedimiento"])
    if d["es_emergencia"]:
        i = db.session.get(T.Interconsulta, d["id_interconsulta"]) if d["id_interconsulta"] else None
        if i is None or i.id_paciente != d["id_paciente"]:            # RN-10: la emergencia proviene de Urgencias
            raise NegocioError("ERR-03", detalle={"faltante": "interconsulta de Urgencias del paciente"})
    insumos = d.pop("insumos")
    s = T.SolicitudQuirofano(id_medico=m.id_medico, id_estado_cirugia=id_estado("estado_cirugia", "SOLICITADA"), **d)
    db.session.add(s)
    db.session.flush()
    for x in insumos:
        db.session.add(T.InsumoSolicitud(id_solicitud=s.id_solicitud, **x))
    prog = MotorQuirofano().asignar(s)          # RN-09: asignación automática; ERR-18 revierte la solicitud
    registrar("ALTA", "solicitud_quirofano", s.id_solicitud)
    db.session.commit()
    q = db.session.get(T.Quirofano, prog.id_quirofano)
    return {**cirugia_dict(s), **mensaje("MSG-05", quirófano=q.nombre, fecha=f"{prog.inicio:%d/%m/%Y}", inicio=f"{prog.inicio:%H:%M}", fin=f"{prog.fin:%H:%M}")}, 201


@blp.route("/especialistas/me/cirugias", methods=["GET"])
@requiere(ESPECIALISTA)
@blp.arguments(CirugiasQuery, location="query")
def mis_cirugias(q):
    """RF-9: historial, activas (en curso) y futuras, según la programación vigente."""
    T = _T()
    m = medico_actual()
    n = ahora()
    out = []
    for s in T.SolicitudQuirofano.query.filter_by(id_medico=m.id_medico).order_by(T.SolicitudQuirofano.fecha_preferida).all():
        prog = T.ProgramacionQuirofano.query.filter_by(id_solicitud=s.id_solicitud, vigente=True).first()
        estado = nombre_estado("estado_cirugia", s.id_estado_cirugia)
        if q["periodo"] == "historial":
            ok = estado in ("REALIZADA", "CANCELADA") or (prog is not None and prog.fin <= n)
        elif q["periodo"] == "activas":
            ok = estado == "EN_CURSO" or (prog is not None and prog.inicio <= n < prog.fin)
        else:
            ok = estado not in ("REALIZADA", "CANCELADA", "EN_CURSO") and (prog is None or prog.inicio > n)
        if ok:
            out.append({**cirugia_dict(s), "residentes_pendientes": T.ParticipacionResidente.query.filter_by(
                id_solicitud=s.id_solicitud, estado="SOLICITADA").count()})
    return {"periodo": q["periodo"], "cirugias": out}


@blp.route("/solicitudes-quirofano/<int:id_solicitud>", methods=["GET"])
@requiere(ESPECIALISTA)
def detalle(id_solicitud):
    T = _T()
    s = obtener(T.SolicitudQuirofano, id_solicitud)
    if s.id_medico != medico_actual().id_medico:
        raise NegocioError("ERR-02")
    part = []
    for p in T.ParticipacionResidente.query.filter_by(id_solicitud=id_solicitud).all():
        r = db.session.get(T.Residente, p.id_residente)
        part.append({**fila(p), "residente": nombre_completo(r), "grado": r.grado})
    hist = filas(T.ProgramacionQuirofano.query.filter_by(id_solicitud=id_solicitud).order_by(T.ProgramacionQuirofano.programada_en).all())
    return {**cirugia_dict(s), "participaciones": part, "historial_programacion": hist}


@blp.route("/participaciones/<int:id_participacion>", methods=["PATCH"])
@requiere(ESPECIALISTA)
@blp.arguments(ResolucionIn)
def resolver_participacion(d, id_participacion):
    """RF-17 / RN-12: el especialista solicitante acepta o rechaza."""
    T = _T()
    p = obtener(T.ParticipacionResidente, id_participacion)
    s = db.session.get(T.SolicitudQuirofano, p.id_solicitud)
    m = medico_actual()
    if s.id_medico != m.id_medico:
        raise NegocioError("ERR-02")
    if p.estado != "SOLICITADA":
        raise NegocioError("ERR-04", campo="estado", formato="solicitud pendiente")
    if d["decision"] == "ACEPTADA" and not (s.permite_residentes and m.es_docente):
        raise NegocioError("ERR-20", detalle={"motivo": "La cirugía no admite residentes o no hay médico docente en el equipo."})
    p.estado, p.comentario, p.resuelta_en = d["decision"], d["comentario"], ahora()
    registrar("CAMBIO", "participacion_residente", p.id_participacion)
    db.session.commit()
    return {**fila(p), **mensaje("MSG-01")}
