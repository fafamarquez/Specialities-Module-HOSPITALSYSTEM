# -*- coding: utf-8 -*-
"""Punto de entrada: python run.py (desarrollo) o gunicorn "run:app" (producción)."""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
