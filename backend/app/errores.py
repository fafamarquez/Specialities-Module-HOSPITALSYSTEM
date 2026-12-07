# -*- coding: utf-8 -*-
"""Errores de negocio con los identificadores ERR-xx del documento y su traducción a respuestas JSON."""
import re
from flask import jsonify
from sqlalchemy.exc import IntegrityError, DBAPIError
from app.catalogo import ERRORES, MENSAJES


class _Seguro(dict):
    def __missing__(self, k):
        return "{" + k + "}"


def texto(codigo, **datos):
    base = ERRORES.get(codigo) or {"mensaje": MENSAJES.get(codigo, codigo)}
    return base["mensaje"].format_map(_Seguro(**{k: str(v) for k, v in datos.items()}))


def mensaje(codigo, **datos):
    """Mensajes de confirmación MSG-xx."""
    return {"codigo": codigo, "mensaje": MENSAJES[codigo].format_map(_Seguro(**{k: str(v) for k, v in datos.items()}))}


class NegocioError(Exception):
    def __init__(self, codigo, detalle=None, **datos):
        super().__init__(codigo)
        self.codigo = codigo
        self.http = ERRORES[codigo]["http"]
        self.mensaje = texto(codigo, **datos)
        self.detalle = detalle

    def cuerpo(self):
        c = {"codigo": self.codigo, "mensaje": self.mensaje}
        if self.detalle is not None:
            c["detalle"] = self.detalle
        return c


# Restricciones de la BD -> códigos de error del documento
RESTRICCIONES = {
    "ux_cita_medico_bloque": "ERR-09",
    "ux_orden_activa": "ERR-29",
    "programacion_quirofano_id_quirofano_tsrange_excl": "ERR-18",
    "tarifa_consulta_monto_check": "ERR-22",
    "evaluacion_calificacion_check": "ERR-27",
    "cita_primera_vez_id_referencia_key": "ERR-07",
}


def traducir_bd(exc):
    orig = getattr(exc, "orig", None)
    diag = getattr(orig, "diag", None)
    nombre = getattr(diag, "constraint_name", None) or ""
    msg = str(orig or exc)
    m = re.search(r"(ERR-\d\d)", msg)
    if m:                       # error lanzado por un disparador
        return NegocioError(m.group(1))
    for clave, codigo in RESTRICCIONES.items():
        if clave in nombre or clave in msg:
            return NegocioError(codigo)
    sqlstate = getattr(orig, "sqlstate", "")
    if sqlstate == "23505":
        campo = nombre.replace("_key", "")
        return NegocioError("ERR-23", campo=campo, valor="(duplicado)")
    if sqlstate in ("23514", "22P02", "22007", "22008", "23502"):
        return NegocioError("ERR-04", campo=nombre or "dato", formato="valor permitido")
    if sqlstate == "23P01":
        return NegocioError("ERR-18")
    if sqlstate == "23503":
        return NegocioError("ERR-04", campo=nombre or "referencia", formato="un registro existente")
    return None


def registrar(app):
    from app.db import db

    @app.errorhandler(NegocioError)
    def _negocio(e):
        db.session.rollback()
        return jsonify(e.cuerpo()), e.http

    @app.errorhandler(IntegrityError)
    @app.errorhandler(DBAPIError)
    def _bd(e):
        db.session.rollback()
        n = traducir_bd(e)
        if n is None:
            app.logger.exception(e)
            return jsonify({"codigo": "ERROR", "mensaje": "Error interno de base de datos."}), 500
        return jsonify(n.cuerpo()), n.http

    @app.errorhandler(422)
    def _validacion(e):
        # flask-smorest/webargs: errores de marshmallow
        datos = getattr(e, "data", {}) or {}
        mensajes = datos.get("messages") or datos.get("errors") or {}
        faltantes = [k for loc in mensajes.values() if isinstance(loc, dict) for k, v in loc.items()
                     if any("Missing data" in str(x) for x in (v if isinstance(v, list) else [v]))]
        codigo = "ERR-03" if faltantes else "ERR-04"
        cuerpo = {"codigo": codigo, "mensaje": texto(codigo, campo=", ".join(mensajes.get("json", {}).keys()) if isinstance(mensajes.get("json"), dict) else "dato", formato="ver detalle"),
                  "detalle": mensajes}
        return jsonify(cuerpo), 422

    @app.errorhandler(404)
    def _no_existe(e):
        return jsonify({"codigo": "NO_ENCONTRADO", "mensaje": "El recurso solicitado no existe."}), 404
