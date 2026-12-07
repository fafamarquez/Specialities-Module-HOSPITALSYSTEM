# -*- coding: utf-8 -*-
"""ReasignadorCitas: reasignación automática por ausencia médica (RN-03)."""
from app.db import db
from app.errores import NegocioError, texto
from app.models.dominio import id_estado, CitaMixin
from app.services.disponibilidad import validar_bloque
from app.services.notificaciones import notificar_paciente
from app.util import nombre_completo


class ReasignadorCitas:
    def reasignar_afectadas(self, ausencia):
        from app.models.tablas import Cita, Medico, HistorialCita
        medico = db.session.get(Medico, ausencia.id_medico)
        activos = [id_estado("estado_cita", n) for n in CitaMixin.ACTIVAS]
        citas = db.session.query(Cita).filter(Cita.id_medico == medico.id_medico, Cita.inicio >= ausencia.inicio,
                                              Cita.inicio < ausencia.fin, Cita.id_estado_cita.in_(activos)).order_by(Cita.inicio).all()
        candidatos = db.session.query(Medico).filter(Medico.id_especialidad == medico.id_especialidad, Medico.id_medico != medico.id_medico,
                                                     Medico.fecha_baja.is_(None)).order_by(Medico.id_medico).all()
        resultado = {"reasignadas": [], "pendientes": []}
        for cita in citas:
            nuevo = None
            for c in candidatos:
                try:
                    validar_bloque(c, cita.inicio)
                    nuevo = c
                    break
                except NegocioError:
                    continue
            if nuevo:
                db.session.add(HistorialCita(id_cita=cita.id_cita, tipo="REASIGNACION", id_medico_anterior=medico.id_medico,
                                             id_medico_nuevo=nuevo.id_medico, inicio_anterior=cita.inicio, inicio_nuevo=cita.inicio,
                                             id_ausencia=ausencia.id_ausencia))
                cita.id_medico = nuevo.id_medico
                cita.id_estado_cita = id_estado("estado_cita", "REASIGNADA")
                db.session.flush()
                notificar_paciente(cita, f"Su cita del {cita.inicio:%d/%m/%Y %H:%M} fue reasignada al Dr(a). {nombre_completo(nuevo)} por ausencia de su médico.")
                resultado["reasignadas"].append({"id_cita": cita.id_cita, "id_medico_nuevo": nuevo.id_medico})
            else:
                cita.id_estado_cita = id_estado("estado_cita", "REPROGRAMADA")
                notificar_paciente(cita, f"Su cita del {cita.inicio:%d/%m/%Y %H:%M} debe reprogramarse por ausencia de su médico.")
                resultado["pendientes"].append({"id_cita": cita.id_cita, "codigo": "ERR-12",
                                                "mensaje": texto("ERR-12", fecha=f"{cita.inicio:%d/%m/%Y}", hora=f"{cita.inicio:%H:%M}")})
        return resultado
