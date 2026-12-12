# -*- coding: utf-8 -*-
"""Crea el primer usuario Administrador y uno de Recepción.  Uso: python tools/crear_admin.py correo contraseña [recepcion_correo]"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app import create_app
from app.db import db
from app.security import hash_contrasena

app = create_app()
with app.app_context():
    from app.models.tablas import Usuario, Rol
    roles = {r.nombre: r.id_rol for r in Rol.query.all()}
    pares = [(sys.argv[1], "ADMINISTRADOR")] + ([(sys.argv[3], "RECEPCION")] if len(sys.argv) > 3 else [])
    for correo, rol in pares:
        if Usuario.query.filter_by(correo=correo.lower()).first():
            print("Ya existe:", correo)
            continue
        db.session.add(Usuario(correo=correo.lower(), hash_contrasena=hash_contrasena(sys.argv[2]), id_rol=roles[rol]))
        print("Creado:", correo, rol)
    db.session.commit()
