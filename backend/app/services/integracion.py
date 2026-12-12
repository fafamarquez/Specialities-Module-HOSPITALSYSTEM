# -*- coding: utf-8 -*-
"""Integración con los módulos hermanos (RT-12) con el patrón Factory Method.

Cada fábrica concreta crea el payload JSON que espera su módulo; la clase base lo envía.
Si la URL del módulo no está configurada, el envío se simula (útil mientras los otros equipos no publiquen su API)."""
import logging
from abc import ABC, abstractmethod
import requests
from app.config import Configuracion
from app.db import db
from app.services.bitacora import registrar
from app.util import ahora, nombre_completo

log = logging.getLogger("integracion")


class PayloadIntegracion(ABC):
    @abstractmethod
    def a_json(self) -> dict: ...

    @abstractmethod
    def destino(self) -> str: ...


class IntegracionFactory(ABC):
    modulo = None

    @abstractmethod
    def crear_payload(self, entidad) -> PayloadIntegracion:
        """Método fábrica."""

    def enviar(self, entidad):
        p = self.crear_payload(entidad)
        base = Configuracion.get_instancia().urls_modulos.get(self.modulo, "")
        cuerpo = p.a_json()
        if not base:
            log.info("Integración simulada con %s %s: %s", self.modulo, p.destino(), cuerpo)
            return {"enviado": True, "simulado": True, "payload": cuerpo}
        try:
            r = requests.post(base.rstrip("/") + p.destino(), json=cuerpo, timeout=10)
            r.raise_for_status()
            return {"enviado": True, "simulado": False, "payload": cuerpo}
        except requests.RequestException as e:     # ERR-25: se conserva la operación local
            log.warning("Falla de integración con %s: %s", self.modulo, e)
            registrar("INTEGRACION_FALLIDA", self.modulo, p.destino())
            return {"enviado": False, "codigo": "ERR-25", "payload": cuerpo}


# ---------------------------------------------------------------- Farmacia
class RecetaPayload(PayloadIntegracion):
    def __init__(self, receta, datos):
        self.receta, self.datos = receta, datos

    def a_json(self):
        return self.datos

    def destino(self):
        return "/recetas"


class FarmaciaFactory(IntegracionFactory):
    modulo = "FARMACIA"

    def crear_payload(self, receta_y_datos):
        receta, datos = receta_y_datos
        return RecetaPayload(receta, datos)


# ---------------------------------------------------------------- Hospitalización
class OrdenPayload(PayloadIntegracion):
    def __init__(self, orden):
        self.orden = orden

    def a_json(self):
        from app.models.tablas import Paciente, Medico, Especialidad
        o = self.orden
        p, m = db.session.get(Paciente, o.id_paciente), db.session.get(Medico, o.id_medico)
        return {"folio": o.folio, "paciente": {"curp": p.curp, "id_externo": p.id_externo, "nombre": nombre_completo(p)},
                "medico": {"cedula": m.cedula_profesional, "nombre": nombre_completo(m),
                           "especialidad": db.session.get(Especialidad, m.id_especialidad).nombre},
                "diagnostico_cie10": o.codigo_cie10, "motivo": o.motivo, "indicaciones": o.indicaciones, "emitida_en": o.emitida_en.isoformat()}

    def destino(self):
        return "/ordenes"


class AltaPisoPayload(PayloadIntegracion):
    """RN-11: el especialista tratante autorizó el alta en piso; Hospitalización registra el egreso físico."""
    def __init__(self, orden, alta):
        self.orden, self.alta = orden, alta

    def a_json(self):
        from app.models.tablas import Medico
        m = db.session.get(Medico, self.alta.id_medico)
        return {"folio": self.orden.folio, "evento": "ALTA_AUTORIZADA", "indicaciones": self.alta.indicaciones,
                "medico": {"cedula": m.cedula_profesional, "nombre": nombre_completo(m)}, "firmada_en": self.alta.firmada_en.isoformat()}

    def destino(self):
        return f"/ordenes/{self.orden.folio}/alta"


class HospitalizacionFactory(IntegracionFactory):
    modulo = "HOSPITALIZACION"

    def crear_payload(self, orden):
        if isinstance(orden, tuple):          # (orden, alta): aviso de alta en piso
            return AltaPisoPayload(*orden)
        return OrdenPayload(orden)


# ---------------------------------------------------------------- Urgencias
class InterconsultaPayload(PayloadIntegracion):
    def __init__(self, interconsulta, evento):
        self.i, self.evento = interconsulta, evento

    def a_json(self):
        from app.models.tablas import Medico
        m = db.session.get(Medico, self.i.id_medico) if self.i.id_medico else None
        return {"folio_urgencias": self.i.folio_urgencias, "evento": self.evento, "estado": self.i.estado(),
                "especialista": {"cedula": m.cedula_profesional, "nombre": nombre_completo(m)} if m else None,
                "fecha": ahora().isoformat()}

    def destino(self):
        return f"/interconsultas/{self.i.folio_urgencias}/estado"


class UrgenciasFactory(IntegracionFactory):
    modulo = "URGENCIAS"

    def crear_payload(self, interconsulta_y_evento):
        i, evento = interconsulta_y_evento
        return InterconsultaPayload(i, evento)
