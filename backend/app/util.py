# -*- coding: utf-8 -*-
"""Utilidades comunes: hora local, serialización JSON y conversión de modelos a diccionarios."""
import datetime as dt
import decimal
from zoneinfo import ZoneInfo
from flask.json.provider import DefaultJSONProvider
from app.config import Configuracion


def ahora():
    """Hora local del complejo sin zona (las columnas TIMESTAMP no guardan zona)."""
    return dt.datetime.now(ZoneInfo(Configuracion.get_instancia().zona_horaria)).replace(tzinfo=None, microsecond=0)


def hoy():
    return ahora().date()


class JSONProvider(DefaultJSONProvider):
    ensure_ascii = False
    sort_keys = False

    @staticmethod
    def default(o):
        if isinstance(o, (dt.datetime, dt.date, dt.time)):
            return o.isoformat()
        if isinstance(o, decimal.Decimal):
            return float(o)
        return DefaultJSONProvider.default(o)


def fila(obj, excluir=()):
    """Convierte un modelo SQLAlchemy en diccionario con sus columnas."""
    if obj is None:
        return None
    return {c.key: getattr(obj, c.key) for c in obj.__table__.columns if c.key not in excluir}


def filas(objs, excluir=()):
    return [fila(o, excluir) for o in objs]


def nombre_completo(p):
    return " ".join(x for x in (p.nombres, p.primer_apellido, p.segundo_apellido) if x)


def edad(fecha_nacimiento, en=None):
    en = en or hoy()
    return en.year - fecha_nacimiento.year - ((en.month, en.day) < (fecha_nacimiento.month, fecha_nacimiento.day))
