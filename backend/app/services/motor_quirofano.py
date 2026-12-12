# -*- coding: utf-8 -*-
"""MotorQuirofano: programación automática de los 4 quirófanos (RN-09, RN-08, RN-10).

RN-09: el especialista no elige sala ni hora. El motor recorre, desde la fecha preferida y durante DIAS_BUSQUEDA días,
la ventana quirúrgica del cirujano (jornada ± 2 h) en pasos de 15 min y toma el primer hueco en que
  - haya un quirófano libre (además, la restricción EXCLUDE de la BD impide traslapes por concurrencia),
  - el cirujano no tenga otra cirugía, cita de consulta activa ni ausencia, y
  - el paciente no tenga otra cirugía ni cita activa.
"""
import datetime as dt
from app.db import db
from app.errores import NegocioError
from app.models.dominio import id_estado
from app.services import agenda
from app.services.bitacora import registrar
from app.util import ahora, hoy

PASO = dt.timedelta(minutes=15)
DIAS_BUSQUEDA = 14


def _T():
    from app.models import tablas as T
    return T


class MotorQuirofano:
    def __init__(self):
        T = _T()
        self.quirofanos = db.session.query(T.Quirofano).filter_by(activo=True).order_by(T.Quirofano.id_quirofano).all()

    # ----------------------------------------------------------- consultas
    def _vigentes(self):
        T = _T()
        return db.session.query(T.ProgramacionQuirofano).filter(T.ProgramacionQuirofano.vigente.is_(True))

    def quirofano_libre(self, id_quirofano, ini, fin):
        T = _T()
        P = T.ProgramacionQuirofano
        return not self._vigentes().filter(P.id_quirofano == id_quirofano, P.inicio < fin, P.fin > ini).first()

    def ventanas(self, medico, fecha):
        T = _T()
        return db.session.get(T.Jornada, medico.id_jornada).ventanas_quirurgicas(fecha)

    def duracion(self, solicitud):
        T = _T()
        return dt.timedelta(minutes=db.session.get(T.Procedimiento, solicitud.id_procedimiento).duracion_estimada_min)

    def candidatos(self, solicitud, medico, desde_fecha, maximo=1, dias=None):
        """Huecos (quirófano, inicio, fin) en orden cronológico sin traslapes de sala, cirujano ni paciente."""
        T = _T()
        P = T.ProgramacionQuirofano
        dias = DIAS_BUSQUEDA if dias is None else dias
        dur, limite, out = self.duracion(solicitud), ahora(), []
        desde_fecha = max(desde_fecha, hoy())
        r_ini = dt.datetime.combine(desde_fecha, dt.time()) - dt.timedelta(hours=3)
        r_fin = dt.datetime.combine(desde_fecha + dt.timedelta(days=dias + 1), dt.time()) + dt.timedelta(hours=3)
        ocup_medico = agenda.intervalos_medico(medico.id_medico, r_ini, r_fin, excluir_solicitud=solicitud.id_solicitud)
        ocup_paciente = agenda.intervalos_paciente(solicitud.id_paciente, r_ini, r_fin, excluir_solicitud=solicitud.id_solicitud)
        salas = {q.id_quirofano: [] for q in self.quirofanos}
        for p in self._vigentes().filter(P.inicio < r_fin, P.fin > r_ini):
            salas.setdefault(p.id_quirofano, []).append((p.inicio, p.fin))
        for k in range(dias):
            fecha = desde_fecha + dt.timedelta(days=k)
            for a, b in self.ventanas(medico, fecha):
                t = a
                while t + dur <= b:
                    f = t + dur
                    if t > limite and not agenda.cruza(ocup_medico, t, f) and not agenda.cruza(ocup_paciente, t, f):
                        for q in self.quirofanos:
                            if not agenda.cruza(salas[q.id_quirofano], t, f):
                                out.append((q, t, f))
                                break
                        if len(out) >= maximo:
                            return out
                    t += PASO
        return out

    # ----------------------------------------------------------- acciones
    def programar(self, solicitud, quirofano, ini, fin, motivo=None):
        T = _T()
        previa = self._vigentes().filter(T.ProgramacionQuirofano.id_solicitud == solicitud.id_solicitud).first()
        p = T.ProgramacionQuirofano(id_solicitud=solicitud.id_solicitud, id_quirofano=quirofano.id_quirofano, inicio=ini, fin=fin,
                                    vigente=True, motivo_cambio=motivo)
        db.session.add(p)
        solicitud.id_estado_cirugia = id_estado("estado_cirugia", "REPROGRAMADA" if previa or motivo else "PROGRAMADA")
        db.session.flush()          # la restricción EXCLUDE de la BD garantiza que no haya traslapes (RNF-10)
        return p

    def asignar(self, solicitud):
        """RN-09: asigna automáticamente el primer hueco válido; ERR-18 si no hay ninguno en DIAS_BUSQUEDA días."""
        T = _T()
        if solicitud.es_emergencia:
            return self._emergencia(solicitud)
        medico = db.session.get(T.Medico, solicitud.id_medico)
        c = self.candidatos(solicitud, medico, solicitud.fecha_preferida)
        if not c:
            raise NegocioError("ERR-18", detalle={"fecha_preferida": solicitud.fecha_preferida, "dias_revisados": DIAS_BUSQUEDA})
        q, a, b = c[0]
        return self.programar(solicitud, q, a, b)

    def _emergencia(self, solicitud):
        """RN-10: quirófano libre inmediato o desplazamiento de las electivas que estorben."""
        T = _T()
        P, S = T.ProgramacionQuirofano, T.SolicitudQuirofano
        n = ahora()
        ini = n.replace(second=0) + dt.timedelta(minutes=(5 - n.minute % 5) % 5 or 5)
        fin = ini + self.duracion(solicitud)
        for q in self.quirofanos:
            if self.quirofano_libre(q.id_quirofano, ini, fin):
                return self.programar(solicitud, q, ini, fin)
        en_curso = id_estado("estado_cirugia", "EN_CURSO")
        mejor = None
        for q in self.quirofanos:
            estorban = self._vigentes().join(S, S.id_solicitud == P.id_solicitud).filter(
                P.id_quirofano == q.id_quirofano, P.inicio < fin, P.fin > ini).order_by(P.inicio).all()
            sols = [db.session.get(S, e.id_solicitud) for e in estorban]
            if any(s.es_emergencia or s.id_estado_cirugia == en_curso for s in sols):
                continue
            clave = (len(estorban), estorban[0].inicio)
            if mejor is None or clave < mejor[0]:
                mejor = (clave, q, estorban, sols)
        if mejor is None:
            raise NegocioError("ERR-18")
        _, q, estorban, sols = mejor
        for prog, sol in zip(estorban, sols):
            prog.vigente = False
            prog.motivo_cambio = f"Desplazada por emergencia (solicitud {solicitud.id_solicitud})"
        db.session.flush()
        p = self.programar(solicitud, q, ini, fin)
        for prog, sol in zip(estorban, sols):      # reprograma cada electiva desplazada en su siguiente ventana válida
            medico = db.session.get(T.Medico, sol.id_medico)
            c = self.candidatos(sol, medico, prog.inicio.date())
            if c:
                self.programar(sol, c[0][0], c[0][1], c[0][2], motivo="Reprogramada por emergencia")
            else:
                sol.id_estado_cirugia = id_estado("estado_cirugia", "SOLICITADA")
            registrar("REPROGRAMACION_EMERGENCIA", "solicitud_quirofano", sol.id_solicitud)
        return p
