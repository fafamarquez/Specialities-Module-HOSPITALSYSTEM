# -*- coding: utf-8 -*-
"""Modelo relacional del Módulo de Medicina de Especialidad (PostgreSQL / Neon).
Una sola fuente para el DDL, el diccionario de datos y el diagrama ER."""
import datetime as dt

# Columna: (nombre, tipo, restricciones, descripción)  restricciones: PK, NN, UQ, FK:tabla, DEF:valor, CHK:expr
T = {}   # nombre -> dict(area, desc, cols, extra, fn)
ORDER = []

def table(name, area, desc, cols, extra=None, fn=None):
    T[name] = dict(area=area, desc=desc, cols=cols, extra=extra or [], fn=fn)
    ORDER.append(name)

SIMPLE = "3FN y todas sus claves candidatas son simples → 5FN (Date y Fagin)."
def composite(k, why):
    return f"BCNF; clave candidata compuesta ({k}). {why} No hay dependencias multivaluadas independientes ni de reunión no implicadas por la clave → 4FN y 5FN."

# ------------------------------------------------------------------ Seguridad
table("rol", "Seguridad", "Roles del control de acceso (RBAC).", [
    ("id_rol", "SMALLSERIAL", "PK", "Identificador del rol."),
    ("nombre", "VARCHAR(40)", "NN UQ", "ESPECIALISTA, DOCENTE, RESIDENTE, PACIENTE, RECEPCION, ADMINISTRADOR."),
], fn=SIMPLE)
table("usuario", "Seguridad", "Cuentas de acceso al módulo.", [
    ("id_usuario", "SERIAL", "PK", "Identificador del usuario."),
    ("correo", "VARCHAR(120)", "NN UQ", "Correo de inicio de sesión."),
    ("hash_contrasena", "VARCHAR(255)", "NN", "Hash Argon2id con sal individual (RT-9)."),
    ("id_rol", "SMALLINT", "NN FK:rol", "Rol asignado."),
    ("activo", "BOOLEAN", "NN DEF:TRUE", "Cuenta habilitada."),
    ("creado_en", "TIMESTAMP", "NN DEF:now()", "Fecha de alta."),
], fn=SIMPLE)
table("bitacora", "Seguridad", "Registro de accesos y operaciones sobre información clínica (RNF-4).", [
    ("id_bitacora", "BIGSERIAL", "PK", "Identificador del evento."),
    ("id_usuario", "INTEGER", "FK:usuario", "Usuario que realizó la acción (nulo para procesos automáticos)."),
    ("accion", "VARCHAR(30)", "NN", "LECTURA, ALTA, CAMBIO, BAJA, INTENTO_DENEGADO."),
    ("entidad", "VARCHAR(40)", "NN", "Tabla afectada."),
    ("id_entidad", "VARCHAR(40)", "NN", "Identificador del registro afectado."),
    ("ocurrido_en", "TIMESTAMP", "NN DEF:now()", "Fecha y hora del evento."),
    ("ip", "VARCHAR(45)", "", "Dirección IP de origen."),
], fn=SIMPLE)

# ------------------------------------------------------------------ Catálogos
table("especialidad", "Catálogos y tarifas", "Catálogo institucional de especialidades (mínimo 20).", [
    ("id_especialidad", "SERIAL", "PK", "Identificador de la especialidad."),
    ("nombre", "VARCHAR(80)", "NN UQ", "Nombre de la especialidad."),
    ("tipo", "VARCHAR(10)", "NN CHK:tipo IN ('CLINICA','QUIRURGICA')", "Clínica o quirúrgica."),
    ("descripcion", "VARCHAR(255)", "", "Descripción breve."),
    ("activa", "BOOLEAN", "NN DEF:TRUE", "Baja lógica (RN-18)."),
], fn=SIMPLE)
table("tarifa_consulta", "Catálogos y tarifas", "Historial de tarifas de consulta por especialidad (RN-04).", [
    ("id_tarifa_consulta", "SERIAL", "PK", "Identificador de la tarifa."),
    ("id_especialidad", "INTEGER", "NN FK:especialidad", "Especialidad tarifada."),
    ("monto", "NUMERIC(10,2)", "NN CHK:monto BETWEEN 1200 AND 2000", "Honorario de consulta en MXN."),
    ("vigente_desde", "DATE", "NN", "Inicio de vigencia."),
], extra=["UNIQUE (id_especialidad, vigente_desde)"],
   fn=composite("id_especialidad, vigente_desde", "El monto depende de la especialidad y de la fecha juntas, no de una sola de ellas."))
table("procedimiento", "Catálogos y tarifas", "Catálogo de procedimientos quirúrgicos.", [
    ("id_procedimiento", "SERIAL", "PK", "Identificador del procedimiento."),
    ("nombre", "VARCHAR(120)", "NN UQ", "Nombre del procedimiento."),
    ("id_especialidad", "INTEGER", "NN FK:especialidad", "Especialidad que lo realiza."),
    ("duracion_estimada_min", "SMALLINT", "NN CHK:duracion_estimada_min BETWEEN 15 AND 720", "Duración estimada en minutos."),
], fn=SIMPLE)
table("tarifa_procedimiento", "Catálogos y tarifas", "Historial de tarifas quirúrgicas independientes (RN-13).", [
    ("id_tarifa_procedimiento", "SERIAL", "PK", "Identificador de la tarifa."),
    ("id_procedimiento", "INTEGER", "NN FK:procedimiento", "Procedimiento tarifado."),
    ("monto", "NUMERIC(10,2)", "NN CHK:monto > 0", "Tarifa en MXN."),
    ("vigente_desde", "DATE", "NN", "Inicio de vigencia."),
], extra=["UNIQUE (id_procedimiento, vigente_desde)"],
   fn=composite("id_procedimiento, vigente_desde", "El monto depende del procedimiento y la fecha juntos."))
table("tarifa_hospitalizacion", "Catálogos y tarifas", "Parámetros del ciclo de honorarios por hospitalización (RN-13).", [
    ("id_tarifa_hospitalizacion", "SERIAL", "PK", "Identificador del parámetro."),
    ("id_especialidad", "INTEGER", "NN FK:especialidad", "Especialidad."),
    ("monto_ciclo", "NUMERIC(10,2)", "NN CHK:monto_ciclo > 0", "Honorario por ciclo de estancia (de 2 a 3 días)."),
    ("vigente_desde", "DATE", "NN", "Inicio de vigencia."),
], extra=["UNIQUE (id_especialidad, vigente_desde)"],
   fn=composite("id_especialidad, vigente_desde", "El monto depende de la especialidad y la fecha juntas."))
table("tarifa_cama", "Catálogos y tarifas", "Historial del costo base de cama por día de hospitalización (RN-13).", [
    ("id_tarifa_cama", "SMALLSERIAL", "PK", "Identificador de la tarifa."),
    ("monto_dia", "NUMERIC(10,2)", "NN CHK:monto_dia > 0", "Costo de cama por día en MXN."),
    ("vigente_desde", "DATE", "NN UQ", "Inicio de vigencia."),
], fn=SIMPLE)
table("jornada", "Catálogos y tarifas", "Jornadas laborales permitidas (RN-15).", [
    ("id_jornada", "SMALLSERIAL", "PK", "Identificador de la jornada."),
    ("nombre", "VARCHAR(20)", "NN UQ", "MATUTINA o VESPERTINA."),
    ("hora_entrada", "TIME", "NN", "Hora de entrada."),
    ("hora_salida", "TIME", "NN", "Hora de salida."),
], extra=["CHECK (hora_salida > hora_entrada)"], fn=SIMPLE)
table("tipo_ausencia", "Catálogos y tarifas", "Tipos de ausencia médica.", [
    ("id_tipo_ausencia", "SMALLSERIAL", "PK", "Identificador."),
    ("nombre", "VARCHAR(30)", "NN UQ", "VACACIONES, INCAPACIDAD, DESCANSO, AUSENCIA_IMPREVISTA."),
], fn=SIMPLE)
table("dia_festivo", "Catálogos y tarifas", "Días inhábiles para el cálculo de horas hábiles (RN-07).", [
    ("fecha", "DATE", "PK", "Fecha inhábil."),
    ("descripcion", "VARCHAR(80)", "NN", "Motivo."),
], fn=SIMPLE)
table("diagnostico_cie10", "Catálogos y tarifas", "Catálogo de diagnósticos CIE-10.", [
    ("codigo", "VARCHAR(7)", "PK", "Código CIE-10."),
    ("descripcion", "VARCHAR(255)", "NN", "Descripción del diagnóstico."),
], fn=SIMPLE)
table("medicamento", "Catálogos y tarifas", "Réplica local del catálogo de Farmacia para prescripción.", [
    ("id_medicamento", "SERIAL", "PK", "Identificador local."),
    ("clave_farmacia", "VARCHAR(20)", "NN UQ", "Clave en el módulo de Farmacia."),
    ("nombre", "VARCHAR(120)", "NN", "Nombre genérico."),
    ("principio_activo", "VARCHAR(120)", "NN", "Principio activo."),
    ("forma_farmaceutica", "VARCHAR(40)", "NN", "Tableta, jarabe, solución inyectable, etc."),
    ("presentacion", "VARCHAR(80)", "NN", "Presentación comercial."),
    ("es_controlado", "BOOLEAN", "NN DEF:FALSE", "Medicamento controlado (RN-06, RN-07)."),
], fn=SIMPLE)
table("quirofano", "Catálogos y tarifas", "Salas quirúrgicas institucionales (4).", [
    ("id_quirofano", "SMALLSERIAL", "PK", "Identificador."),
    ("nombre", "VARCHAR(20)", "NN UQ", "Quirófano 1 a 4."),
    ("activo", "BOOLEAN", "NN DEF:TRUE", "Disponible para programación."),
], fn=SIMPLE)
table("estado_cita", "Catálogos y tarifas", "Estados de una cita.", [
    ("id_estado_cita", "SMALLSERIAL", "PK", "Identificador."),
    ("nombre", "VARCHAR(20)", "NN UQ", "PROGRAMADA, REASIGNADA, REPROGRAMADA, ATENDIDA, CANCELADA, NO_ASISTIO."),
], fn=SIMPLE)
table("estado_interconsulta", "Catálogos y tarifas", "Estados de una interconsulta.", [
    ("id_estado_interconsulta", "SMALLSERIAL", "PK", "Identificador."),
    ("nombre", "VARCHAR(20)", "NN UQ", "NUEVA, EN_ATENCION, VALORADA, ALTA_PENDIENTE, CERRADA."),
], fn=SIMPLE)
table("estado_cirugia", "Catálogos y tarifas", "Estados de una solicitud quirúrgica.", [
    ("id_estado_cirugia", "SMALLSERIAL", "PK", "Identificador."),
    ("nombre", "VARCHAR(20)", "NN UQ", "SOLICITADA, PROGRAMADA, REPROGRAMADA, EN_CURSO, REALIZADA, CANCELADA."),
], fn=SIMPLE)

# ------------------------------------------------------------------ Personas
table("medico", "Personas", "Médicos especialistas; la condición docente es un atributo (Act #1 y Act #2).", [
    ("id_medico", "SERIAL", "PK", "Identificador del médico."),
    ("id_usuario", "INTEGER", "NN UQ FK:usuario", "Cuenta de acceso."),
    ("cedula_profesional", "VARCHAR(12)", "NN UQ", "Cédula de especialidad."),
    ("nombres", "VARCHAR(60)", "NN", "Nombre(s)."),
    ("primer_apellido", "VARCHAR(40)", "NN", "Primer apellido."),
    ("segundo_apellido", "VARCHAR(40)", "", "Segundo apellido."),
    ("id_especialidad", "INTEGER", "NN FK:especialidad", "Especialidad."),
    ("id_jornada", "SMALLINT", "NN FK:jornada", "Jornada laboral (RN-15)."),
    ("institucion_egreso", "VARCHAR(120)", "NN", "Institución de egreso (NOM-024)."),
    ("domicilio", "VARCHAR(200)", "NN", "Domicilio del consultorio (NOM-024)."),
    ("telefono", "VARCHAR(15)", "NN", "Teléfono del médico o del complejo."),
    ("es_docente", "BOOLEAN", "NN DEF:FALSE", "Condición de médico docente."),
    ("fecha_contratacion", "DATE", "NN", "Fecha de contratación."),
    ("fecha_baja", "DATE", "", "Baja lógica (RN-18)."),
], fn=SIMPLE)
table("ausencia", "Personas", "Ausencias de médicos que alimentan la disponibilidad y la reasignación (RF-14, RN-03).", [
    ("id_ausencia", "SERIAL", "PK", "Identificador."),
    ("id_medico", "INTEGER", "NN FK:medico", "Médico ausente."),
    ("id_tipo_ausencia", "SMALLINT", "NN FK:tipo_ausencia", "Tipo."),
    ("inicio", "TIMESTAMP", "NN", "Inicio de la ausencia."),
    ("fin", "TIMESTAMP", "NN", "Fin de la ausencia."),
    ("motivo", "VARCHAR(255)", "", "Motivo."),
    ("registrada_en", "TIMESTAMP", "NN DEF:now()", "Fecha de registro."),
], extra=["CHECK (fin > inicio)"], fn=SIMPLE)
table("residente", "Personas", "Médicos residentes R1–R4 (Act #3).", [
    ("id_residente", "SERIAL", "PK", "Identificador."),
    ("id_usuario", "INTEGER", "NN UQ FK:usuario", "Cuenta de acceso."),
    ("matricula", "VARCHAR(12)", "NN UQ", "Matrícula académica."),
    ("nombres", "VARCHAR(60)", "NN", "Nombre(s)."),
    ("primer_apellido", "VARCHAR(40)", "NN", "Primer apellido."),
    ("segundo_apellido", "VARCHAR(40)", "", "Segundo apellido."),
    ("grado", "CHAR(2)", "NN CHK:grado IN ('R1','R2','R3','R4')", "Año de residencia."),
    ("id_especialidad", "INTEGER", "NN FK:especialidad", "Especialidad de la residencia."),
    ("fecha_ingreso", "DATE", "NN", "Ingreso a la residencia."),
    ("fecha_baja", "DATE", "", "Baja lógica."),
], fn=SIMPLE)
table("paciente", "Personas", "Réplica mínima del paciente (el registro inicial pertenece a Admisión).", [
    ("id_paciente", "SERIAL", "PK", "Identificador local."),
    ("id_usuario", "INTEGER", "UQ FK:usuario", "Cuenta del paciente (opcional)."),
    ("curp", "CHAR(18)", "NN UQ", "CURP."),
    ("id_externo", "VARCHAR(40)", "UQ", "Identificador en el módulo de Admisión."),
    ("nombres", "VARCHAR(60)", "NN", "Nombre(s)."),
    ("primer_apellido", "VARCHAR(40)", "NN", "Primer apellido."),
    ("segundo_apellido", "VARCHAR(40)", "", "Segundo apellido."),
    ("fecha_nacimiento", "DATE", "NN", "Fecha de nacimiento (la edad se calcula)."),
    ("sexo", "CHAR(1)", "NN CHK:sexo IN ('H','M')", "Sexo."),
    ("telefono", "VARCHAR(15)", "NN", "Teléfono para SMS."),
    ("correo", "VARCHAR(120)", "", "Correo para notificaciones."),
], fn=SIMPLE)

# ------------------------------------------------------------------ Citas
table("referencia", "Citas y consultas", "Pases de referencia de Medicina General (RN-01). La vigencia se calcula.", [
    ("id_referencia", "SERIAL", "PK", "Identificador."),
    ("folio", "VARCHAR(20)", "NN UQ", "Folio del pase."),
    ("id_paciente", "INTEGER", "NN FK:paciente", "Paciente referido."),
    ("id_especialidad", "INTEGER", "NN FK:especialidad", "Especialidad destino."),
    ("medico_general", "VARCHAR(120)", "NN", "Nombre o ID externo del médico general."),
    ("motivo", "VARCHAR(500)", "NN", "Motivo de la referencia."),
    ("fecha_emision", "DATE", "NN", "Fecha de emisión."),
], fn=SIMPLE)
table("cita", "Citas y consultas", "Citas de especialidad (primera vez y seguimiento).", [
    ("id_cita", "SERIAL", "PK", "Identificador."),
    ("id_paciente", "INTEGER", "NN FK:paciente", "Paciente."),
    ("id_medico", "INTEGER", "NN FK:medico", "Médico asignado actualmente."),
    ("inicio", "TIMESTAMP", "NN", "Inicio del bloque de 30 min (RN-15)."),
    ("id_estado_cita", "SMALLINT", "NN FK:estado_cita", "Estado."),
    ("registrada_por", "INTEGER", "NN FK:usuario", "Usuario que agendó."),
    ("registrada_en", "TIMESTAMP", "NN DEF:now()", "Fecha de registro."),
], extra=["CHECK (EXTRACT(MINUTE FROM inicio) IN (0,30))"], fn=SIMPLE)
table("cita_primera_vez", "Citas y consultas", "Asociación 1:1 entre una cita de primera vez y su pase de referencia (RN-01).", [
    ("id_cita", "INTEGER", "PK FK:cita", "Cita de primera vez."),
    ("id_referencia", "INTEGER", "NN UQ FK:referencia", "Pase utilizado (uso único)."),
], fn=SIMPLE)
table("historial_cita", "Citas y consultas", "Reasignaciones y reprogramaciones de una cita (RN-03, RN-16).", [
    ("id_historial", "SERIAL", "PK", "Identificador."),
    ("id_cita", "INTEGER", "NN FK:cita", "Cita afectada."),
    ("tipo", "VARCHAR(14)", "NN CHK:tipo IN ('REASIGNACION','REPROGRAMACION')", "Tipo de movimiento."),
    ("id_medico_anterior", "INTEGER", "NN FK:medico", "Médico antes del cambio."),
    ("id_medico_nuevo", "INTEGER", "NN FK:medico", "Médico después del cambio."),
    ("inicio_anterior", "TIMESTAMP", "NN", "Horario antes del cambio."),
    ("inicio_nuevo", "TIMESTAMP", "NN", "Horario después del cambio."),
    ("id_ausencia", "INTEGER", "FK:ausencia", "Ausencia que originó la reasignación."),
    ("realizado_en", "TIMESTAMP", "NN DEF:now()", "Fecha del movimiento."),
], fn=SIMPLE)
table("notificacion", "Citas y consultas", "Notificaciones SMS o correo al paciente (RT-13).", [
    ("id_notificacion", "SERIAL", "PK", "Identificador."),
    ("id_cita", "INTEGER", "NN FK:cita", "Cita notificada."),
    ("canal", "VARCHAR(6)", "NN CHK:canal IN ('SMS','CORREO')", "Canal de envío."),
    ("token_enlace", "CHAR(43)", "UQ", "Token de un solo uso para reprogramar (RN-16)."),
    ("token_usado", "BOOLEAN", "NN DEF:FALSE", "El enlace ya se utilizó."),
    ("estado_envio", "VARCHAR(10)", "NN CHK:estado_envio IN ('PENDIENTE','ENVIADA','FALLIDA')", "Estado del envío (ERR-25)."),
    ("creada_en", "TIMESTAMP", "NN DEF:now()", "Fecha de creación."),
], fn=SIMPLE)
table("consulta", "Citas y consultas", "Atención especializada derivada de una cita (RF-10).", [
    ("id_consulta", "SERIAL", "PK", "Identificador."),
    ("id_cita", "INTEGER", "NN UQ FK:cita", "Cita atendida (paciente y médico se obtienen de ella)."),
    ("motivo", "VARCHAR(500)", "NN", "Motivo de consulta."),
    ("nota_evolucion", "TEXT", "NN", "Nota de evolución."),
    ("plan_tratamiento", "TEXT", "", "Plan de tratamiento."),
    ("version", "INTEGER", "NN DEF:1", "Versión para control de concurrencia optimista (ERR-26)."),
    ("firmada_en", "TIMESTAMP", "", "Firma; después ya no se modifica (RNF-4)."),
], fn=SIMPLE)

# ------------------------------------------------------------------ Interconsulta
table("interconsulta", "Interconsultas", "Solicitudes de Urgencias a la especialidad (RF-4).", [
    ("id_interconsulta", "SERIAL", "PK", "Identificador."),
    ("folio_urgencias", "VARCHAR(20)", "NN UQ", "Folio del módulo de Urgencias."),
    ("id_paciente", "INTEGER", "NN FK:paciente", "Paciente."),
    ("id_especialidad", "INTEGER", "NN FK:especialidad", "Especialidad solicitada."),
    ("id_medico", "INTEGER", "FK:medico", "Especialista asignado."),
    ("medico_urgencias", "VARCHAR(120)", "NN", "Médico de urgencias solicitante (ID externo)."),
    ("motivo", "VARCHAR(500)", "NN", "Motivo."),
    ("solicitada_en", "TIMESTAMP", "NN", "Fecha de solicitud."),
    ("id_estado_interconsulta", "SMALLINT", "NN FK:estado_interconsulta", "Estado."),
], fn=SIMPLE)
table("valoracion", "Interconsultas", "Valoraciones del especialista en una interconsulta.", [
    ("id_valoracion", "SERIAL", "PK", "Identificador."),
    ("id_interconsulta", "INTEGER", "NN FK:interconsulta", "Interconsulta."),
    ("valoracion", "TEXT", "NN", "Valoración clínica."),
    ("plan", "TEXT", "", "Plan sugerido."),
    ("registrada_en", "TIMESTAMP", "NN DEF:now()", "Fecha de registro."),
], fn=SIMPLE)
table("firma_alta", "Interconsultas", "Firmas del alta médica conjunta (RN-11).", [
    ("id_firma", "SERIAL", "PK", "Identificador."),
    ("id_interconsulta", "INTEGER", "NN FK:interconsulta", "Interconsulta."),
    ("rol_firmante", "VARCHAR(12)", "NN CHK:rol_firmante IN ('ESPECIALISTA','URGENCIAS')", "Rol que firma."),
    ("firmante", "VARCHAR(120)", "NN", "Cédula o ID del médico que firma."),
    ("indicaciones", "TEXT", "", "Indicaciones de egreso."),
    ("firmado_en", "TIMESTAMP", "NN DEF:now()", "Fecha de la firma."),
], extra=["UNIQUE (id_interconsulta, rol_firmante)"],
   fn=composite("id_interconsulta, rol_firmante", "Cada fila es una sola firma; firmante y fecha dependen de la combinación completa."))

# ------------------------------------------------------------------ Registro clínico
table("signos_vitales", "Registro clínico", "Signos vitales tomados en una consulta o valoración.", [
    ("id_signos", "SERIAL", "PK", "Identificador."),
    ("id_consulta", "INTEGER", "FK:consulta", "Consulta (excluyente con valoración)."),
    ("id_valoracion", "INTEGER", "FK:valoracion", "Valoración (excluyente con consulta)."),
    ("peso_kg", "NUMERIC(5,2)", "NN CHK:peso_kg BETWEEN 0.5 AND 400", "Peso."),
    ("talla_cm", "NUMERIC(5,1)", "NN CHK:talla_cm BETWEEN 30 AND 250", "Talla."),
    ("presion_sistolica", "SMALLINT", "CHK:presion_sistolica BETWEEN 50 AND 260", "mmHg."),
    ("presion_diastolica", "SMALLINT", "CHK:presion_diastolica BETWEEN 30 AND 160", "mmHg."),
    ("frecuencia_cardiaca", "SMALLINT", "CHK:frecuencia_cardiaca BETWEEN 20 AND 250", "Latidos por minuto."),
    ("temperatura_c", "NUMERIC(4,1)", "CHK:temperatura_c BETWEEN 30 AND 45", "Grados Celsius."),
    ("registrado_en", "TIMESTAMP", "NN DEF:now()", "Fecha de toma."),
], extra=["CHECK (num_nonnulls(id_consulta, id_valoracion) = 1)"], fn=SIMPLE)
table("diagnostico_atencion", "Registro clínico", "Diagnósticos CIE-10 asentados en una consulta o valoración.", [
    ("id_diagnostico_atencion", "SERIAL", "PK", "Identificador."),
    ("id_consulta", "INTEGER", "FK:consulta", "Consulta (excluyente con valoración)."),
    ("id_valoracion", "INTEGER", "FK:valoracion", "Valoración (excluyente con consulta)."),
    ("codigo_cie10", "VARCHAR(7)", "NN FK:diagnostico_cie10", "Diagnóstico."),
    ("es_principal", "BOOLEAN", "NN DEF:FALSE", "Diagnóstico principal."),
    ("observacion", "VARCHAR(255)", "", "Observación."),
], extra=["CHECK (num_nonnulls(id_consulta, id_valoracion) = 1)"], fn=SIMPLE)
table("receta", "Registro clínico", "Recetas electrónicas (NOM-024-SSA3-2012). Médico, paciente y diagnóstico se obtienen de la atención de origen.", [
    ("id_receta", "SERIAL", "PK", "Identificador."),
    ("folio", "VARCHAR(20)", "NN UQ", "Folio de la receta."),
    ("id_consulta", "INTEGER", "FK:consulta", "Consulta de origen (excluyente)."),
    ("id_valoracion", "INTEGER", "FK:valoracion", "Valoración de origen (excluyente)."),
    ("emitida_en", "TIMESTAMP", "NN DEF:now()", "Fecha de emisión."),
    ("vigencia_hasta", "TIMESTAMP", "", "Vencimiento legal fijado al emitir (72 h hábiles, RN-07); nulo si no hay controlados."),
    ("indicaciones", "TEXT", "", "Indicaciones generales."),
    ("firma_digital", "VARCHAR(128)", "NN", "Huella de la firma electrónica del médico."),
], extra=["CHECK (num_nonnulls(id_consulta, id_valoracion) = 1)"], fn=SIMPLE + " vigencia_hasta es un hecho legal fijado al emitir, no una función de otros atributos de la tupla.")
table("receta_detalle", "Registro clínico", "Medicamentos prescritos en una receta.", [
    ("id_receta_detalle", "SERIAL", "PK", "Identificador."),
    ("id_receta", "INTEGER", "NN FK:receta", "Receta."),
    ("id_medicamento", "INTEGER", "NN FK:medicamento", "Medicamento."),
    ("dosis", "VARCHAR(60)", "NN", "Dosis."),
    ("via_administracion", "VARCHAR(30)", "NN", "Vía."),
    ("frecuencia", "VARCHAR(60)", "NN", "Frecuencia."),
    ("duracion_dias", "SMALLINT", "NN CHK:duracion_dias > 0", "Duración del tratamiento."),
    ("cantidad", "SMALLINT", "NN CHK:cantidad > 0", "Unidades a surtir."),
], extra=["UNIQUE (id_receta, id_medicamento)"],
   fn=composite("id_receta, id_medicamento", "Dosis, vía, frecuencia y cantidad dependen del par receta-medicamento."))

# ------------------------------------------------------------------ Quirúrgico
table("solicitud_quirofano", "Quirófano", "Solicitudes de quirófano del especialista (RF-13).", [
    ("id_solicitud", "SERIAL", "PK", "Identificador."),
    ("id_paciente", "INTEGER", "NN FK:paciente", "Paciente."),
    ("id_medico", "INTEGER", "NN FK:medico", "Especialista solicitante y cirujano."),
    ("id_procedimiento", "INTEGER", "NN FK:procedimiento", "Procedimiento."),
    ("id_interconsulta", "INTEGER", "FK:interconsulta", "Interconsulta de origen (obligatoria si es emergencia)."),
    ("es_emergencia", "BOOLEAN", "NN DEF:FALSE", "Emergencia real de Urgencias (RN-10)."),
    ("requiere_sangre", "BOOLEAN", "NN", "Requiere hemoderivados."),
    ("anestesiologo", "VARCHAR(120)", "NN", "Anestesiólogo (ID externo)."),
    ("medico_asistente", "VARCHAR(120)", "", "Médico que asiste."),
    ("num_enfermeros", "SMALLINT", "NN CHK:num_enfermeros >= 1", "Enfermeros requeridos."),
    ("permite_residentes", "BOOLEAN", "NN DEF:FALSE", "Admite residentes (RN-12)."),
    ("fecha_preferida", "DATE", "NN", "Fecha solicitada."),
    ("justificacion", "VARCHAR(500)", "NN", "Para qué se necesita."),
    ("id_estado_cirugia", "SMALLINT", "NN FK:estado_cirugia", "Estado."),
    ("solicitada_en", "TIMESTAMP", "NN DEF:now()", "Fecha de solicitud."),
], extra=["CHECK (NOT es_emergencia OR id_interconsulta IS NOT NULL)"], fn=SIMPLE)
table("insumo_solicitud", "Quirófano", "Elementos requeridos por la cirugía.", [
    ("id_insumo_solicitud", "SERIAL", "PK", "Identificador."),
    ("id_solicitud", "INTEGER", "NN FK:solicitud_quirofano", "Solicitud."),
    ("descripcion", "VARCHAR(120)", "NN", "Insumo."),
    ("cantidad", "SMALLINT", "NN CHK:cantidad > 0", "Cantidad."),
], extra=["UNIQUE (id_solicitud, descripcion)"],
   fn=composite("id_solicitud, descripcion", "La cantidad depende del par solicitud-insumo."))
table("programacion_quirofano", "Quirófano", "Asignaciones de sala y horario; las reprogramaciones conservan la anterior como no vigente (RN-08, RN-10).", [
    ("id_programacion", "SERIAL", "PK", "Identificador."),
    ("id_solicitud", "INTEGER", "NN FK:solicitud_quirofano", "Solicitud programada."),
    ("id_quirofano", "SMALLINT", "NN FK:quirofano", "Sala asignada."),
    ("inicio", "TIMESTAMP", "NN", "Inicio."),
    ("fin", "TIMESTAMP", "NN", "Fin."),
    ("vigente", "BOOLEAN", "NN DEF:TRUE", "Programación vigente."),
    ("motivo_cambio", "VARCHAR(255)", "", "Motivo de la reprogramación."),
    ("programada_en", "TIMESTAMP", "NN DEF:now()", "Fecha de registro."),
], extra=["CHECK (fin > inicio)",
          "EXCLUDE USING gist (id_quirofano WITH =, tsrange(inicio, fin) WITH &&) WHERE (vigente)"], fn=SIMPLE)
table("participacion_residente", "Quirófano", "Solicitudes de residentes para participar en cirugías (RF-16, RF-17).", [
    ("id_participacion", "SERIAL", "PK", "Identificador."),
    ("id_solicitud", "INTEGER", "NN FK:solicitud_quirofano", "Cirugía."),
    ("id_residente", "INTEGER", "NN FK:residente", "Residente."),
    ("rol", "VARCHAR(10)", "NN CHK:rol IN ('OBSERVADOR','AUXILIAR')", "Rol solicitado."),
    ("estado", "VARCHAR(10)", "NN CHK:estado IN ('SOLICITADA','ACEPTADA','RECHAZADA')", "Estado."),
    ("comentario", "VARCHAR(255)", "", "Comentario de la resolución."),
    ("solicitada_en", "TIMESTAMP", "NN DEF:now()", "Fecha de solicitud."),
    ("resuelta_en", "TIMESTAMP", "", "Fecha de resolución."),
], extra=["UNIQUE (id_solicitud, id_residente)"],
   fn=composite("id_solicitud, id_residente", "Rol, estado y fechas dependen del par cirugía-residente."))

# ------------------------------------------------------------------ Hospitalización
table("orden_hospitalizacion", "Hospitalización", "Órdenes de internamiento (RF-20).", [
    ("id_orden", "SERIAL", "PK", "Identificador."),
    ("folio", "VARCHAR(20)", "NN UQ", "Folio de la orden."),
    ("id_paciente", "INTEGER", "NN FK:paciente", "Paciente."),
    ("id_medico", "INTEGER", "NN FK:medico", "Especialista que ordena."),
    ("codigo_cie10", "VARCHAR(7)", "NN FK:diagnostico_cie10", "Diagnóstico de ingreso."),
    ("motivo", "VARCHAR(500)", "NN", "Motivo."),
    ("indicaciones", "TEXT", "NN", "Indicaciones médicas."),
    ("estado", "VARCHAR(10)", "NN CHK:estado IN ('EMITIDA','ACEPTADA','RECHAZADA','CERRADA')", "Estado según Hospitalización; CERRADA al registrarse el egreso."),
    ("emitida_en", "TIMESTAMP", "NN DEF:now()", "Fecha de emisión."),
], fn=SIMPLE)
table("estancia", "Hospitalización", "Estancia confirmada por el módulo de Hospitalización.", [
    ("id_estancia", "SERIAL", "PK", "Identificador."),
    ("id_orden", "INTEGER", "NN UQ FK:orden_hospitalizacion", "Orden que originó la estancia."),
    ("ingreso", "TIMESTAMP", "NN", "Ingreso a piso."),
    ("egreso", "TIMESTAMP", "", "Egreso (nulo si sigue internado)."),
    ("cama_externa", "VARCHAR(20)", "", "Cama asignada por Hospitalización."),
], extra=["CHECK (egreso IS NULL OR egreso > ingreso)"], fn=SIMPLE)
table("alta_hospitalizacion", "Hospitalización", "Alta médica en piso autorizada por el especialista tratante (RN-11).", [
    ("id_estancia", "INTEGER", "PK FK:estancia", "Estancia autorizada para egreso."),
    ("id_medico", "INTEGER", "NN FK:medico", "Especialista que firma el alta."),
    ("indicaciones", "TEXT", "NN", "Indicaciones de egreso."),
    ("firmada_en", "TIMESTAMP", "NN DEF:now()", "Fecha de la autorización."),
], fn=SIMPLE)

# ------------------------------------------------------------------ Académico
table("vinculacion_academica", "Académico", "Tutela de un residente por un médico docente en una actividad (RF-21).", [
    ("id_vinculacion", "SERIAL", "PK", "Identificador."),
    ("id_residente", "INTEGER", "NN FK:residente", "Residente."),
    ("id_docente", "INTEGER", "NN FK:medico", "Médico docente."),
    ("actividad", "VARCHAR(120)", "NN", "Actividad formativa."),
    ("inicio", "DATE", "NN", "Inicio."),
    ("fin", "DATE", "", "Fin (nulo si está vigente)."),
], extra=["CHECK (fin IS NULL OR fin >= inicio)"], fn=SIMPLE)
table("residente_consulta", "Académico", "Consultas a las que un residente fue vinculado (RF-5, RF-21).", [
    ("id_residente_consulta", "SERIAL", "PK", "Identificador."),
    ("id_vinculacion", "INTEGER", "NN FK:vinculacion_academica", "Vinculación."),
    ("id_consulta", "INTEGER", "NN FK:consulta", "Consulta."),
], extra=["UNIQUE (id_vinculacion, id_consulta)"],
   fn=composite("id_vinculacion, id_consulta", "Relación binaria pura: con dos atributos no puede existir una dependencia de reunión no trivial."))
table("evaluacion", "Académico", "Evaluaciones del docente al residente (RF-22).", [
    ("id_evaluacion", "SERIAL", "PK", "Identificador."),
    ("id_vinculacion", "INTEGER", "NN FK:vinculacion_academica", "Vinculación evaluada (residente y docente)."),
    ("calificacion", "NUMERIC(4,2)", "NN CHK:calificacion BETWEEN 0 AND 10", "Calificación (RN-17)."),
    ("comentarios", "VARCHAR(1000)", "NN", "Retroalimentación."),
    ("evaluada_en", "TIMESTAMP", "NN DEF:now()", "Fecha."),
], fn=SIMPLE)

AREAS = ["Seguridad", "Catálogos y tarifas", "Personas", "Citas y consultas", "Interconsultas", "Registro clínico", "Quirófano", "Hospitalización", "Académico"]

# Índices y vistas
INDEXES = [
    "CREATE UNIQUE INDEX ux_cita_medico_bloque ON cita (id_medico, inicio) WHERE id_estado_cita IN (1, 2, 3);  -- RN-15: un médico, un bloque activo",
    "CREATE UNIQUE INDEX ux_diagnostico_principal_consulta ON diagnostico_atencion (id_consulta) WHERE es_principal AND id_consulta IS NOT NULL;",
    "CREATE UNIQUE INDEX ux_orden_activa ON orden_hospitalizacion (id_paciente) WHERE estado IN ('EMITIDA', 'ACEPTADA');  -- ERR-29: una orden activa por paciente; al egreso pasa a CERRADA",
    "CREATE INDEX ix_cita_paciente ON cita (id_paciente);",
    "CREATE INDEX ix_interconsulta_estado ON interconsulta (id_especialidad, id_estado_interconsulta);",
    "CREATE INDEX ix_ausencia_medico ON ausencia (id_medico, inicio, fin);",
    "CREATE INDEX ix_bitacora_entidad ON bitacora (entidad, id_entidad);",
]

VIEWS = [
"""CREATE VIEW v_referencia_vigente AS
SELECT r.*, r.fecha_emision + 15 AS vence_el,
       (CURRENT_DATE <= r.fecha_emision + 15) AS vigente,
       EXISTS (SELECT 1 FROM cita_primera_vez c WHERE c.id_referencia = r.id_referencia) AS utilizada
FROM referencia r;""",
"""CREATE VIEW v_alta_conjunta AS
SELECT i.id_interconsulta, i.folio_urgencias,
       COUNT(f.id_firma) AS firmas,
       (COUNT(f.id_firma) = 2) AS alta_autorizada
FROM interconsulta i LEFT JOIN firma_alta f ON f.id_interconsulta = i.id_interconsulta
GROUP BY i.id_interconsulta, i.folio_urgencias;""",
"""-- RN-13: ciclos de 2 a 3 días = ceil(días / 3), mínimo 1; cama por día aparte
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
              ORDER BY tc.vigente_desde DESC LIMIT 1) c ON TRUE;""",
"""CREATE VIEW v_tarifa_consulta_vigente AS
SELECT DISTINCT ON (id_especialidad) id_especialidad, monto, vigente_desde
FROM tarifa_consulta WHERE vigente_desde <= CURRENT_DATE
ORDER BY id_especialidad, vigente_desde DESC;""",
]

FUNCTIONS = [
"""-- RN-07: suma horas hábiles excluyendo sábados, domingos y días festivos (cálculo exacto al minuto)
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
END $$;""",
"""-- RN-01: la cita de primera vez debe usar un pase vigente, de la especialidad y del mismo paciente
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
FOR EACH ROW EXECUTE FUNCTION fn_valida_primera_vez();""",
"""-- RNF-4: una consulta firmada no se modifica; control de versión optimista
CREATE OR REPLACE FUNCTION fn_consulta_inmutable() RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  IF OLD.firmada_en IS NOT NULL THEN RAISE EXCEPTION 'RNF-4 La consulta ya fue firmada'; END IF;
  IF NEW.version <> OLD.version + 1 THEN RAISE EXCEPTION 'ERR-26 Conflicto de versión'; END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER tg_consulta_inmutable BEFORE UPDATE ON consulta
FOR EACH ROW EXECUTE FUNCTION fn_consulta_inmutable();""",
"""-- RN-17: solo médicos con condición docente pueden tener vinculaciones
CREATE OR REPLACE FUNCTION fn_valida_docente() RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM medico WHERE id_medico = NEW.id_docente AND es_docente AND fecha_baja IS NULL) THEN
    RAISE EXCEPTION 'ERR-02 El médico no es docente activo';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER tg_valida_docente BEFORE INSERT OR UPDATE ON vinculacion_academica
FOR EACH ROW EXECUTE FUNCTION fn_valida_docente();""",
]

# ------------------------------------------------------------------ Datos semilla
ESPECIALIDADES = [
    ("Cardiología", "CLINICA", 1800), ("Neurología", "CLINICA", 1700), ("Neurocirugía", "QUIRURGICA", 2000),
    ("Pediatría", "CLINICA", 1200), ("Ginecología y Obstetricia", "QUIRURGICA", 1500), ("Traumatología y Ortopedia", "QUIRURGICA", 1600),
    ("Oftalmología", "QUIRURGICA", 1400), ("Otorrinolaringología", "QUIRURGICA", 1400), ("Dermatología", "CLINICA", 1300),
    ("Endocrinología", "CLINICA", 1500), ("Gastroenterología", "CLINICA", 1600), ("Neumología", "CLINICA", 1500),
    ("Nefrología", "CLINICA", 1600), ("Urología", "QUIRURGICA", 1500), ("Oncología Médica", "CLINICA", 2000),
    ("Psiquiatría", "CLINICA", 1500), ("Reumatología", "CLINICA", 1500), ("Cirugía General", "QUIRURGICA", 1400),
    ("Cirugía Cardiotorácica", "QUIRURGICA", 2000), ("Hematología", "CLINICA", 1700),
]
PROCEDIMIENTOS = [
    ("Apendicectomía laparoscópica", "Cirugía General", 90, 18000), ("Colecistectomía laparoscópica", "Cirugía General", 120, 22000),
    ("Hernioplastia inguinal", "Cirugía General", 90, 15000), ("Artroplastia total de rodilla", "Traumatología y Ortopedia", 150, 65000),
    ("Facoemulsificación de catarata", "Oftalmología", 45, 20000), ("Cesárea", "Ginecología y Obstetricia", 60, 25000),
    ("Amigdalectomía", "Otorrinolaringología", 60, 14000), ("Resección transuretral de próstata", "Urología", 90, 30000),
    ("Craneotomía para resección tumoral", "Neurocirugía", 300, 120000), ("Revascularización coronaria", "Cirugía Cardiotorácica", 300, 150000),
]
CIE10 = [("I10", "Hipertensión esencial (primaria)"), ("E11.9", "Diabetes mellitus tipo 2 sin complicaciones"),
         ("J45.9", "Asma, no especificada"), ("K35.8", "Apendicitis aguda, otra y la no especificada"),
         ("K80.2", "Cálculo de la vesícula biliar sin colecistitis"), ("M17.1", "Otras gonartrosis primarias"),
         ("G40.9", "Epilepsia, tipo no especificado"), ("N40", "Hiperplasia de la próstata"),
         ("C50.9", "Tumor maligno de la mama, parte no especificada"), ("F32.9", "Episodio depresivo, no especificado"),
         ("H25.9", "Catarata senil, no especificada"), ("I25.1", "Enfermedad aterosclerótica del corazón")]
MEDICAMENTOS = [
    ("PAR-500", "Paracetamol", "Paracetamol", "Tableta", "Caja con 10 tabletas de 500 mg", False),
    ("LOS-50", "Losartán", "Losartán potásico", "Tableta", "Caja con 30 tabletas de 50 mg", False),
    ("MET-850", "Metformina", "Metformina clorhidrato", "Tableta", "Caja con 30 tabletas de 850 mg", False),
    ("OME-20", "Omeprazol", "Omeprazol", "Cápsula", "Caja con 14 cápsulas de 20 mg", False),
    ("AMX-500", "Amoxicilina", "Amoxicilina", "Cápsula", "Caja con 12 cápsulas de 500 mg", False),
    ("CLZ-2", "Clonazepam", "Clonazepam", "Tableta", "Caja con 30 tabletas de 2 mg", True),
    ("MOR-10", "Morfina", "Sulfato de morfina", "Solución inyectable", "Caja con 5 ampolletas de 10 mg/mL", True),
    ("MDZ-15", "Midazolam", "Midazolam", "Solución inyectable", "Caja con 5 ampolletas de 15 mg/3 mL", True),
    ("TAC-1", "Tacrolimus", "Tacrolimus", "Cápsula", "Caja con 50 cápsulas de 1 mg", True),
    ("MTX-25", "Metotrexato", "Metotrexato sódico", "Solución inyectable", "Frasco ámpula de 50 mg/2 mL", True),
]

def festivos(anio):
    """Días de descanso obligatorio (art. 74 LFT)."""
    def nth_monday(m, n):
        d = dt.date(anio, m, 1)
        d += dt.timedelta(days=(7 - d.weekday()) % 7)
        return d + dt.timedelta(weeks=n - 1)
    return [(dt.date(anio, 1, 1), "Año Nuevo"), (nth_monday(2, 1), "Día de la Constitución"),
            (nth_monday(3, 3), "Natalicio de Benito Juárez"), (dt.date(anio, 5, 1), "Día del Trabajo"),
            (dt.date(anio, 9, 16), "Día de la Independencia"), (nth_monday(11, 3), "Día de la Revolución"),
            (dt.date(anio, 12, 25), "Navidad")]

def q(s):
    return "'" + str(s).replace("'", "''") + "'"

def seed_sql():
    L = ["-- ===================== DATOS SEMILLA =====================",
         "INSERT INTO rol (nombre) VALUES ('ESPECIALISTA'), ('DOCENTE'), ('RESIDENTE'), ('PACIENTE'), ('RECEPCION'), ('ADMINISTRADOR');",
         "INSERT INTO jornada (nombre, hora_entrada, hora_salida) VALUES ('MATUTINA', '06:00', '17:00'), ('VESPERTINA', '13:00', '22:00');",
         "INSERT INTO tipo_ausencia (nombre) VALUES ('VACACIONES'), ('INCAPACIDAD'), ('DESCANSO'), ('AUSENCIA_IMPREVISTA');",
         "INSERT INTO estado_cita (nombre) VALUES ('PROGRAMADA'), ('REASIGNADA'), ('REPROGRAMADA'), ('ATENDIDA'), ('CANCELADA'), ('NO_ASISTIO');",
         "INSERT INTO estado_interconsulta (nombre) VALUES ('NUEVA'), ('EN_ATENCION'), ('VALORADA'), ('ALTA_PENDIENTE'), ('CERRADA');",
         "INSERT INTO estado_cirugia (nombre) VALUES ('SOLICITADA'), ('PROGRAMADA'), ('REPROGRAMADA'), ('EN_CURSO'), ('REALIZADA'), ('CANCELADA');",
         "INSERT INTO quirofano (nombre) VALUES ('Quirófano 1'), ('Quirófano 2'), ('Quirófano 3'), ('Quirófano 4');"]
    L.append("INSERT INTO especialidad (nombre, tipo) VALUES\n  " + ",\n  ".join(f"({q(n)}, {q(t)})" for n, t, _ in ESPECIALIDADES) + ";")
    L.append("INSERT INTO tarifa_consulta (id_especialidad, monto, vigente_desde)\nSELECT e.id_especialidad, v.monto, DATE '2026-01-01' FROM especialidad e JOIN (VALUES\n  "
             + ",\n  ".join(f"({q(n)}, {m})" for n, _, m in ESPECIALIDADES) + "\n) AS v(nombre, monto) ON v.nombre = e.nombre;")
    L.append("INSERT INTO tarifa_hospitalizacion (id_especialidad, monto_ciclo, vigente_desde)\nSELECT id_especialidad, 1000.00, DATE '2026-01-01' FROM especialidad;")
    L.append("INSERT INTO tarifa_cama (monto_dia, vigente_desde) VALUES (200.00, DATE '2026-01-01');")
    L.append("INSERT INTO procedimiento (nombre, id_especialidad, duracion_estimada_min)\nSELECT v.nombre, e.id_especialidad, v.dur FROM (VALUES\n  "
             + ",\n  ".join(f"({q(n)}, {q(e)}, {d})" for n, e, d, _ in PROCEDIMIENTOS) + "\n) AS v(nombre, esp, dur) JOIN especialidad e ON e.nombre = v.esp;")
    L.append("INSERT INTO tarifa_procedimiento (id_procedimiento, monto, vigente_desde)\nSELECT p.id_procedimiento, v.monto, DATE '2026-01-01' FROM (VALUES\n  "
             + ",\n  ".join(f"({q(n)}, {m})" for n, _, _, m in PROCEDIMIENTOS) + "\n) AS v(nombre, monto) JOIN procedimiento p ON p.nombre = v.nombre;")
    L.append("INSERT INTO diagnostico_cie10 (codigo, descripcion) VALUES\n  " + ",\n  ".join(f"({q(c)}, {q(d)})" for c, d in CIE10) + ";")
    L.append("INSERT INTO medicamento (clave_farmacia, nombre, principio_activo, forma_farmaceutica, presentacion, es_controlado) VALUES\n  "
             + ",\n  ".join(f"({q(a)}, {q(b)}, {q(c)}, {q(d)}, {q(e)}, {'TRUE' if f else 'FALSE'})" for a, b, c, d, e, f in MEDICAMENTOS) + ";")
    fs = festivos(2026) + festivos(2027)
    L.append("INSERT INTO dia_festivo (fecha, descripcion) VALUES\n  " + ",\n  ".join(f"(DATE {q(d.isoformat())}, {q(n)})" for d, n in fs) + ";")
    return "\n\n".join(L)

def parse(cons):
    toks = cons.split(" ") if cons else []
    out = dict(pk=False, nn=False, uq=False, fk=None, df=None, chk=None)
    i = 0
    while i < len(toks):
        t = toks[i]
        if t == "PK": out["pk"] = True
        elif t == "NN": out["nn"] = True
        elif t == "UQ": out["uq"] = True
        elif t.startswith("FK:"): out["fk"] = t[3:]
        elif t.startswith("DEF:"): out["df"] = t[4:]
        elif t.startswith("CHK:"):
            out["chk"] = " ".join([t[4:]] + toks[i + 1:]); break
        i += 1
    return out

def pk_of(t):
    return [c[0] for c in T[t]["cols"] if parse(c[2])["pk"]][0]

def ddl():
    L = ["-- Módulo de Medicina de Especialidad — esquema PostgreSQL (compatible con Neon)",
         "-- Generado a partir del diccionario de datos del Capítulo 5. Forma normal: 5FN.",
         "BEGIN;", "CREATE EXTENSION IF NOT EXISTS btree_gist;  -- necesaria para la restricción EXCLUDE de quirófanos", ""]
    for name in ORDER:
        rows = []
        for c, typ, cons, _ in T[name]["cols"]:
            p = parse(cons)
            s = f"  {c} {typ}"
            if p["pk"]: s += " PRIMARY KEY"
            if p["nn"] and not p["pk"]: s += " NOT NULL"
            if p["uq"]: s += " UNIQUE"
            if p["df"]: s += f" DEFAULT {p['df']}"
            if p["fk"]: s += f" REFERENCES {p['fk']} ({pk_of(p['fk'])})"
            if p["chk"]: s += f" CHECK ({p['chk']})"
            rows.append(s)
        rows += ["  " + e for e in T[name]["extra"]]
        L.append(f"-- {T[name]['desc']}\nCREATE TABLE {name} (\n" + ",\n".join(rows) + "\n);\n")
    L.append("-- ===================== ÍNDICES =====================")
    L += INDEXES
    L.append("\n-- ===================== FUNCIONES Y DISPARADORES =====================")
    L += FUNCTIONS
    L.append("\n-- ===================== VISTAS =====================")
    L += VIEWS
    L.append("")
    L.append(seed_sql())
    L.append("\nCOMMIT;")
    return "\n".join(L) + "\n"

def order_for_create():
    """Ordena tablas para que cada FK apunte a una tabla ya creada."""
    done, out = set(), []
    def visit(n):
        if n in done: return
        for c in T[n]["cols"]:
            fk = parse(c[2])["fk"]
            if fk and fk != n: visit(fk)
        done.add(n); out.append(n)
    for n in list(ORDER): visit(n)
    return out

ORDER[:] = order_for_create()

if __name__ == "__main__":
    import sys
    open(sys.argv[1], "w", encoding="utf-8").write(ddl())
    print(len(ORDER), "tablas")
