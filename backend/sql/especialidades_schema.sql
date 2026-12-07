-- Módulo de Medicina de Especialidad — esquema PostgreSQL (compatible con Neon)
-- Generado a partir del diccionario de datos del Capítulo 5. Forma normal: 5FN.
BEGIN;
CREATE EXTENSION IF NOT EXISTS btree_gist;  -- necesaria para la restricción EXCLUDE de quirófanos

-- Roles del control de acceso (RBAC).
CREATE TABLE rol (
  id_rol SMALLSERIAL PRIMARY KEY,
  nombre VARCHAR(40) NOT NULL UNIQUE
);

-- Cuentas de acceso al módulo.
CREATE TABLE usuario (
  id_usuario SERIAL PRIMARY KEY,
  correo VARCHAR(120) NOT NULL UNIQUE,
  hash_contrasena VARCHAR(255) NOT NULL,
  id_rol SMALLINT NOT NULL REFERENCES rol (id_rol),
  activo BOOLEAN NOT NULL DEFAULT TRUE,
  creado_en TIMESTAMP NOT NULL DEFAULT now()
);

-- Registro de accesos y operaciones sobre información clínica (RNF-4).
CREATE TABLE bitacora (
  id_bitacora BIGSERIAL PRIMARY KEY,
  id_usuario INTEGER REFERENCES usuario (id_usuario),
  accion VARCHAR(30) NOT NULL,
  entidad VARCHAR(40) NOT NULL,
  id_entidad VARCHAR(40) NOT NULL,
  ocurrido_en TIMESTAMP NOT NULL DEFAULT now(),
  ip VARCHAR(45)
);

-- Catálogo institucional de especialidades (mínimo 20).
CREATE TABLE especialidad (
  id_especialidad SERIAL PRIMARY KEY,
  nombre VARCHAR(80) NOT NULL UNIQUE,
  tipo VARCHAR(10) NOT NULL CHECK (tipo IN ('CLINICA','QUIRURGICA')),
  descripcion VARCHAR(255),
  activa BOOLEAN NOT NULL DEFAULT TRUE
);

-- Historial de tarifas de consulta por especialidad (RN-04).
CREATE TABLE tarifa_consulta (
  id_tarifa_consulta SERIAL PRIMARY KEY,
  id_especialidad INTEGER NOT NULL REFERENCES especialidad (id_especialidad),
  monto NUMERIC(10,2) NOT NULL CHECK (monto BETWEEN 1200 AND 2000),
  vigente_desde DATE NOT NULL,
  UNIQUE (id_especialidad, vigente_desde)
);

-- Catálogo de procedimientos quirúrgicos.
CREATE TABLE procedimiento (
  id_procedimiento SERIAL PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL UNIQUE,
  id_especialidad INTEGER NOT NULL REFERENCES especialidad (id_especialidad),
  duracion_estimada_min SMALLINT NOT NULL CHECK (duracion_estimada_min BETWEEN 15 AND 720)
);

-- Historial de tarifas quirúrgicas independientes (RN-13).
CREATE TABLE tarifa_procedimiento (
  id_tarifa_procedimiento SERIAL PRIMARY KEY,
  id_procedimiento INTEGER NOT NULL REFERENCES procedimiento (id_procedimiento),
  monto NUMERIC(10,2) NOT NULL CHECK (monto > 0),
  vigente_desde DATE NOT NULL,
  UNIQUE (id_procedimiento, vigente_desde)
);

-- Parámetros del ciclo de honorarios por hospitalización (RN-13).
CREATE TABLE tarifa_hospitalizacion (
  id_tarifa_hospitalizacion SERIAL PRIMARY KEY,
  id_especialidad INTEGER NOT NULL REFERENCES especialidad (id_especialidad),
  monto_ciclo NUMERIC(10,2) NOT NULL CHECK (monto_ciclo > 0),
  vigente_desde DATE NOT NULL,
  UNIQUE (id_especialidad, vigente_desde)
);

-- Historial del costo base de cama por día de hospitalización (RN-13).
CREATE TABLE tarifa_cama (
  id_tarifa_cama SMALLSERIAL PRIMARY KEY,
  monto_dia NUMERIC(10,2) NOT NULL CHECK (monto_dia > 0),
  vigente_desde DATE NOT NULL UNIQUE
);

-- Jornadas laborales permitidas (RN-15).
CREATE TABLE jornada (
  id_jornada SMALLSERIAL PRIMARY KEY,
  nombre VARCHAR(20) NOT NULL UNIQUE,
  hora_entrada TIME NOT NULL,
  hora_salida TIME NOT NULL,
  CHECK (hora_salida > hora_entrada)
);

-- Tipos de ausencia médica.
CREATE TABLE tipo_ausencia (
  id_tipo_ausencia SMALLSERIAL PRIMARY KEY,
  nombre VARCHAR(30) NOT NULL UNIQUE
);

-- Días inhábiles para el cálculo de horas hábiles (RN-07).
CREATE TABLE dia_festivo (
  fecha DATE PRIMARY KEY,
  descripcion VARCHAR(80) NOT NULL
);

-- Catálogo de diagnósticos CIE-10.
CREATE TABLE diagnostico_cie10 (
  codigo VARCHAR(7) PRIMARY KEY,
  descripcion VARCHAR(255) NOT NULL
);

-- Réplica local del catálogo de Farmacia para prescripción.
CREATE TABLE medicamento (
  id_medicamento SERIAL PRIMARY KEY,
  clave_farmacia VARCHAR(20) NOT NULL UNIQUE,
  nombre VARCHAR(120) NOT NULL,
  principio_activo VARCHAR(120) NOT NULL,
  forma_farmaceutica VARCHAR(40) NOT NULL,
  presentacion VARCHAR(80) NOT NULL,
  es_controlado BOOLEAN NOT NULL DEFAULT FALSE
);

-- Salas quirúrgicas institucionales (4).
CREATE TABLE quirofano (
  id_quirofano SMALLSERIAL PRIMARY KEY,
  nombre VARCHAR(20) NOT NULL UNIQUE,
  activo BOOLEAN NOT NULL DEFAULT TRUE
);

-- Estados de una cita.
CREATE TABLE estado_cita (
  id_estado_cita SMALLSERIAL PRIMARY KEY,
  nombre VARCHAR(20) NOT NULL UNIQUE
);

-- Estados de una interconsulta.
CREATE TABLE estado_interconsulta (
  id_estado_interconsulta SMALLSERIAL PRIMARY KEY,
  nombre VARCHAR(20) NOT NULL UNIQUE
);

-- Estados de una solicitud quirúrgica.
CREATE TABLE estado_cirugia (
  id_estado_cirugia SMALLSERIAL PRIMARY KEY,
  nombre VARCHAR(20) NOT NULL UNIQUE
);

-- Médicos especialistas; la condición docente es un atributo (Act #1 y Act #2).
CREATE TABLE medico (
  id_medico SERIAL PRIMARY KEY,
  id_usuario INTEGER NOT NULL UNIQUE REFERENCES usuario (id_usuario),
  cedula_profesional VARCHAR(12) NOT NULL UNIQUE,
  nombres VARCHAR(60) NOT NULL,
  primer_apellido VARCHAR(40) NOT NULL,
  segundo_apellido VARCHAR(40),
  id_especialidad INTEGER NOT NULL REFERENCES especialidad (id_especialidad),
  id_jornada SMALLINT NOT NULL REFERENCES jornada (id_jornada),
  institucion_egreso VARCHAR(120) NOT NULL,
  domicilio VARCHAR(200) NOT NULL,
  telefono VARCHAR(15) NOT NULL,
  es_docente BOOLEAN NOT NULL DEFAULT FALSE,
  fecha_contratacion DATE NOT NULL,
  fecha_baja DATE
);

-- Ausencias de médicos que alimentan la disponibilidad y la reasignación (RF-14, RN-03).
CREATE TABLE ausencia (
  id_ausencia SERIAL PRIMARY KEY,
  id_medico INTEGER NOT NULL REFERENCES medico (id_medico),
  id_tipo_ausencia SMALLINT NOT NULL REFERENCES tipo_ausencia (id_tipo_ausencia),
  inicio TIMESTAMP NOT NULL,
  fin TIMESTAMP NOT NULL,
  motivo VARCHAR(255),
  registrada_en TIMESTAMP NOT NULL DEFAULT now(),
  CHECK (fin > inicio)
);

-- Médicos residentes R1–R4 (Act #3).
CREATE TABLE residente (
  id_residente SERIAL PRIMARY KEY,
  id_usuario INTEGER NOT NULL UNIQUE REFERENCES usuario (id_usuario),
  matricula VARCHAR(12) NOT NULL UNIQUE,
  nombres VARCHAR(60) NOT NULL,
  primer_apellido VARCHAR(40) NOT NULL,
  segundo_apellido VARCHAR(40),
  grado CHAR(2) NOT NULL CHECK (grado IN ('R1','R2','R3','R4')),
  id_especialidad INTEGER NOT NULL REFERENCES especialidad (id_especialidad),
  fecha_ingreso DATE NOT NULL,
  fecha_baja DATE
);

-- Réplica mínima del paciente (el registro inicial pertenece a Admisión).
CREATE TABLE paciente (
  id_paciente SERIAL PRIMARY KEY,
  id_usuario INTEGER UNIQUE REFERENCES usuario (id_usuario),
  curp CHAR(18) NOT NULL UNIQUE,
  id_externo VARCHAR(40) UNIQUE,
  nombres VARCHAR(60) NOT NULL,
  primer_apellido VARCHAR(40) NOT NULL,
  segundo_apellido VARCHAR(40),
  fecha_nacimiento DATE NOT NULL,
  sexo CHAR(1) NOT NULL CHECK (sexo IN ('H','M')),
  telefono VARCHAR(15) NOT NULL,
  correo VARCHAR(120)
);

-- Pases de referencia de Medicina General (RN-01). La vigencia se calcula.
CREATE TABLE referencia (
  id_referencia SERIAL PRIMARY KEY,
  folio VARCHAR(20) NOT NULL UNIQUE,
  id_paciente INTEGER NOT NULL REFERENCES paciente (id_paciente),
  id_especialidad INTEGER NOT NULL REFERENCES especialidad (id_especialidad),
  medico_general VARCHAR(120) NOT NULL,
  motivo VARCHAR(500) NOT NULL,
  fecha_emision DATE NOT NULL
);

-- Citas de especialidad (primera vez y seguimiento).
CREATE TABLE cita (
  id_cita SERIAL PRIMARY KEY,
  id_paciente INTEGER NOT NULL REFERENCES paciente (id_paciente),
  id_medico INTEGER NOT NULL REFERENCES medico (id_medico),
  inicio TIMESTAMP NOT NULL,
  id_estado_cita SMALLINT NOT NULL REFERENCES estado_cita (id_estado_cita),
  registrada_por INTEGER NOT NULL REFERENCES usuario (id_usuario),
  registrada_en TIMESTAMP NOT NULL DEFAULT now(),
  CHECK (EXTRACT(MINUTE FROM inicio) IN (0,30))
);

-- Asociación 1:1 entre una cita de primera vez y su pase de referencia (RN-01).
CREATE TABLE cita_primera_vez (
  id_cita INTEGER PRIMARY KEY REFERENCES cita (id_cita),
  id_referencia INTEGER NOT NULL UNIQUE REFERENCES referencia (id_referencia)
);

-- Reasignaciones y reprogramaciones de una cita (RN-03, RN-16).
CREATE TABLE historial_cita (
  id_historial SERIAL PRIMARY KEY,
  id_cita INTEGER NOT NULL REFERENCES cita (id_cita),
  tipo VARCHAR(14) NOT NULL CHECK (tipo IN ('REASIGNACION','REPROGRAMACION')),
  id_medico_anterior INTEGER NOT NULL REFERENCES medico (id_medico),
  id_medico_nuevo INTEGER NOT NULL REFERENCES medico (id_medico),
  inicio_anterior TIMESTAMP NOT NULL,
  inicio_nuevo TIMESTAMP NOT NULL,
  id_ausencia INTEGER REFERENCES ausencia (id_ausencia),
  realizado_en TIMESTAMP NOT NULL DEFAULT now()
);

-- Notificaciones SMS o correo al paciente (RT-13).
CREATE TABLE notificacion (
  id_notificacion SERIAL PRIMARY KEY,
  id_cita INTEGER NOT NULL REFERENCES cita (id_cita),
  canal VARCHAR(6) NOT NULL CHECK (canal IN ('SMS','CORREO')),
  token_enlace CHAR(43) UNIQUE,
  token_usado BOOLEAN NOT NULL DEFAULT FALSE,
  estado_envio VARCHAR(10) NOT NULL CHECK (estado_envio IN ('PENDIENTE','ENVIADA','FALLIDA')),
  creada_en TIMESTAMP NOT NULL DEFAULT now()
);

-- Atención especializada derivada de una cita (RF-10).
CREATE TABLE consulta (
  id_consulta SERIAL PRIMARY KEY,
  id_cita INTEGER NOT NULL UNIQUE REFERENCES cita (id_cita),
  motivo VARCHAR(500) NOT NULL,
  nota_evolucion TEXT NOT NULL,
  plan_tratamiento TEXT,
  version INTEGER NOT NULL DEFAULT 1,
  firmada_en TIMESTAMP
);

-- Solicitudes de Urgencias a la especialidad (RF-4).
CREATE TABLE interconsulta (
  id_interconsulta SERIAL PRIMARY KEY,
  folio_urgencias VARCHAR(20) NOT NULL UNIQUE,
  id_paciente INTEGER NOT NULL REFERENCES paciente (id_paciente),
  id_especialidad INTEGER NOT NULL REFERENCES especialidad (id_especialidad),
  id_medico INTEGER REFERENCES medico (id_medico),
  medico_urgencias VARCHAR(120) NOT NULL,
  motivo VARCHAR(500) NOT NULL,
  solicitada_en TIMESTAMP NOT NULL,
  id_estado_interconsulta SMALLINT NOT NULL REFERENCES estado_interconsulta (id_estado_interconsulta)
);

-- Valoraciones del especialista en una interconsulta.
CREATE TABLE valoracion (
  id_valoracion SERIAL PRIMARY KEY,
  id_interconsulta INTEGER NOT NULL REFERENCES interconsulta (id_interconsulta),
  valoracion TEXT NOT NULL,
  plan TEXT,
  registrada_en TIMESTAMP NOT NULL DEFAULT now()
);

-- Firmas del alta médica conjunta (RN-11).
CREATE TABLE firma_alta (
  id_firma SERIAL PRIMARY KEY,
  id_interconsulta INTEGER NOT NULL REFERENCES interconsulta (id_interconsulta),
  rol_firmante VARCHAR(12) NOT NULL CHECK (rol_firmante IN ('ESPECIALISTA','URGENCIAS')),
  firmante VARCHAR(120) NOT NULL,
  indicaciones TEXT,
  firmado_en TIMESTAMP NOT NULL DEFAULT now(),
  UNIQUE (id_interconsulta, rol_firmante)
);

-- Signos vitales tomados en una consulta o valoración.
CREATE TABLE signos_vitales (
  id_signos SERIAL PRIMARY KEY,
  id_consulta INTEGER REFERENCES consulta (id_consulta),
  id_valoracion INTEGER REFERENCES valoracion (id_valoracion),
  peso_kg NUMERIC(5,2) NOT NULL CHECK (peso_kg BETWEEN 0.5 AND 400),
  talla_cm NUMERIC(5,1) NOT NULL CHECK (talla_cm BETWEEN 30 AND 250),
  presion_sistolica SMALLINT CHECK (presion_sistolica BETWEEN 50 AND 260),
  presion_diastolica SMALLINT CHECK (presion_diastolica BETWEEN 30 AND 160),
  frecuencia_cardiaca SMALLINT CHECK (frecuencia_cardiaca BETWEEN 20 AND 250),
  temperatura_c NUMERIC(4,1) CHECK (temperatura_c BETWEEN 30 AND 45),
  registrado_en TIMESTAMP NOT NULL DEFAULT now(),
  CHECK (num_nonnulls(id_consulta, id_valoracion) = 1)
);

-- Diagnósticos CIE-10 asentados en una consulta o valoración.
CREATE TABLE diagnostico_atencion (
  id_diagnostico_atencion SERIAL PRIMARY KEY,
  id_consulta INTEGER REFERENCES consulta (id_consulta),
  id_valoracion INTEGER REFERENCES valoracion (id_valoracion),
  codigo_cie10 VARCHAR(7) NOT NULL REFERENCES diagnostico_cie10 (codigo),
  es_principal BOOLEAN NOT NULL DEFAULT FALSE,
  observacion VARCHAR(255),
  CHECK (num_nonnulls(id_consulta, id_valoracion) = 1)
);

-- Recetas electrónicas (NOM-024-SSA3-2012). Médico, paciente y diagnóstico se obtienen de la atención de origen.
CREATE TABLE receta (
  id_receta SERIAL PRIMARY KEY,
  folio VARCHAR(20) NOT NULL UNIQUE,
  id_consulta INTEGER REFERENCES consulta (id_consulta),
  id_valoracion INTEGER REFERENCES valoracion (id_valoracion),
  emitida_en TIMESTAMP NOT NULL DEFAULT now(),
  vigencia_hasta TIMESTAMP,
  indicaciones TEXT,
  firma_digital VARCHAR(128) NOT NULL,
  CHECK (num_nonnulls(id_consulta, id_valoracion) = 1)
);

-- Medicamentos prescritos en una receta.
CREATE TABLE receta_detalle (
  id_receta_detalle SERIAL PRIMARY KEY,
  id_receta INTEGER NOT NULL REFERENCES receta (id_receta),
  id_medicamento INTEGER NOT NULL REFERENCES medicamento (id_medicamento),
  dosis VARCHAR(60) NOT NULL,
  via_administracion VARCHAR(30) NOT NULL,
  frecuencia VARCHAR(60) NOT NULL,
  duracion_dias SMALLINT NOT NULL CHECK (duracion_dias > 0),
  cantidad SMALLINT NOT NULL CHECK (cantidad > 0),
  UNIQUE (id_receta, id_medicamento)
);

-- Solicitudes de quirófano del especialista (RF-13).
CREATE TABLE solicitud_quirofano (
  id_solicitud SERIAL PRIMARY KEY,
  id_paciente INTEGER NOT NULL REFERENCES paciente (id_paciente),
  id_medico INTEGER NOT NULL REFERENCES medico (id_medico),
  id_procedimiento INTEGER NOT NULL REFERENCES procedimiento (id_procedimiento),
  id_interconsulta INTEGER REFERENCES interconsulta (id_interconsulta),
  es_emergencia BOOLEAN NOT NULL DEFAULT FALSE,
  requiere_sangre BOOLEAN NOT NULL,
  anestesiologo VARCHAR(120) NOT NULL,
  medico_asistente VARCHAR(120),
  num_enfermeros SMALLINT NOT NULL CHECK (num_enfermeros >= 1),
  permite_residentes BOOLEAN NOT NULL DEFAULT FALSE,
  fecha_preferida DATE NOT NULL,
  justificacion VARCHAR(500) NOT NULL,
  id_estado_cirugia SMALLINT NOT NULL REFERENCES estado_cirugia (id_estado_cirugia),
  solicitada_en TIMESTAMP NOT NULL DEFAULT now(),
  CHECK (NOT es_emergencia OR id_interconsulta IS NOT NULL)
);

-- Elementos requeridos por la cirugía.
CREATE TABLE insumo_solicitud (
  id_insumo_solicitud SERIAL PRIMARY KEY,
  id_solicitud INTEGER NOT NULL REFERENCES solicitud_quirofano (id_solicitud),
  descripcion VARCHAR(120) NOT NULL,
  cantidad SMALLINT NOT NULL CHECK (cantidad > 0),
  UNIQUE (id_solicitud, descripcion)
);

-- Asignaciones de sala y horario; las reprogramaciones conservan la anterior como no vigente (RN-08, RN-10).
CREATE TABLE programacion_quirofano (
  id_programacion SERIAL PRIMARY KEY,
  id_solicitud INTEGER NOT NULL REFERENCES solicitud_quirofano (id_solicitud),
  id_quirofano SMALLINT NOT NULL REFERENCES quirofano (id_quirofano),
  inicio TIMESTAMP NOT NULL,
  fin TIMESTAMP NOT NULL,
  vigente BOOLEAN NOT NULL DEFAULT TRUE,
  motivo_cambio VARCHAR(255),
  programada_en TIMESTAMP NOT NULL DEFAULT now(),
  CHECK (fin > inicio),
  EXCLUDE USING gist (id_quirofano WITH =, tsrange(inicio, fin) WITH &&) WHERE (vigente)
);

-- Solicitudes de residentes para participar en cirugías (RF-16, RF-17).
CREATE TABLE participacion_residente (
  id_participacion SERIAL PRIMARY KEY,
  id_solicitud INTEGER NOT NULL REFERENCES solicitud_quirofano (id_solicitud),
  id_residente INTEGER NOT NULL REFERENCES residente (id_residente),
  rol VARCHAR(10) NOT NULL CHECK (rol IN ('OBSERVADOR','AUXILIAR')),
  estado VARCHAR(10) NOT NULL CHECK (estado IN ('SOLICITADA','ACEPTADA','RECHAZADA')),
  comentario VARCHAR(255),
  solicitada_en TIMESTAMP NOT NULL DEFAULT now(),
  resuelta_en TIMESTAMP,
  UNIQUE (id_solicitud, id_residente)
);

-- Órdenes de internamiento (RF-20).
CREATE TABLE orden_hospitalizacion (
  id_orden SERIAL PRIMARY KEY,
  folio VARCHAR(20) NOT NULL UNIQUE,
  id_paciente INTEGER NOT NULL REFERENCES paciente (id_paciente),
  id_medico INTEGER NOT NULL REFERENCES medico (id_medico),
  codigo_cie10 VARCHAR(7) NOT NULL REFERENCES diagnostico_cie10 (codigo),
  motivo VARCHAR(500) NOT NULL,
  indicaciones TEXT NOT NULL,
  estado VARCHAR(10) NOT NULL CHECK (estado IN ('EMITIDA','ACEPTADA','RECHAZADA','CERRADA')),
  emitida_en TIMESTAMP NOT NULL DEFAULT now()
);

-- Estancia confirmada por el módulo de Hospitalización.
CREATE TABLE estancia (
  id_estancia SERIAL PRIMARY KEY,
  id_orden INTEGER NOT NULL UNIQUE REFERENCES orden_hospitalizacion (id_orden),
  ingreso TIMESTAMP NOT NULL,
  egreso TIMESTAMP,
  cama_externa VARCHAR(20),
  CHECK (egreso IS NULL OR egreso > ingreso)
);

-- Alta médica en piso autorizada por el especialista tratante (RN-11).
CREATE TABLE alta_hospitalizacion (
  id_estancia INTEGER PRIMARY KEY REFERENCES estancia (id_estancia),
  id_medico INTEGER NOT NULL REFERENCES medico (id_medico),
  indicaciones TEXT NOT NULL,
  firmada_en TIMESTAMP NOT NULL DEFAULT now()
);

-- Tutela de un residente por un médico docente en una actividad (RF-21).
CREATE TABLE vinculacion_academica (
  id_vinculacion SERIAL PRIMARY KEY,
  id_residente INTEGER NOT NULL REFERENCES residente (id_residente),
  id_docente INTEGER NOT NULL REFERENCES medico (id_medico),
  actividad VARCHAR(120) NOT NULL,
  inicio DATE NOT NULL,
  fin DATE,
  CHECK (fin IS NULL OR fin >= inicio)
);

-- Consultas a las que un residente fue vinculado (RF-5, RF-21).
CREATE TABLE residente_consulta (
  id_residente_consulta SERIAL PRIMARY KEY,
  id_vinculacion INTEGER NOT NULL REFERENCES vinculacion_academica (id_vinculacion),
  id_consulta INTEGER NOT NULL REFERENCES consulta (id_consulta),
  UNIQUE (id_vinculacion, id_consulta)
);

-- Evaluaciones del docente al residente (RF-22).
CREATE TABLE evaluacion (
  id_evaluacion SERIAL PRIMARY KEY,
  id_vinculacion INTEGER NOT NULL REFERENCES vinculacion_academica (id_vinculacion),
  calificacion NUMERIC(4,2) NOT NULL CHECK (calificacion BETWEEN 0 AND 10),
  comentarios VARCHAR(1000) NOT NULL,
  evaluada_en TIMESTAMP NOT NULL DEFAULT now()
);

-- ===================== ÍNDICES =====================
CREATE UNIQUE INDEX ux_cita_medico_bloque ON cita (id_medico, inicio) WHERE id_estado_cita IN (1, 2, 3);  -- RN-15: un médico, un bloque activo
CREATE UNIQUE INDEX ux_diagnostico_principal_consulta ON diagnostico_atencion (id_consulta) WHERE es_principal AND id_consulta IS NOT NULL;
CREATE UNIQUE INDEX ux_orden_activa ON orden_hospitalizacion (id_paciente) WHERE estado IN ('EMITIDA', 'ACEPTADA');  -- ERR-29: una orden activa por paciente; al egreso pasa a CERRADA
CREATE INDEX ix_cita_paciente ON cita (id_paciente);
CREATE INDEX ix_interconsulta_estado ON interconsulta (id_especialidad, id_estado_interconsulta);
CREATE INDEX ix_ausencia_medico ON ausencia (id_medico, inicio, fin);
CREATE INDEX ix_bitacora_entidad ON bitacora (entidad, id_entidad);

-- ===================== FUNCIONES Y DISPARADORES =====================
-- RN-07: suma horas hábiles excluyendo sábados, domingos y días festivos (cálculo exacto al minuto)
CREATE OR REPLACE FUNCTION sumar_horas_habiles(p_desde TIMESTAMP, p_horas INTEGER)
RETURNS TIMESTAMP LANGUAGE plpgsql STABLE AS $$
DECLARE
  t TIMESTAMP := p_desde;
  resto INTERVAL := make_interval(hours => p_horas);
  fin_dia TIMESTAMP;
BEGIN
  LOOP
    fin_dia := date_trunc('day', t) + INTERVAL '1 day';
    IF EXTRACT(ISODOW FROM t) < 6 AND NOT EXISTS (SELECT 1 FROM dia_festivo f WHERE f.fecha = t::date) THEN
      IF resto <= fin_dia - t THEN
        RETURN t + resto;
      END IF;
      resto := resto - (fin_dia - t);
    END IF;
    t := fin_dia;
  END LOOP;
END $$;
-- RN-01: la cita de primera vez debe usar un pase vigente, de la especialidad y del mismo paciente
CREATE OR REPLACE FUNCTION fn_valida_primera_vez() RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE r referencia%ROWTYPE; c cita%ROWTYPE; esp INTEGER;
BEGIN
  SELECT * INTO r FROM referencia WHERE id_referencia = NEW.id_referencia;
  SELECT * INTO c FROM cita WHERE id_cita = NEW.id_cita;
  SELECT id_especialidad INTO esp FROM medico WHERE id_medico = c.id_medico;
  IF r.id_paciente <> c.id_paciente THEN RAISE EXCEPTION 'ERR-07 La referencia pertenece a otro paciente'; END IF;
  IF r.id_especialidad <> esp THEN RAISE EXCEPTION 'ERR-07 La referencia es de otra especialidad'; END IF;
  IF c.registrada_en::date > r.fecha_emision + 15 THEN RAISE EXCEPTION 'ERR-06 Referencia vencida el %', r.fecha_emision + 15; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER tg_valida_primera_vez BEFORE INSERT ON cita_primera_vez
FOR EACH ROW EXECUTE FUNCTION fn_valida_primera_vez();
-- RNF-4: una consulta firmada no se modifica; control de versión optimista
CREATE OR REPLACE FUNCTION fn_consulta_inmutable() RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.firmada_en IS NOT NULL THEN RAISE EXCEPTION 'RNF-4 La consulta ya fue firmada'; END IF;
  IF NEW.version <> OLD.version + 1 THEN RAISE EXCEPTION 'ERR-26 Conflicto de versión'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER tg_consulta_inmutable BEFORE UPDATE ON consulta
FOR EACH ROW EXECUTE FUNCTION fn_consulta_inmutable();
-- RN-17: solo médicos con condición docente pueden tener vinculaciones
CREATE OR REPLACE FUNCTION fn_valida_docente() RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM medico WHERE id_medico = NEW.id_docente AND es_docente AND fecha_baja IS NULL) THEN
    RAISE EXCEPTION 'ERR-02 El médico no es docente activo';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER tg_valida_docente BEFORE INSERT OR UPDATE ON vinculacion_academica
FOR EACH ROW EXECUTE FUNCTION fn_valida_docente();

-- ===================== VISTAS =====================
CREATE VIEW v_referencia_vigente AS
SELECT r.*, r.fecha_emision + 15 AS vence_el,
       (CURRENT_DATE <= r.fecha_emision + 15) AS vigente,
       EXISTS (SELECT 1 FROM cita_primera_vez c WHERE c.id_referencia = r.id_referencia) AS utilizada
FROM referencia r;
CREATE VIEW v_alta_conjunta AS
SELECT i.id_interconsulta, i.folio_urgencias,
       COUNT(f.id_firma) AS firmas,
       (COUNT(f.id_firma) = 2) AS alta_autorizada
FROM interconsulta i LEFT JOIN firma_alta f ON f.id_interconsulta = i.id_interconsulta
GROUP BY i.id_interconsulta, i.folio_urgencias;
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
CREATE VIEW v_tarifa_consulta_vigente AS
SELECT DISTINCT ON (id_especialidad) id_especialidad, monto, vigente_desde
FROM tarifa_consulta WHERE vigente_desde <= CURRENT_DATE
ORDER BY id_especialidad, vigente_desde DESC;

-- ===================== DATOS SEMILLA =====================

INSERT INTO rol (nombre) VALUES ('ESPECIALISTA'), ('DOCENTE'), ('RESIDENTE'), ('PACIENTE'), ('RECEPCION'), ('ADMINISTRADOR');

INSERT INTO jornada (nombre, hora_entrada, hora_salida) VALUES ('MATUTINA', '06:00', '17:00'), ('VESPERTINA', '13:00', '22:00');

INSERT INTO tipo_ausencia (nombre) VALUES ('VACACIONES'), ('INCAPACIDAD'), ('DESCANSO'), ('AUSENCIA_IMPREVISTA');

INSERT INTO estado_cita (nombre) VALUES ('PROGRAMADA'), ('REASIGNADA'), ('REPROGRAMADA'), ('ATENDIDA'), ('CANCELADA'), ('NO_ASISTIO');

INSERT INTO estado_interconsulta (nombre) VALUES ('NUEVA'), ('EN_ATENCION'), ('VALORADA'), ('ALTA_PENDIENTE'), ('CERRADA');

INSERT INTO estado_cirugia (nombre) VALUES ('SOLICITADA'), ('PROGRAMADA'), ('REPROGRAMADA'), ('EN_CURSO'), ('REALIZADA'), ('CANCELADA');

INSERT INTO quirofano (nombre) VALUES ('Quirófano 1'), ('Quirófano 2'), ('Quirófano 3'), ('Quirófano 4');

INSERT INTO especialidad (nombre, tipo) VALUES
  ('Cardiología', 'CLINICA'),
  ('Neurología', 'CLINICA'),
  ('Neurocirugía', 'QUIRURGICA'),
  ('Pediatría', 'CLINICA'),
  ('Ginecología y Obstetricia', 'QUIRURGICA'),
  ('Traumatología y Ortopedia', 'QUIRURGICA'),
  ('Oftalmología', 'QUIRURGICA'),
  ('Otorrinolaringología', 'QUIRURGICA'),
  ('Dermatología', 'CLINICA'),
  ('Endocrinología', 'CLINICA'),
  ('Gastroenterología', 'CLINICA'),
  ('Neumología', 'CLINICA'),
  ('Nefrología', 'CLINICA'),
  ('Urología', 'QUIRURGICA'),
  ('Oncología Médica', 'CLINICA'),
  ('Psiquiatría', 'CLINICA'),
  ('Reumatología', 'CLINICA'),
  ('Cirugía General', 'QUIRURGICA'),
  ('Cirugía Cardiotorácica', 'QUIRURGICA'),
  ('Hematología', 'CLINICA');

INSERT INTO tarifa_consulta (id_especialidad, monto, vigente_desde)
SELECT e.id_especialidad, v.monto, DATE '2026-01-01' FROM especialidad e JOIN (VALUES
  ('Cardiología', 1800),
  ('Neurología', 1700),
  ('Neurocirugía', 2000),
  ('Pediatría', 1200),
  ('Ginecología y Obstetricia', 1500),
  ('Traumatología y Ortopedia', 1600),
  ('Oftalmología', 1400),
  ('Otorrinolaringología', 1400),
  ('Dermatología', 1300),
  ('Endocrinología', 1500),
  ('Gastroenterología', 1600),
  ('Neumología', 1500),
  ('Nefrología', 1600),
  ('Urología', 1500),
  ('Oncología Médica', 2000),
  ('Psiquiatría', 1500),
  ('Reumatología', 1500),
  ('Cirugía General', 1400),
  ('Cirugía Cardiotorácica', 2000),
  ('Hematología', 1700)
) AS v(nombre, monto) ON v.nombre = e.nombre;

INSERT INTO tarifa_hospitalizacion (id_especialidad, monto_ciclo, vigente_desde)
SELECT id_especialidad, 1000.00, DATE '2026-01-01' FROM especialidad;

INSERT INTO tarifa_cama (monto_dia, vigente_desde) VALUES (200.00, DATE '2026-01-01');

INSERT INTO procedimiento (nombre, id_especialidad, duracion_estimada_min)
SELECT v.nombre, e.id_especialidad, v.dur FROM (VALUES
  ('Apendicectomía laparoscópica', 'Cirugía General', 90),
  ('Colecistectomía laparoscópica', 'Cirugía General', 120),
  ('Hernioplastia inguinal', 'Cirugía General', 90),
  ('Artroplastia total de rodilla', 'Traumatología y Ortopedia', 150),
  ('Facoemulsificación de catarata', 'Oftalmología', 45),
  ('Cesárea', 'Ginecología y Obstetricia', 60),
  ('Amigdalectomía', 'Otorrinolaringología', 60),
  ('Resección transuretral de próstata', 'Urología', 90),
  ('Craneotomía para resección tumoral', 'Neurocirugía', 300),
  ('Revascularización coronaria', 'Cirugía Cardiotorácica', 300)
) AS v(nombre, esp, dur) JOIN especialidad e ON e.nombre = v.esp;

INSERT INTO tarifa_procedimiento (id_procedimiento, monto, vigente_desde)
SELECT p.id_procedimiento, v.monto, DATE '2026-01-01' FROM (VALUES
  ('Apendicectomía laparoscópica', 18000),
  ('Colecistectomía laparoscópica', 22000),
  ('Hernioplastia inguinal', 15000),
  ('Artroplastia total de rodilla', 65000),
  ('Facoemulsificación de catarata', 20000),
  ('Cesárea', 25000),
  ('Amigdalectomía', 14000),
  ('Resección transuretral de próstata', 30000),
  ('Craneotomía para resección tumoral', 120000),
  ('Revascularización coronaria', 150000)
) AS v(nombre, monto) JOIN procedimiento p ON p.nombre = v.nombre;

INSERT INTO diagnostico_cie10 (codigo, descripcion) VALUES
  ('I10', 'Hipertensión esencial (primaria)'),
  ('E11.9', 'Diabetes mellitus tipo 2 sin complicaciones'),
  ('J45.9', 'Asma, no especificada'),
  ('K35.8', 'Apendicitis aguda, otra y la no especificada'),
  ('K80.2', 'Cálculo de la vesícula biliar sin colecistitis'),
  ('M17.1', 'Otras gonartrosis primarias'),
  ('G40.9', 'Epilepsia, tipo no especificado'),
  ('N40', 'Hiperplasia de la próstata'),
  ('C50.9', 'Tumor maligno de la mama, parte no especificada'),
  ('F32.9', 'Episodio depresivo, no especificado'),
  ('H25.9', 'Catarata senil, no especificada'),
  ('I25.1', 'Enfermedad aterosclerótica del corazón');

INSERT INTO medicamento (clave_farmacia, nombre, principio_activo, forma_farmaceutica, presentacion, es_controlado) VALUES
  ('PAR-500', 'Paracetamol', 'Paracetamol', 'Tableta', 'Caja con 10 tabletas de 500 mg', FALSE),
  ('LOS-50', 'Losartán', 'Losartán potásico', 'Tableta', 'Caja con 30 tabletas de 50 mg', FALSE),
  ('MET-850', 'Metformina', 'Metformina clorhidrato', 'Tableta', 'Caja con 30 tabletas de 850 mg', FALSE),
  ('OME-20', 'Omeprazol', 'Omeprazol', 'Cápsula', 'Caja con 14 cápsulas de 20 mg', FALSE),
  ('AMX-500', 'Amoxicilina', 'Amoxicilina', 'Cápsula', 'Caja con 12 cápsulas de 500 mg', FALSE),
  ('CLZ-2', 'Clonazepam', 'Clonazepam', 'Tableta', 'Caja con 30 tabletas de 2 mg', TRUE),
  ('MOR-10', 'Morfina', 'Sulfato de morfina', 'Solución inyectable', 'Caja con 5 ampolletas de 10 mg/mL', TRUE),
  ('MDZ-15', 'Midazolam', 'Midazolam', 'Solución inyectable', 'Caja con 5 ampolletas de 15 mg/3 mL', TRUE),
  ('TAC-1', 'Tacrolimus', 'Tacrolimus', 'Cápsula', 'Caja con 50 cápsulas de 1 mg', TRUE),
  ('MTX-25', 'Metotrexato', 'Metotrexato sódico', 'Solución inyectable', 'Frasco ámpula de 50 mg/2 mL', TRUE);

INSERT INTO dia_festivo (fecha, descripcion) VALUES
  (DATE '2026-01-01', 'Año Nuevo'),
  (DATE '2026-02-02', 'Día de la Constitución'),
  (DATE '2026-03-16', 'Natalicio de Benito Juárez'),
  (DATE '2026-05-01', 'Día del Trabajo'),
  (DATE '2026-09-16', 'Día de la Independencia'),
  (DATE '2026-11-16', 'Día de la Revolución'),
  (DATE '2026-12-25', 'Navidad'),
  (DATE '2027-01-01', 'Año Nuevo'),
  (DATE '2027-02-01', 'Día de la Constitución'),
  (DATE '2027-03-15', 'Natalicio de Benito Juárez'),
  (DATE '2027-05-01', 'Día del Trabajo'),
  (DATE '2027-09-16', 'Día de la Independencia'),
  (DATE '2027-11-15', 'Día de la Revolución'),
  (DATE '2027-12-25', 'Navidad');

COMMIT;
