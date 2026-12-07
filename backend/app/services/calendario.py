# -*- coding: utf-8 -*-
"""CalendarioHabil: horas hábiles para la vigencia de recetas controladas (RN-07) y ventana de surtimiento (RN-07)."""
import datetime as dt
from app.db import db

SURTIMIENTO = (dt.time(9), dt.time(14))   # RN-07: lunes a viernes de 9:00 a 14:00


class CalendarioHabil:
    def __init__(self):
        from app.models.tablas import DiaFestivo
        self._festivos = {f.fecha for f in db.session.query(DiaFestivo).all()}

    def es_habil(self, fecha):
        return fecha.weekday() < 5 and fecha not in self._festivos

    def sumar_horas_habiles(self, desde, horas):
        """Suma horas contando solo el tiempo que cae en días hábiles (misma regla que la función SQL)."""
        t, resto = desde, dt.timedelta(hours=horas)
        while True:
            fin_dia = dt.datetime.combine(t.date() + dt.timedelta(days=1), dt.time())
            if self.es_habil(t.date()):
                if resto <= fin_dia - t:
                    return t + resto
                resto -= fin_dia - t
            t = fin_dia

    def surtible(self, momento, vigencia_hasta):
        """¿Puede Farmacia surtir un controlado en este momento?"""
        return (self.es_habil(momento.date()) and SURTIMIENTO[0] <= momento.time() < SURTIMIENTO[1]
                and (vigencia_hasta is None or momento <= vigencia_hasta))
