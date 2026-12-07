# -*- coding: utf-8 -*-
"""Disponibilidad de citas (RN-15): bloques de consulta ∩ jornada, sin ausencias, citas activas ni cirugías del médico
(y, al agendar, sin otra cita o cirugía del paciente a la misma hora)."""
import datetime as dt
from sqlalchemy import and_
from app.config import Configuracion
from app.db import db
from app.errores import NegocioError
from app.models.dominio import id_estado, CitaMixin
from app.services import agenda
from app.util import ahora


def _modelos():
    from app.models import tablas as T
    return T


def ids_activos():
    return [id_estado("estado_cita", n) for n in CitaMixin.ACTIVAS]


def ausencias(id_medico, desde, hasta):
    T = _modelos()
    return db.session.query(T.Ausencia).filter(T.Ausencia.id_medico == id_medico, T.Ausencia.inicio < hasta, T.Ausencia.fin > desde).all()


def bloques(medico, desde, hasta, solo_libres=True):
    """Lista de inicios de bloque disponibles para el médico entre dos fechas."""
    T = _modelos()
    cfg = Configuracion.get_instancia()
    jornada = db.session.get(T.Jornada, medico.id_jornada)
    paso = dt.timedelta(minutes=cfg.minutos_bloque)
    festivos = {f.fecha for f in db.session.query(T.DiaFestivo).filter(T.DiaFestivo.fecha.between(desde.date(), hasta.date()))}
    if solo_libres:                       # citas activas, cirugías vigentes y ausencias del médico
        ocup = agenda.intervalos_medico(medico.id_medico, desde, hasta + paso)
    else:
        ocup = [(a.inicio, a.fin) for a in ausencias(medico.id_medico, desde, hasta + paso)]
    limite = ahora()
    out = []
    d = desde.date()
    while d <= hasta.date():
        if d.weekday() in cfg.dias_consulta and d not in festivos:
            for ini, fin in jornada.intervalos_consulta(d):
                t = ini
                while t + paso <= fin:
                    if desde <= t < hasta and t > limite and not agenda.cruza(ocup, t, t + paso):
                        out.append(t)
                    t += paso
        d += dt.timedelta(days=1)
    return out


def validar_bloque(medico, inicio, id_paciente=None, excluir_cita=None):
    """ERR-08 si el bloque no pertenece al horario del médico; ERR-09 si el médico está ocupado (cita, cirugía o
    ausencia); ERR-32 si el paciente ya tiene otra cita o cirugía a esa hora."""
    T = _modelos()
    cfg = Configuracion.get_instancia()
    jornada = db.session.get(T.Jornada, medico.id_jornada)
    paso = dt.timedelta(minutes=cfg.minutos_bloque)
    alineado = inicio.second == 0 and inicio.minute % cfg.minutos_bloque == 0
    dentro = any(a <= inicio and inicio + paso <= b for a, b in jornada.intervalos_consulta(inicio.date()))
    festivo = db.session.get(T.DiaFestivo, inicio.date()) is not None
    if not (alineado and dentro and inicio.weekday() in cfg.dias_consulta and not festivo) or inicio <= ahora():
        raise NegocioError("ERR-08")
    if agenda.medico_ocupado(medico.id_medico, inicio, inicio + paso, excluir_cita=excluir_cita):
        raise NegocioError("ERR-09")
    if id_paciente is not None and agenda.paciente_ocupado(id_paciente, inicio, inicio + paso, excluir_cita=excluir_cita):
        raise NegocioError("ERR-32")
