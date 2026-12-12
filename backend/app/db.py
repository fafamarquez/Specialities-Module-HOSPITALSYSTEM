# -*- coding: utf-8 -*-
"""Conexión a PostgreSQL / Neon (patrón Singleton): una sola instancia de SQLAlchemy por proceso."""
from flask_sqlalchemy import SQLAlchemy


class ConexionBD:
    _instancia = None

    def __init__(self):
        if ConexionBD._instancia is not None:
            raise RuntimeError("Use ConexionBD.get_instancia()")
        # pool_pre_ping evita errores cuando Neon suspende la base por inactividad
        self.db = SQLAlchemy(engine_options={"pool_pre_ping": True, "pool_recycle": 300})

    @classmethod
    def get_instancia(cls):
        if cls._instancia is None:
            cls._instancia = cls()
        return cls._instancia

    def sesion(self):
        return self.db.session

    def init_app(self, app):
        self.db.init_app(app)


db = ConexionBD.get_instancia().db
