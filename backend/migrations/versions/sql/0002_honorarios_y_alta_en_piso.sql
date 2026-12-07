-- 0002: RN-13 (ciclos de 2 a 3 días y cama por día) y RN-11 (alta en piso por el especialista)
DROP VIEW v_honorarios_hospitalizacion;
ALTER TABLE tarifa_hospitalizacion DROP COLUMN dias_ciclo;

-- Historial del costo base de cama por día de hospitalización (RN-13).
CREATE TABLE tarifa_cama (
  id_tarifa_cama SMALLSERIAL PRIMARY KEY,
  monto_dia NUMERIC(10,2) NOT NULL CHECK (monto_dia > 0),
  vigente_desde DATE NOT NULL UNIQUE
);

INSERT INTO tarifa_cama (monto_dia, vigente_desde) VALUES (200.00, DATE '2026-01-01');

-- Alta médica en piso autorizada por el especialista tratante (RN-11).
CREATE TABLE alta_hospitalizacion (
  id_estancia INTEGER PRIMARY KEY REFERENCES estancia (id_estancia),
  id_medico INTEGER NOT NULL REFERENCES medico (id_medico),
  indicaciones TEXT NOT NULL,
  firmada_en TIMESTAMP NOT NULL DEFAULT now()
);

-- RN-13: ciclos de 2 a 3 días = ceil(días / 3), mínimo 1; cama por día aparte
CREATE VIEW v_honorarios_hospitalizacion AS
SELECT e.id_estancia, o.id_medico, o.id_paciente, e.ingreso, e.egreso, d.dias,
       t.monto_ciclo, CEIL(d.dias / 3.0)::INTEGER AS ciclos, CEIL(d.dias / 3.0) * t.monto_ciclo AS importe,
       c.monto_dia, d.dias * c.monto_dia AS cargo_cama
FROM estancia e
JOIN orden_hospitalizacion o ON o.id_orden = e.id_orden
JOIN medico m ON m.id_medico = o.id_medico
CROSS JOIN LATERAL (SELECT GREATEST(COALESCE(e.egreso, now())::date - e.ingreso::date, 1) AS dias) d
JOIN LATERAL (SELECT th.monto_ciclo FROM tarifa_hospitalizacion th
              WHERE th.id_especialidad = m.id_especialidad AND th.vigente_desde <= e.ingreso::date
              ORDER BY th.vigente_desde DESC LIMIT 1) t ON TRUE
JOIN LATERAL (SELECT tc.monto_dia FROM tarifa_cama tc WHERE tc.vigente_desde <= e.ingreso::date
              ORDER BY tc.vigente_desde DESC LIMIT 1) c ON TRUE;
