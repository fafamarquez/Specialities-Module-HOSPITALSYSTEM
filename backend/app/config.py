# -*- coding: utf-8 -*-
"""Configuración del módulo (patrón Singleton). Lee variables de entorno o el archivo .env (RT-14)."""
import os
from dotenv import load_dotenv


class Configuracion:
    _instancia = None

    def __init__(self):
        if Configuracion._instancia is not None:
            raise RuntimeError("Use Configuracion.get_instancia()")
        load_dotenv()
        e = os.environ.get
        self.url_bd = self._normalizar_url(e("DATABASE_URL", "postgresql+psycopg://postgres@localhost:5432/especialidades"))
        self.jwt_secreto = e("JWT_SECRET", "cambie-este-secreto")
        self.jwt_minutos = int(e("JWT_MINUTOS", "15"))                    # RNF-3: 15 min de inactividad
        self.zona_horaria = e("ZONA_HORARIA", "America/Mexico_City")
        self.dias_consulta = [int(x) for x in e("DIAS_CONSULTA", "0,1,2,3,4").split(",")]  # 0 = lunes
        self.dias_agenda = int(e("DIAS_AGENDA", "30"))
        self.minutos_bloque = int(e("MINUTOS_BLOQUE", "30"))
        self.telefono_complejo = e("TELEFONO_COMPLEJO", "55 0000 0000")
        self.url_front = e("URL_FRONT", "http://localhost:4200")
        # Módulos hermanos: si la URL está vacía la integración funciona en modo simulado
        self.urls_modulos = {
            "FARMACIA": e("URL_FARMACIA", ""),
            "HOSPITALIZACION": e("URL_HOSPITALIZACION", ""),
            "URGENCIAS": e("URL_URGENCIAS", ""),
        }
        # Claves que usan los módulos hermanos para llamar a /integracion/* (formato MODULO:clave,MODULO:clave)
        self.api_keys = {}
        for par in filter(None, e("API_KEYS", "").split(",")):
            mod, _, clave = par.partition(":")
            self.api_keys[clave.strip()] = mod.strip().upper()
        self.sms_url = e("SMS_URL", "")
        self.sms_token = e("SMS_TOKEN", "")
        self.smtp_host = e("SMTP_HOST", "")
        self.smtp_puerto = int(e("SMTP_PUERTO", "587"))
        self.smtp_usuario = e("SMTP_USUARIO", "")
        self.smtp_contrasena = e("SMTP_CONTRASENA", "")
        self.cors_origen = e("CORS_ORIGEN", "http://localhost:4200")

    @staticmethod
    def _normalizar_url(url):
        """Acepta la cadena tal como la entrega Neon (postgresql:// o postgres://) y usa el driver psycopg 3."""
        for prefijo in ("postgresql://", "postgres://"):
            if url.startswith(prefijo):
                return "postgresql+psycopg://" + url[len(prefijo):]
        return url

    @classmethod
    def get_instancia(cls):
        if cls._instancia is None:
            cls._instancia = cls()
        return cls._instancia

    @classmethod
    def reiniciar(cls):
        """Solo para pruebas: vuelve a leer el entorno."""
        cls._instancia = None
        return cls.get_instancia()

    def get(self, clave, defecto=None):
        return getattr(self, clave, defecto)
