# -*- coding: utf-8 -*-
"""Módulo de Medicina de Especialidad — API REST en Flask (arquitectura MVC)."""
from pathlib import Path
from flask import Flask, request
from flask_smorest import Api
from app.config import Configuracion
from app.db import ConexionBD
from app.util import JSONProvider


def create_app(config_extra=None):
    cfg = Configuracion.get_instancia()
    app = Flask(__name__)
    app.json = JSONProvider(app)
    app.config.update(
        SQLALCHEMY_DATABASE_URI=cfg.url_bd,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        API_TITLE="Módulo de Medicina de Especialidad",
        API_VERSION="1.0.0",
        OPENAPI_VERSION="3.0.3",
        OPENAPI_URL_PREFIX="/docs",
        OPENAPI_JSON_PATH="openapi.json",
        OPENAPI_SWAGGER_UI_PATH="/swagger",
        OPENAPI_SWAGGER_UI_URL="https://cdn.jsdelivr.net/npm/swagger-ui-dist/",
        API_SPEC_OPTIONS={"components": {"securitySchemes": {
            "bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
            "apiKey": {"type": "apiKey", "in": "header", "name": "X-API-Key"}}},
            "security": [{"bearerAuth": []}]},
    )
    if config_extra:
        app.config.update(config_extra)

    ConexionBD.get_instancia().init_app(app)
    with app.app_context():
        from app.models import tablas  # noqa: F401  registra los modelos
    from flask_migrate import Migrate
    Migrate(app, ConexionBD.get_instancia().db, directory=str(Path(__file__).resolve().parents[1] / "migrations"))

    api = Api(app)
    from app.controllers import blueprints
    for b in blueprints():
        api.register_blueprint(b)

    from app import errores
    errores.registrar(app)

    @app.after_request
    def _cors(resp):
        origen = request.headers.get("Origin")
        if origen and origen == cfg.cors_origen:
            resp.headers["Access-Control-Allow-Origin"] = origen
            resp.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type, X-API-Key"
            resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        return resp

    @app.get("/")
    def raiz():
        from flask import redirect
        return redirect("/docs/swagger")

    @app.get("/api/salud")
    def salud():
        from sqlalchemy import text
        from app.db import db
        db.session.execute(text("SELECT 1"))
        return {"estado": "ok"}

    return app
