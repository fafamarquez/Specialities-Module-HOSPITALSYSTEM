# -*- coding: utf-8 -*-
"""HonorarioController: honorarios del especialista por pacientes hospitalizados (CU-10, RN-13).

Cada estancia se cobra en ciclos de 2 a 3 días (ceil(días/3), mínimo 1); la cama ($200/día) se desglosa aparte."""
import datetime as dt
from flask_smorest import Blueprint
from sqlalchemy import text
from app.db import db
from app.schemas import RangoFechas
from app.security import requiere, medico_actual, ESPECIALISTA
from app.util import hoy, nombre_completo

blp = Blueprint("honorarios", __name__, url_prefix="/api", description="HonorarioController — honorarios por hospitalización")


@blp.route("/especialistas/me/honorarios-hospitalizacion", methods=["GET"])
@requiere(ESPECIALISTA)
@blp.arguments(RangoFechas, location="query")
def honorarios(q):
    from app.models.tablas import Paciente
    m = medico_actual()
    desde = q["desde"] or hoy().replace(day=1)
    hasta = q["hasta"] or hoy()
    filas = db.session.execute(text(
        "SELECT * FROM v_honorarios_hospitalizacion WHERE id_medico = :m AND ingreso::date <= :hasta "
        "AND COALESCE(egreso::date, CURRENT_DATE) >= :desde ORDER BY ingreso"), {"m": m.id_medico, "desde": desde, "hasta": hasta}).mappings().all()
    out = [{**dict(r), "paciente": nombre_completo(db.session.get(Paciente, r["id_paciente"])), "en_curso": r["egreso"] is None} for r in filas]
    return {"desde": desde, "hasta": hasta, "estancias": out,
            "total": sum(float(r["importe"]) for r in out),               # honorarios del especialista (ciclos)
            "total_cama": sum(float(r["cargo_cama"]) for r in out)}       # informativo: cama a $/día (RN-13)
