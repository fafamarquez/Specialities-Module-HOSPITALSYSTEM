# -*- coding: utf-8 -*-
"""Crea una base de prueba desde sql/especialidades_schema.sql y levanta la app.

Variable TEST_ADMIN_URL: conexión de administración a PostgreSQL (por defecto, servidor local).
Ejemplo: postgresql://postgres:clave@localhost:5432/postgres"""
import os
import pathlib
import psycopg
import pytest

RAIZ = pathlib.Path(__file__).resolve().parents[1]
ADMIN = os.environ.get("TEST_ADMIN_URL", "postgresql://postgres@localhost:5432/postgres")
BD = "especialidades_test"


def _url_bd(admin, nombre):
    from urllib.parse import urlsplit, urlunsplit
    p = urlsplit(admin)
    return urlunsplit((p.scheme, p.netloc, "/" + nombre, p.query, p.fragment))


@pytest.fixture(scope="session")
def app():
    with psycopg.connect(ADMIN, autocommit=True) as c:
        c.execute(f"DROP DATABASE IF EXISTS {BD} WITH (FORCE)")
        c.execute(f"CREATE DATABASE {BD}")
    url = _url_bd(ADMIN, BD)
    os.environ.update({
        "DATABASE_URL": url.replace("postgresql://", "postgresql+psycopg://", 1),
        "API_KEYS": "URGENCIAS:k-urg,HOSPITALIZACION:k-hos,FARMACIA:k-far,MEDICINA_GENERAL:k-mg",
        "DIAS_CONSULTA": "0,1,2,3,4,5,6",           # las pruebas no dependen del día de la semana
        "JWT_SECRET": "secreto-de-prueba",
        "URL_FARMACIA": "", "URL_HOSPITALIZACION": "", "URL_URGENCIAS": "",
    })
    from app.config import Configuracion
    Configuracion.reiniciar()
    from app.models.dominio import id_estado
    id_estado.cache_clear()
    from app import create_app
    a = create_app({"TESTING": True})
    with a.app_context():
        from flask_migrate import upgrade
        upgrade()                                   # RT-7: la base de prueba se construye con las migraciones
        from app.db import db
        from app.models import tablas as T
        from app.security import hash_contrasena
        roles = {r.nombre: r.id_rol for r in T.Rol.query.all()}
        for correo, rol in (("admin@complejo.mx", "ADMINISTRADOR"), ("recepcion@complejo.mx", "RECEPCION")):
            db.session.add(T.Usuario(correo=correo, hash_contrasena=hash_contrasena("Secreta123"), id_rol=roles[rol]))
        db.session.commit()
    yield a


@pytest.fixture(scope="session")
def client(app):
    return app.test_client()
