# -*- coding: utf-8 -*-
"""ConsultaController: registro de atención especializada (CU-02), catálogo CIE-10 y reporte de visita en PDF."""
from flask import Response
from flask_smorest import Blueprint
from app.controllers import obtener
from app.controllers.expediente import _diagnosticos
from app.db import db
from app.errores import NegocioError, mensaje
from app.models.dominio import id_estado, nombre_estado
from app.schemas import ConsultaIn, BusquedaQuery
from app.security import requiere, medico_actual, ESPECIALISTA
from app.services.bitacora import registrar
from app.services.pdf import visita_pdf
from app.util import fila, filas, ahora, hoy, edad, nombre_completo

blp = Blueprint("consultas", __name__, url_prefix="/api", description="ConsultaController — atención especializada")


def _T():
    from app.models import tablas as T
    return T


def _cita_propia(id_cita):
    T = _T()
    c = obtener(T.Cita, id_cita)
    m = medico_actual()
    if c.id_medico != m.id_medico:
        raise NegocioError("ERR-02")
    return c, m


def guardar_detalle(signos, diagnosticos, **origen):
    """Signos vitales y diagnósticos CIE-10 de una consulta o valoración."""
    T = _T()
    if signos:
        db.session.add(T.SignosVitales(**origen, **signos))
    principales = sum(1 for d in diagnosticos if d["es_principal"])
    if principales > 1:
        raise NegocioError("ERR-04", campo="diagnósticos", formato="un solo diagnóstico principal")
    for d in diagnosticos:
        if db.session.get(T.DiagnosticoCie10, d["codigo_cie10"]) is None:
            raise NegocioError("ERR-04", campo="codigo_cie10", formato="código CIE-10 del catálogo")
        db.session.add(T.DiagnosticoAtencion(**origen, **d))


@blp.route("/citas/<int:id_cita>/atencion", methods=["GET"])
@requiere(ESPECIALISTA)
def abrir_atencion(id_cita):
    T = _T()
    c, m = _cita_propia(id_cita)
    p = db.session.get(T.Paciente, c.id_paciente)
    con = T.Consulta.query.filter_by(id_cita=id_cita).first()
    return {"cita": {**fila(c), "estado": nombre_estado("estado_cita", c.id_estado_cita)},
            "paciente": {**fila(p), "nombre": nombre_completo(p), "edad": edad(p.fecha_nacimiento)},
            "consulta": fila(con), "version": con.version if con else None}


@blp.route("/consultas", methods=["POST"])
@requiere(ESPECIALISTA)
@blp.arguments(ConsultaIn)
def guardar_consulta(d):
    T = _T()
    c, m = _cita_propia(d["id_cita"])
    if nombre_estado("estado_cita", c.id_estado_cita) not in ("PROGRAMADA", "REASIGNADA") or c.inicio.date() > hoy():
        raise NegocioError("ERR-04", campo="cita", formato="cita activa del día o anterior")
    con = T.Consulta.query.filter_by(id_cita=c.id_cita).first()
    if con is None:
        con = T.Consulta(id_cita=c.id_cita, motivo=d["motivo"], nota_evolucion=d["nota_evolucion"], plan_tratamiento=d["plan_tratamiento"])
        db.session.add(con)
        db.session.flush()
    else:
        if con.firmada_en is not None or (d["version"] is not None and d["version"] != con.version):
            raise NegocioError("ERR-26")                            # RNF-4: concurrencia optimista
        con.motivo, con.nota_evolucion, con.plan_tratamiento = d["motivo"], d["nota_evolucion"], d["plan_tratamiento"]
        con.version = con.version + 1
        T.SignosVitales.query.filter_by(id_consulta=con.id_consulta).delete()
        T.DiagnosticoAtencion.query.filter_by(id_consulta=con.id_consulta).delete()
    guardar_detalle(d["signos"], d["diagnosticos"], id_consulta=con.id_consulta)
    if d["firmar"]:
        if not any(x["es_principal"] for x in d["diagnosticos"]):
            raise NegocioError("ERR-03", detalle={"faltante": "diagnóstico principal"})
        db.session.flush()
        con.firmada_en = ahora()
        con.version = con.version + 1
        c.id_estado_cita = id_estado("estado_cita", "ATENDIDA")
    registrar("ALTA" if d["version"] is None else "CAMBIO", "consulta", con.id_consulta)
    db.session.commit()
    return {**fila(con), **mensaje("MSG-01")}, 201


@blp.route("/cie10", methods=["GET"])
@requiere(ESPECIALISTA)
@blp.arguments(BusquedaQuery, location="query")
def buscar_cie10(q):
    T = _T()
    t = f"%{q['q'].strip()}%"
    r = T.DiagnosticoCie10.query.filter(db.or_(T.DiagnosticoCie10.codigo.ilike(t), T.DiagnosticoCie10.descripcion.ilike(t))).limit(30).all()
    return {"diagnosticos": filas(r)}


@blp.route("/consultas/<int:id_consulta>/reporte.pdf", methods=["GET"])
@requiere(ESPECIALISTA)
def reporte_visita(id_consulta):
    T = _T()
    con = obtener(T.Consulta, id_consulta)
    c, m = _cita_propia(con.id_cita)
    p = db.session.get(T.Paciente, c.id_paciente)
    s = T.SignosVitales.query.filter_by(id_consulta=id_consulta).order_by(T.SignosVitales.registrado_en.desc()).first()
    signos = {} if s is None else {k: v for k, v in {"Peso (kg)": s.peso_kg, "Talla (cm)": s.talla_cm,
              "T/A": f"{s.presion_sistolica}/{s.presion_diastolica}" if s.presion_sistolica else None, "FC": s.frecuencia_cardiaca,
              "Temperatura (°C)": s.temperatura_c}.items() if v is not None}
    pdf = visita_pdf({"paciente": nombre_completo(p), "edad": edad(p.fecha_nacimiento, c.inicio.date()), "fecha": f"{c.inicio:%d/%m/%Y %H:%M}",
                      "medico": nombre_completo(m), "especialidad": db.session.get(T.Especialidad, m.id_especialidad).nombre,
                      "cedula": m.cedula_profesional, "signos": signos, "diagnosticos": _diagnosticos(id_consulta=id_consulta),
                      "motivo": con.motivo, "nota_evolucion": con.nota_evolucion, "plan_tratamiento": con.plan_tratamiento})
    return Response(pdf, mimetype="application/pdf", headers={"Content-Disposition": f"inline; filename=visita_{id_consulta}.pdf"})
