"""Esquema inicial del Módulo de Medicina de Especialidad (43 tablas, 5FN).

Incluye tablas, restricciones (CHECK, UNIQUE, EXCLUDE), índices parciales, funciones, disparadores,
vistas y datos semilla. El SQL queda congelado en sql/0001_esquema_inicial.sql: los cambios posteriores
se agregan como nuevas revisiones (flask db revision -m "..."), nunca editando esta.

Revision ID: 0001
Revises:
Create Date: 2026-12-06
"""
from pathlib import Path
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SQL = Path(__file__).with_name("sql") / "0001_esquema_inicial.sql"

TABLAS = """evaluacion residente_consulta vinculacion_academica estancia orden_hospitalizacion participacion_residente
programacion_quirofano insumo_solicitud solicitud_quirofano receta_detalle receta diagnostico_atencion signos_vitales
firma_alta valoracion interconsulta consulta notificacion historial_cita cita_primera_vez cita referencia paciente
residente ausencia medico estado_cirugia estado_interconsulta estado_cita quirofano medicamento diagnostico_cie10
dia_festivo tipo_ausencia jornada tarifa_hospitalizacion tarifa_procedimiento procedimiento tarifa_consulta especialidad
bitacora usuario rol""".split()


def upgrade():
    op.execute(SQL.read_text(encoding="utf-8"))


def downgrade():
    for v in ("v_tarifa_consulta_vigente", "v_honorarios_hospitalizacion", "v_alta_conjunta", "v_referencia_vigente"):
        op.execute(f"DROP VIEW IF EXISTS {v}")
    for t in TABLAS:
        op.execute(f"DROP TABLE IF EXISTS {t} CASCADE")
    for f in ("sumar_horas_habiles(timestamp, integer)", "fn_valida_primera_vez()", "fn_consulta_inmutable()", "fn_valida_docente()"):
        op.execute(f"DROP FUNCTION IF EXISTS {f}")
