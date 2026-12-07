# -*- coding: utf-8 -*-
"""Controladores (la «C» de MVC): un Blueprint de Flask por controlador del diagrama de clases."""
from flask import abort
from app.db import db
from app.errores import NegocioError

TARIFA_MIN, TARIFA_MAX = 1200, 2000      # RN-04 (entrevista con el cliente)


def obtener(modelo, id_):
    obj = db.session.get(modelo, id_)
    if obj is None:
        abort(404)
    return obj


def validar_tarifa(monto):
    if monto is None or not (TARIFA_MIN <= monto <= TARIFA_MAX):
        raise NegocioError("ERR-22")


def blueprints():
    from app.controllers import (auth, admin, citas, expediente, consultas, interconsultas, alta, recetas, quirofano,
                                 hospitalizacion, honorarios, academico)
    return [m.blp for m in (auth, admin, citas, expediente, consultas, interconsultas, alta, recetas, quirofano,
                            hospitalizacion, honorarios, academico)]
