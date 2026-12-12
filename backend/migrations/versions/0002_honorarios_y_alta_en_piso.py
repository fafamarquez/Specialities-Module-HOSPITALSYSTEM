"""RN-13: ciclos de honorarios de 2 a 3 días (ceil(días/3), mínimo 1) y costo de cama por día;
RN-11: alta en piso firmada por el especialista tratante.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-06
"""
from pathlib import Path
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SQL = Path(__file__).with_name("sql") / "0002_honorarios_y_alta_en_piso.sql"

VISTA_ANTERIOR = """CREATE VIEW v_honorarios_hospitalizacion AS
SELECT e.id_estancia, o.id_medico, o.id_paciente, e.ingreso, e.egreso,
       (COALESCE(e.egreso, now())::date - e.ingreso::date) AS dias,
       t.dias_ciclo, t.monto_ciclo,
       (COALESCE(e.egreso, now())::date - e.ingreso::date) / t.dias_ciclo AS ciclos,
       ((COALESCE(e.egreso, now())::date - e.ingreso::date) / t.dias_ciclo) * t.monto_ciclo AS importe
FROM estancia e
JOIN orden_hospitalizacion o ON o.id_orden = e.id_orden
JOIN medico m ON m.id_medico = o.id_medico
JOIN LATERAL (SELECT th.dias_ciclo, th.monto_ciclo FROM tarifa_hospitalizacion th
              WHERE th.id_especialidad = m.id_especialidad AND th.vigente_desde <= e.ingreso::date
              ORDER BY th.vigente_desde DESC LIMIT 1) t ON TRUE"""


def upgrade():
    op.execute(SQL.read_text(encoding="utf-8"))


def downgrade():
    op.execute("DROP VIEW v_honorarios_hospitalizacion")
    op.execute("DROP TABLE alta_hospitalizacion")
    op.execute("DROP TABLE tarifa_cama")
    op.execute("ALTER TABLE tarifa_hospitalizacion ADD COLUMN dias_ciclo SMALLINT NOT NULL DEFAULT 3 CHECK (dias_ciclo IN (2,3))")
    op.execute("ALTER TABLE tarifa_hospitalizacion ALTER COLUMN dias_ciclo DROP DEFAULT")
    op.execute(VISTA_ANTERIOR)
