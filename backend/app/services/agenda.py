# -*- coding: utf-8 -*-
"""Agenda unificada: ningún médico ni paciente puede tener dos compromisos traslapados.

Compromisos que se cruzan entre sí: citas activas (bloques de consulta), cirugías con programación vigente y,
para el médico, sus ausencias. Lo usan la disponibilidad de citas (RN-15) y el motor de quirófano (RN-09).
"""
import datetime as dt
from app.config import Configuracion
from app.db import db
from app.models.dominio import id_estado, CitaMixin


def _T():
    from app.models import tablas as T
    return T


def _bloque():
    return dt.timedelta(minutes=Configuracion.get_instancia().minutos_bloque)


def _activos():
    return [id_estado("estado_cita", n) for n in CitaMixin.ACTIVAS]


def intervalos_medico(id_medico, desde, hasta, excluir_cita=None, excluir_solicitud=None):
    """Lista de (inicio, fin) ocupados del médico que se cruzan con [desde, hasta)."""
    T = _T()
    b = _bloque()
    out = []
    q = db.session.query(T.Cita.inicio).filter(T.Cita.id_medico == id_medico, T.Cita.inicio < hasta, T.Cita.inicio > desde - b,
                                              T.Cita.id_estado_cita.in_(_activos()))
    if excluir_cita:
        q = q.filter(T.Cita.id_cita != excluir_cita)
    out += [(i, i + b) for (i,) in q]
    P, S = T.ProgramacionQuirofano, T.SolicitudQuirofano
    q = db.session.query(P.inicio, P.fin).join(S, S.id_solicitud == P.id_solicitud).filter(
        P.vigente.is_(True), S.id_medico == id_medico, P.inicio < hasta, P.fin > desde)
    if excluir_solicitud:
        q = q.filter(S.id_solicitud != excluir_solicitud)
    out += list(q)
    A = T.Ausencia
    out += list(db.session.query(A.inicio, A.fin).filter(A.id_medico == id_medico, A.inicio < hasta, A.fin > desde))
    return out


def intervalos_paciente(id_paciente, desde, hasta, excluir_cita=None, excluir_solicitud=None):
    """Lista de (inicio, fin) ocupados del paciente (citas activas y cirugías vigentes)."""
    T = _T()
    b = _bloque()
    q = db.session.query(T.Cita.inicio).filter(T.Cita.id_paciente == id_paciente, T.Cita.inicio < hasta, T.Cita.inicio > desde - b,
                                              T.Cita.id_estado_cita.in_(_activos()))
    if excluir_cita:
        q = q.filter(T.Cita.id_cita != excluir_cita)
    out = [(i, i + b) for (i,) in q]
    P, S = T.ProgramacionQuirofano, T.SolicitudQuirofano
    q = db.session.query(P.inicio, P.fin).join(S, S.id_solicitud == P.id_solicitud).filter(
        P.vigente.is_(True), S.id_paciente == id_paciente, P.inicio < hasta, P.fin > desde)
    if excluir_solicitud:
        q = q.filter(S.id_solicitud != excluir_solicitud)
    return out + list(q)


def cruza(intervalos, ini, fin):
    return any(a < fin and ini < b for a, b in intervalos)


def medico_ocupado(id_medico, ini, fin, **excluir):
    return cruza(intervalos_medico(id_medico, ini, fin, **excluir), ini, fin)


def paciente_ocupado(id_paciente, ini, fin, **excluir):
    return cruza(intervalos_paciente(id_paciente, ini, fin, **excluir), ini, fin)
