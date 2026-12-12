# -*- coding: utf-8 -*-
"""Bitácora de accesos y operaciones (RNF-4)."""
from flask import g, request, has_request_context
from app.db import db


def registrar(accion, entidad, id_entidad, commit=False):
    from app.models.tablas import Bitacora
    usuario = getattr(g, "usuario", None) if has_request_context() else None
    ip = request.headers.get("X-Forwarded-For", request.remote_addr) if has_request_context() else None
    db.session.add(Bitacora(id_usuario=usuario.id_usuario if usuario else None, accion=accion, entidad=entidad,
                            id_entidad=str(id_entidad), ip=(ip or "")[:45]))
    if commit:
        db.session.commit()
