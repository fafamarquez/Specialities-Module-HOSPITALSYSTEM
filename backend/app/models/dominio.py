# -*- coding: utf-8 -*-
"""Lógica de negocio de las entidades (la «M» de MVC). Cada mixin se combina con su modelo generado en tablas.py."""
import datetime as dt
from functools import lru_cache

VIGENCIA_REFERENCIA_DIAS = 15            # RN-01
VENTANA_QUIRURGICA = dt.timedelta(hours=2)   # RN-09
HORARIOS_CONSULTA = [(dt.time(9), dt.time(14)), (dt.time(15), dt.time(20))]   # RN-15
GRADOS_QUIROFANO = ("R3", "R4")          # RN-12
MINIMO_ESPECIALIDADES = 20               # RN-04


@lru_cache(maxsize=None)
def id_estado(tabla, nombre):
    """Identificador de un estado de catálogo por nombre (estado_cita, estado_interconsulta, estado_cirugia)."""
    from app.models import tablas
    from app.db import db
    modelo = tablas.TABLAS[tabla]
    pk = [c for c in modelo.__table__.primary_key.columns][0].key
    obj = db.session.query(modelo).filter_by(nombre=nombre).one()
    return getattr(obj, pk)


def nombre_estado(tabla, id_):
    from app.models import tablas
    from app.db import db
    return db.session.get(tablas.TABLAS[tabla], id_).nombre


class ReferenciaMixin:
    def vence_el(self):
        return self.fecha_emision + dt.timedelta(days=VIGENCIA_REFERENCIA_DIAS)

    def es_vigente(self, fecha):
        return fecha <= self.vence_el()

    def fue_utilizada(self):
        from app.models.tablas import CitaPrimeraVez
        return CitaPrimeraVez.query.filter_by(id_referencia=self.id_referencia).first() is not None


class CitaMixin:
    ACTIVAS = ("PROGRAMADA", "REASIGNADA", "REPROGRAMADA")

    def esta_activa(self):
        return nombre_estado("estado_cita", self.id_estado_cita) in self.ACTIVAS

    def fin(self, minutos=30):
        return self.inicio + dt.timedelta(minutes=minutos)


class ConsultaMixin:
    def esta_firmada(self):
        return self.firmada_en is not None


class JornadaMixin:
    def contiene(self, hora):
        return self.hora_entrada <= hora < self.hora_salida

    def ventanas_quirurgicas(self, fecha):
        """RN-09: dentro de la jornada o hasta 2 h antes de la entrada / 2 h después de la salida."""
        entrada = dt.datetime.combine(fecha, self.hora_entrada)
        salida = dt.datetime.combine(fecha, self.hora_salida)
        return [(entrada - VENTANA_QUIRURGICA, salida + VENTANA_QUIRURGICA)]

    def intervalos_consulta(self, fecha):
        """RN-15: intersección del horario de consulta con la jornada."""
        out = []
        for a, b in HORARIOS_CONSULTA:
            ini, fin = max(a, self.hora_entrada), min(b, self.hora_salida)
            if ini < fin:
                out.append((dt.datetime.combine(fecha, ini), dt.datetime.combine(fecha, fin)))
        return out


class MedicoMixin:
    def esta_activo(self):
        return self.fecha_baja is None


class ResidenteMixin:
    def puede_entrar_a_quirofano(self):
        return self.grado in GRADOS_QUIROFANO


class InterconsultaMixin:
    def firmas(self):
        from app.models.tablas import FirmaAlta
        return FirmaAlta.query.filter_by(id_interconsulta=self.id_interconsulta).all()

    def alta_autorizada(self):
        return {f.rol_firmante for f in self.firmas()} == {"ESPECIALISTA", "URGENCIAS"}

    def estado(self):
        return nombre_estado("estado_interconsulta", self.id_estado_interconsulta)


class ProgramacionQuirofanoMixin:
    def traslapa(self, inicio, fin):
        return self.inicio < fin and inicio < self.fin


class EstanciaMixin:
    def dias(self, hasta=None):
        """RN-13: días cobrables de estancia; una estancia del mismo día cuenta como 1."""
        fin = self.egreso or hasta
        return max((fin.date() - self.ingreso.date()).days, 1)

    def alta(self):
        from app.models.tablas import AltaHospitalizacion
        return AltaHospitalizacion.query.filter_by(id_estancia=self.id_estancia).first()


class TarifaHospitalizacionMixin:
    @staticmethod
    def ciclos(dias):
        """RN-13: ciclos de 2 a 3 días: ceil(días / 3), mínimo 1 (5 = 3+2 → 2; 7 = 3+2+2 → 3)."""
        return max(-(-dias // 3), 1)


class VinculacionAcademicaMixin:
    def vigente(self, fecha):
        return self.inicio <= fecha and (self.fin is None or self.fin >= fecha)
