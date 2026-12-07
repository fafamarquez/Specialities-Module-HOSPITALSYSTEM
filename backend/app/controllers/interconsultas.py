# -*- coding: utf-8 -*-
"""InterconsultaController: recepción de interconsultas de Urgencias y valoración del especialista (CU-04)."""
from flask_smorest import Blueprint
from app.controllers import obtener
from app.controllers.citas import _upsert_paciente
from app.controllers.consultas import guardar_detalle
from app.db import db
from app.errores import NegocioError, mensaje
from app.models.dominio import id_estado
from app.schemas import InterconsultaIn, ValoracionIn
from app.security import requiere, requiere_modulo, medico_actual, ESPECIALISTA
from app.services.bitacora import registrar
from app.services.integracion import UrgenciasFactory
from app.util import fila, filas, ahora, nombre_completo

blp = Blueprint("interconsultas", __name__, url_prefix="/api", description="InterconsultaController — interconsultas de Urgencias")


def _T():
    from app.models import tablas as T
    return T


def _dict(i):
    T = _T()
    p = db.session.get(T.Paciente, i.id_paciente)
    return {**fila(i), "estado": i.estado(), "paciente": nombre_completo(p)}


def interconsulta_propia(id_interconsulta, permitir_cerrada=False):
    """El especialista asignado y la interconsulta no cerrada (RN-11, ERR-13)."""
    T = _T()
    i = obtener(T.Interconsulta, id_interconsulta)
    m = medico_actual()
    if i.id_medico != m.id_medico or (not permitir_cerrada and i.estado() == "CERRADA"):
        raise NegocioError("ERR-13")
    return i, m


@blp.route("/integracion/urgencias/interconsultas", methods=["POST"])
@requiere_modulo("URGENCIAS")
@blp.arguments(InterconsultaIn)
def recibir_interconsulta(d):
    T = _T()
    obtener(T.Especialidad, d["id_especialidad"])
    p = _upsert_paciente(d.pop("paciente"))
    i = T.Interconsulta(id_paciente=p.id_paciente, solicitada_en=ahora(), id_estado_interconsulta=id_estado("estado_interconsulta", "NUEVA"), **d)
    db.session.add(i)
    db.session.commit()
    return _dict(i), 201


@blp.route("/interconsultas", methods=["GET"])
@requiere(ESPECIALISTA)
def bandeja():
    """Nuevas de la especialidad del médico y las asignadas a él que siguen activas."""
    T = _T()
    m = medico_actual()
    nueva, cerrada = id_estado("estado_interconsulta", "NUEVA"), id_estado("estado_interconsulta", "CERRADA")
    q = T.Interconsulta.query.filter(db.or_(
        db.and_(T.Interconsulta.id_especialidad == m.id_especialidad, T.Interconsulta.id_estado_interconsulta == nueva),
        db.and_(T.Interconsulta.id_medico == m.id_medico, T.Interconsulta.id_estado_interconsulta != cerrada))) \
        .order_by(T.Interconsulta.solicitada_en)
    return {"interconsultas": [_dict(i) for i in q.all()]}


@blp.route("/interconsultas/<int:id_interconsulta>/asignar", methods=["PATCH"])
@requiere(ESPECIALISTA)
def tomar(id_interconsulta):
    T = _T()
    m = medico_actual()
    # Actualización condicional: si otro especialista la tomó primero, no se modifica ninguna fila (RNF-10)
    n = T.Interconsulta.query.filter(T.Interconsulta.id_interconsulta == id_interconsulta, T.Interconsulta.id_medico.is_(None),
                                     T.Interconsulta.id_especialidad == m.id_especialidad,
                                     T.Interconsulta.id_estado_interconsulta == id_estado("estado_interconsulta", "NUEVA")) \
        .update({"id_medico": m.id_medico, "id_estado_interconsulta": id_estado("estado_interconsulta", "EN_ATENCION")}, synchronize_session=False)
    if n == 0:
        raise NegocioError("ERR-13")
    i = db.session.get(T.Interconsulta, id_interconsulta)
    db.session.refresh(i)
    envio = UrgenciasFactory().enviar((i, "ASIGNADA"))
    registrar("CAMBIO", "interconsulta", id_interconsulta)
    db.session.commit()
    return {**_dict(i), "integracion": envio, **mensaje("MSG-01")}


@blp.route("/interconsultas/<int:id_interconsulta>/valoraciones", methods=["POST"])
@requiere(ESPECIALISTA)
@blp.arguments(ValoracionIn)
def valorar(d, id_interconsulta):
    T = _T()
    i, m = interconsulta_propia(id_interconsulta)
    v = T.Valoracion(id_interconsulta=i.id_interconsulta, valoracion=d["valoracion"], plan=d["plan"])
    db.session.add(v)
    db.session.flush()
    guardar_detalle(d["signos"], d["diagnosticos"], id_valoracion=v.id_valoracion)
    if i.estado() in ("NUEVA", "EN_ATENCION"):
        i.id_estado_interconsulta = id_estado("estado_interconsulta", "VALORADA")
    db.session.flush()
    envio = UrgenciasFactory().enviar((i, "VALORADA"))
    registrar("ALTA", "valoracion", v.id_valoracion)
    db.session.commit()
    return {"valoracion": fila(v), "interconsulta": _dict(i), "integracion": envio, **mensaje("MSG-01")}, 201


@blp.route("/interconsultas/<int:id_interconsulta>", methods=["GET"])
@requiere(ESPECIALISTA)
def detalle(id_interconsulta):
    T = _T()
    i, m = interconsulta_propia(id_interconsulta, permitir_cerrada=True)
    return {**_dict(i), "valoraciones": filas(T.Valoracion.query.filter_by(id_interconsulta=i.id_interconsulta).all()), "firmas": filas(i.firmas())}
