# -*- coding: utf-8 -*-
"""HospitalizacionController: orden de hospitalización (CU-09) y respuesta del módulo de Hospitalización
(ingreso y egreso; el egreso exige el alta en piso del especialista, RN-11)."""
import secrets
from flask_smorest import Blueprint
from app.controllers import obtener
from app.controllers.expediente import ids_pacientes_medico
from app.db import db
from app.errores import NegocioError, mensaje
from app.schemas import OrdenIn, RespuestaOrdenIn, EgresoIn
from app.security import requiere, requiere_modulo, medico_actual, ESPECIALISTA
from app.services.bitacora import registrar
from app.services.integracion import HospitalizacionFactory
from app.util import fila, ahora

blp = Blueprint("hospitalizacion", __name__, url_prefix="/api", description="HospitalizacionController — órdenes de internamiento")


def _T():
    from app.models import tablas as T
    return T


def _dict(o):
    T = _T()
    e = T.Estancia.query.filter_by(id_orden=o.id_orden).first()
    alta = e.alta() if e else None
    return {**fila(o), "estancia": fila(e), "alta": fila(alta)}


@blp.route("/ordenes-hospitalizacion", methods=["POST"])
@requiere(ESPECIALISTA)                   # RN-19
@blp.arguments(OrdenIn)
def emitir(d):
    T = _T()
    m = medico_actual()
    if d["id_paciente"] not in ids_pacientes_medico(m.id_medico):
        raise NegocioError("ERR-02")
    if db.session.get(T.DiagnosticoCie10, d["codigo_cie10"]) is None:
        raise NegocioError("ERR-04", campo="codigo_cie10", formato="código CIE-10 del catálogo")
    activa = T.OrdenHospitalizacion.query.filter(T.OrdenHospitalizacion.id_paciente == d["id_paciente"],
                                                 T.OrdenHospitalizacion.estado.in_(["EMITIDA", "ACEPTADA"])).first()
    if activa:
        raise NegocioError("ERR-29", folio=activa.folio)
    o = T.OrdenHospitalizacion(folio=f"HOS-{ahora():%Y%m%d}-{secrets.token_hex(3).upper()}", id_medico=m.id_medico, estado="EMITIDA", **d)
    db.session.add(o)
    db.session.flush()                    # índice único parcial ux_orden_activa (ERR-29) ante peticiones simultáneas
    envio = HospitalizacionFactory().enviar(o)
    registrar("ALTA", "orden_hospitalizacion", o.id_orden)
    db.session.commit()
    return {**_dict(o), "integracion": {k: v for k, v in envio.items() if k != "payload"}, **mensaje("MSG-08", folio=o.folio)}, 201


@blp.route("/ordenes-hospitalizacion/<string:folio>", methods=["GET"])
@requiere(ESPECIALISTA)
def ver(folio):
    T = _T()
    o = T.OrdenHospitalizacion.query.filter_by(folio=folio).first_or_404()
    return _dict(o)


@blp.route("/integracion/hospitalizacion/ordenes/<string:folio>/respuesta", methods=["POST"])
@requiere_modulo("HOSPITALIZACION")
@blp.arguments(RespuestaOrdenIn)
def respuesta(d, folio):
    T = _T()
    o = T.OrdenHospitalizacion.query.filter_by(folio=folio).first_or_404()
    if o.estado != "EMITIDA":
        raise NegocioError("ERR-04", campo="estado", formato="orden EMITIDA")
    if d["aceptada"]:
        if d["ingreso"] is None:
            raise NegocioError("ERR-03", detalle={"faltante": "ingreso"})
        o.estado = "ACEPTADA"
        db.session.add(T.Estancia(id_orden=o.id_orden, ingreso=d["ingreso"].replace(tzinfo=None), cama_externa=d["cama"]))
    else:
        o.estado = "RECHAZADA"
    db.session.commit()
    return _dict(o)


@blp.route("/integracion/hospitalizacion/ordenes/<string:folio>/egreso", methods=["POST"])
@requiere_modulo("HOSPITALIZACION")
@blp.arguments(EgresoIn)
def egreso(d, folio):
    T = _T()
    o = T.OrdenHospitalizacion.query.filter_by(folio=folio).first_or_404()
    e = T.Estancia.query.filter_by(id_orden=o.id_orden).first()
    if e is None or e.egreso is not None:
        raise NegocioError("ERR-04", campo="estancia", formato="estancia abierta")
    if e.alta() is None:                 # RN-11: sin alta del especialista no hay egreso
        raise NegocioError("ERR-31")
    e.egreso = d["egreso"].replace(tzinfo=None)
    o.estado = "CERRADA"                 # libera al paciente para una nueva orden (ERR-29)
    db.session.commit()
    return _dict(o)
