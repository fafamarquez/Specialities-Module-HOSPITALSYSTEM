# -*- coding: utf-8 -*-
"""ExpedienteController: pacientes del especialista y expediente clínico (CU-01) y lectura por residentes (CU-13)."""
from flask import g
from flask_smorest import Blueprint
from app.controllers import obtener
from app.db import db
from app.errores import NegocioError
from app.models.dominio import nombre_estado
from app.schemas import BusquedaQuery
from app.security import requiere, medico_actual, residente_actual, ESPECIALISTA, RESIDENTE
from app.services.bitacora import registrar
from app.util import fila, filas, hoy, edad, nombre_completo

blp = Blueprint("expediente", __name__, url_prefix="/api", description="ExpedienteController — pacientes y expediente clínico")


def _T():
    from app.models import tablas as T
    return T


def ids_pacientes_medico(id_medico):
    """Pacientes bajo atención del especialista: citas, interconsultas, cirugías u órdenes de hospitalización (RF-1)."""
    T = _T()
    ids = {r[0] for r in db.session.query(T.Cita.id_paciente).filter(T.Cita.id_medico == id_medico)}
    ids |= {r[0] for r in db.session.query(T.Interconsulta.id_paciente).filter(T.Interconsulta.id_medico == id_medico)}
    ids |= {r[0] for r in db.session.query(T.SolicitudQuirofano.id_paciente).filter(T.SolicitudQuirofano.id_medico == id_medico)}
    ids |= {r[0] for r in db.session.query(T.OrdenHospitalizacion.id_paciente).filter(T.OrdenHospitalizacion.id_medico == id_medico)}
    return ids


def ids_pacientes_residente(id_residente):
    """Pacientes de las consultas vinculadas al residente con vinculación vigente (RN-12)."""
    T = _T()
    V, RC = T.VinculacionAcademica, T.ResidenteConsulta
    q = db.session.query(T.Cita.id_paciente).join(T.Consulta, T.Consulta.id_cita == T.Cita.id_cita) \
        .join(RC, RC.id_consulta == T.Consulta.id_consulta).join(V, V.id_vinculacion == RC.id_vinculacion) \
        .filter(V.id_residente == id_residente, V.inicio <= hoy(), db.or_(V.fin.is_(None), V.fin >= hoy()))
    return {r[0] for r in q}


def _listar(ids, texto):
    T = _T()
    if not ids:
        return []
    q = T.Paciente.query.filter(T.Paciente.id_paciente.in_(ids))
    if texto:
        t = f"%{texto}%"
        q = q.filter(db.or_(T.Paciente.curp.ilike(t), T.Paciente.nombres.ilike(t), T.Paciente.primer_apellido.ilike(t)))
    return [{**fila(p), "nombre": nombre_completo(p), "edad": edad(p.fecha_nacimiento)} for p in q.order_by(T.Paciente.primer_apellido).all()]


@blp.route("/especialistas/me/pacientes", methods=["GET"])
@requiere(ESPECIALISTA)
@blp.arguments(BusquedaQuery, location="query")
def mis_pacientes(q):
    m = medico_actual()
    return {"pacientes": _listar(ids_pacientes_medico(m.id_medico), q["q"].strip())}


@blp.route("/residentes/me/pacientes", methods=["GET"])
@requiere(RESIDENTE)
@blp.arguments(BusquedaQuery, location="query")
def pacientes_residente(q):
    r = residente_actual()
    return {"pacientes": _listar(ids_pacientes_residente(r.id_residente), q["q"].strip())}


def _diagnosticos(**filtro):
    T = _T()
    out = []
    for d in T.DiagnosticoAtencion.query.filter_by(**filtro).all():
        out.append({**fila(d), "descripcion": db.session.get(T.DiagnosticoCie10, d.codigo_cie10).descripcion})
    return out


def expediente_de(id_paciente):
    T = _T()
    p = obtener(T.Paciente, id_paciente)
    consultas = []
    q = db.session.query(T.Consulta, T.Cita).join(T.Cita, T.Cita.id_cita == T.Consulta.id_cita) \
        .filter(T.Cita.id_paciente == id_paciente).order_by(T.Cita.inicio.desc())
    for con, cita in q:
        m = db.session.get(T.Medico, cita.id_medico)
        consultas.append({**fila(con), "fecha": cita.inicio, "medico": nombre_completo(m),
                          "especialidad": db.session.get(T.Especialidad, m.id_especialidad).nombre,
                          "signos": filas(T.SignosVitales.query.filter_by(id_consulta=con.id_consulta).all()),
                          "diagnosticos": _diagnosticos(id_consulta=con.id_consulta),
                          "recetas": filas(T.Receta.query.filter_by(id_consulta=con.id_consulta).all())})
    inter = []
    for i in T.Interconsulta.query.filter_by(id_paciente=id_paciente).order_by(T.Interconsulta.solicitada_en.desc()).all():
        vals = []
        for v in T.Valoracion.query.filter_by(id_interconsulta=i.id_interconsulta).order_by(T.Valoracion.registrada_en).all():
            vals.append({**fila(v), "signos": filas(T.SignosVitales.query.filter_by(id_valoracion=v.id_valoracion).all()),
                         "diagnosticos": _diagnosticos(id_valoracion=v.id_valoracion),
                         "recetas": filas(T.Receta.query.filter_by(id_valoracion=v.id_valoracion).all())})
        inter.append({**fila(i), "estado": i.estado(), "valoraciones": vals, "firmas_alta": filas(i.firmas())})
    cirugias = []
    for s in T.SolicitudQuirofano.query.filter_by(id_paciente=id_paciente).order_by(T.SolicitudQuirofano.solicitada_en.desc()).all():
        prog = T.ProgramacionQuirofano.query.filter_by(id_solicitud=s.id_solicitud, vigente=True).first()
        cirugias.append({**fila(s), "estado": nombre_estado("estado_cirugia", s.id_estado_cirugia),
                         "procedimiento": db.session.get(T.Procedimiento, s.id_procedimiento).nombre, "programacion": fila(prog)})
    ordenes = [{**fila(o), "estancia": fila(T.Estancia.query.filter_by(id_orden=o.id_orden).first())}
               for o in T.OrdenHospitalizacion.query.filter_by(id_paciente=id_paciente).order_by(T.OrdenHospitalizacion.emitida_en.desc()).all()]
    return {"paciente": {**fila(p), "nombre": nombre_completo(p), "edad": edad(p.fecha_nacimiento)},
            "consultas": consultas, "interconsultas": inter, "cirugias": cirugias, "ordenes_hospitalizacion": ordenes}


@blp.route("/pacientes/<int:id_paciente>/expediente", methods=["GET"])
@requiere(ESPECIALISTA, RESIDENTE)
def expediente(id_paciente):
    if g.rol == RESIDENTE:
        r = residente_actual()
        if id_paciente not in ids_pacientes_residente(r.id_residente):
            raise NegocioError("ERR-02")
        solo_lectura = True
    else:
        m = medico_actual()
        if id_paciente not in ids_pacientes_medico(m.id_medico):
            raise NegocioError("ERR-02")
        solo_lectura = False
    registrar("LECTURA", "expediente", id_paciente)
    db.session.commit()
    return {**expediente_de(id_paciente), "solo_lectura": solo_lectura}
