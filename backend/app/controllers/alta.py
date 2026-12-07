# -*- coding: utf-8 -*-
"""AltaController: alta médica (CU-05, RN-11): conjunta con doble firma tras interconsulta, o en piso solo por el
especialista tratante."""
from flask_smorest import Blueprint
from app.controllers import obtener
from app.controllers.interconsultas import interconsulta_propia, _dict
from app.db import db
from app.errores import NegocioError, mensaje, texto
from app.models.dominio import id_estado
from app.controllers.hospitalizacion import _dict as orden_dict
from app.schemas import FirmaEspecialistaIn, FirmaUrgenciasIn, AltaPisoIn
from app.security import requiere, requiere_modulo, verificar_contrasena, medico_actual, ESPECIALISTA
from app.services.bitacora import registrar
from app.services.integracion import UrgenciasFactory, HospitalizacionFactory
from flask import g

blp = Blueprint("alta", __name__, url_prefix="/api", description="AltaController — alta médica conjunta")


def _T():
    from app.models import tablas as T
    return T


def _firmar(i, rol, firmante, indicaciones):
    T = _T()
    if not T.Valoracion.query.filter_by(id_interconsulta=i.id_interconsulta).first():
        raise NegocioError("ERR-03", detalle={"faltante": "valoración del especialista"})
    if T.FirmaAlta.query.filter_by(id_interconsulta=i.id_interconsulta, rol_firmante=rol).first():
        raise NegocioError("ERR-23", campo="firma", valor=rol)
    db.session.add(T.FirmaAlta(id_interconsulta=i.id_interconsulta, rol_firmante=rol, firmante=firmante, indicaciones=indicaciones))
    db.session.flush()
    if i.alta_autorizada():
        i.id_estado_interconsulta = id_estado("estado_interconsulta", "CERRADA")
        db.session.flush()
        envio = UrgenciasFactory().enviar((i, "ALTA_AUTORIZADA")) if rol == "ESPECIALISTA" else None
        registrar("CAMBIO", "interconsulta", i.id_interconsulta)
        db.session.commit()
        return {**_dict(i), "integracion": envio, **mensaje("MSG-06")}, 200
    i.id_estado_interconsulta = id_estado("estado_interconsulta", "ALTA_PENDIENTE")
    db.session.flush()
    falta = "médico de urgencias" if rol == "ESPECIALISTA" else "especialista"
    envio = UrgenciasFactory().enviar((i, "FIRMA_ESPECIALISTA")) if rol == "ESPECIALISTA" else None
    registrar("CAMBIO", "interconsulta", i.id_interconsulta)
    db.session.commit()
    return {**_dict(i), "integracion": envio, **mensaje("MSG-11", rol=falta), "aviso": {"codigo": "ERR-14", "mensaje": texto("ERR-14", rol=falta)}}, 202


@blp.route("/interconsultas/<int:id_interconsulta>/firmas", methods=["POST"])
@requiere(ESPECIALISTA)
@blp.arguments(FirmaEspecialistaIn)
def firmar_especialista(d, id_interconsulta):
    i, m = interconsulta_propia(id_interconsulta)
    if not verificar_contrasena(g.usuario.hash_contrasena, d["contrasena"]):
        raise NegocioError("ERR-04", campo="contraseña", formato="la contraseña de su cuenta (firma electrónica)")
    return _firmar(i, "ESPECIALISTA", m.cedula_profesional, d["indicaciones"])


@blp.route("/integracion/urgencias/interconsultas/<string:folio>/firma", methods=["POST"])
@requiere_modulo("URGENCIAS")
@blp.arguments(FirmaUrgenciasIn)
def firmar_urgencias(d, folio):
    T = _T()
    i = T.Interconsulta.query.filter_by(folio_urgencias=folio).first()
    if i is None or i.estado() == "CERRADA":
        raise NegocioError("ERR-13")
    return _firmar(i, "URGENCIAS", d["firmante"], d["indicaciones"])


@blp.route("/ordenes-hospitalizacion/<string:folio>/alta", methods=["POST"])
@requiere(ESPECIALISTA)
@blp.arguments(AltaPisoIn)
def alta_piso(d, folio):
    """RN-11: en piso solo el especialista tratante (quien emitió la orden) autoriza el alta; Hospitalización
    registra después el egreso físico."""
    T = _T()
    o = T.OrdenHospitalizacion.query.filter_by(folio=folio).first_or_404()
    m = medico_actual()
    if o.id_medico != m.id_medico:
        raise NegocioError("ERR-02")
    e = T.Estancia.query.filter_by(id_orden=o.id_orden).first()
    if o.estado != "ACEPTADA" or e is None or e.egreso is not None:
        raise NegocioError("ERR-04", campo="estancia", formato="paciente internado en piso")
    if e.alta() is not None:
        raise NegocioError("ERR-23", campo="alta", valor=folio)
    if not verificar_contrasena(g.usuario.hash_contrasena, d["contrasena"]):
        raise NegocioError("ERR-04", campo="contraseña", formato="la contraseña de su cuenta (firma electrónica)")
    alta = T.AltaHospitalizacion(id_estancia=e.id_estancia, id_medico=m.id_medico, indicaciones=d["indicaciones"])
    db.session.add(alta)
    db.session.flush()
    envio = HospitalizacionFactory().enviar((o, alta))
    registrar("ALTA", "alta_hospitalizacion", e.id_estancia)
    db.session.commit()
    return {**orden_dict(o), "integracion": {k: v for k, v in envio.items() if k != "payload"}, **mensaje("MSG-13", folio=o.folio)}, 201
