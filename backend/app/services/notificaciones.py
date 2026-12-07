# -*- coding: utf-8 -*-
"""Notificaciones al paciente (RT-13) con el patrón Factory Method.

NotificadorFactory define el método fábrica crear_notificador(); FabricaSMS y FabricaCorreo deciden qué
Notificador concreto se crea. Si el proveedor no está configurado, el envío se simula y queda en el log."""
import logging
import secrets
import smtplib
from abc import ABC, abstractmethod
from email.message import EmailMessage
import requests
from app.config import Configuracion
from app.db import db

log = logging.getLogger("notificaciones")


class Notificador(ABC):
    @abstractmethod
    def enviar(self, destino, mensaje): ...


class NotificadorSMS(Notificador):
    def enviar(self, destino, mensaje):
        cfg = Configuracion.get_instancia()
        if not cfg.sms_url:
            log.info("SMS simulado a %s: %s", destino, mensaje)
            return True
        r = requests.post(cfg.sms_url, json={"to": destino, "message": mensaje}, headers={"Authorization": f"Bearer {cfg.sms_token}"}, timeout=10)
        return r.ok


class NotificadorCorreo(Notificador):
    def enviar(self, destino, mensaje):
        cfg = Configuracion.get_instancia()
        if not cfg.smtp_host:
            log.info("Correo simulado a %s: %s", destino, mensaje)
            return True
        m = EmailMessage()
        m["Subject"], m["From"], m["To"] = "Su cita de especialidad", cfg.smtp_usuario, destino
        m.set_content(mensaje)
        with smtplib.SMTP(cfg.smtp_host, cfg.smtp_puerto, timeout=10) as s:
            s.starttls()
            s.login(cfg.smtp_usuario, cfg.smtp_contrasena)
            s.send_message(m)
        return True


class NotificadorFactory(ABC):
    canal = None

    @abstractmethod
    def crear_notificador(self) -> Notificador:
        """Método fábrica."""

    def destino(self, paciente):
        return paciente.telefono

    def notificar(self, cita, texto, con_enlace=True):
        """Registra la notificación, genera el enlace de reprogramación (RN-16) y la envía."""
        from app.models.tablas import Notificacion, Paciente
        paciente = db.session.get(Paciente, cita.id_paciente)
        destino = self.destino(paciente)
        if not destino:
            return None
        token = secrets.token_urlsafe(32)[:43] if con_enlace else None
        n = Notificacion(id_cita=cita.id_cita, canal=self.canal, token_enlace=token, estado_envio="PENDIENTE")
        db.session.add(n)
        cfg = Configuracion.get_instancia()
        if token:
            texto = f"{texto} Para reprogramar: {cfg.url_front}/reprogramar/{token}"
        try:
            ok = self.crear_notificador().enviar(destino, texto)
        except Exception as e:      # ERR-25: el fallo no revierte la operación de negocio
            log.warning("Falla de notificación: %s", e)
            ok = False
        n.estado_envio = "ENVIADA" if ok else "FALLIDA"
        return n


class FabricaSMS(NotificadorFactory):
    canal = "SMS"

    def crear_notificador(self):
        return NotificadorSMS()


class FabricaCorreo(NotificadorFactory):
    canal = "CORREO"

    def crear_notificador(self):
        return NotificadorCorreo()

    def destino(self, paciente):
        return paciente.correo


def notificar_paciente(cita, texto):
    """SMS siempre; correo si el paciente lo tiene registrado. El enlace de reprogramación va en el SMS."""
    n = FabricaSMS().notificar(cita, texto)
    FabricaCorreo().notificar(cita, texto, con_enlace=False)
    return n
