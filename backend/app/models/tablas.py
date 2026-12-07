# -*- coding: utf-8 -*-
"""Modelos generados a partir del diccionario de datos (Capítulo 5). No editar a mano:
la lógica de negocio de cada entidad vive en app/models/dominio.py (mixins)."""
from app.db import ConexionBD
from app.models import dominio

db = ConexionBD.get_instancia().db


class _SinMixin:
    pass


def _mx(nombre):
    return getattr(dominio, nombre + "Mixin", _SinMixin)


class Rol(_mx("Rol"), db.Model):
    """Roles del control de acceso (RBAC)."""
    __tablename__ = "rol"
    id_rol = db.Column(db.SmallInteger, primary_key=True)  # Identificador del rol.
    nombre = db.Column(db.String(40), unique=True, nullable=False)  # ESPECIALISTA, DOCENTE, RESIDENTE, PACIENTE, RECEPCION, ADMINISTRADOR.

class Usuario(_mx("Usuario"), db.Model):
    """Cuentas de acceso al módulo."""
    __tablename__ = "usuario"
    id_usuario = db.Column(db.Integer, primary_key=True)  # Identificador del usuario.
    correo = db.Column(db.String(120), unique=True, nullable=False)  # Correo de inicio de sesión.
    hash_contrasena = db.Column(db.String(255), nullable=False)  # Hash Argon2id con sal individual (RT-9).
    id_rol = db.Column(db.SmallInteger, db.ForeignKey("rol.id_rol"), nullable=False)  # Rol asignado.
    activo = db.Column(db.Boolean, nullable=False, server_default=db.FetchedValue())  # Cuenta habilitada.
    creado_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de alta.

class Bitacora(_mx("Bitacora"), db.Model):
    """Registro de accesos y operaciones sobre información clínica (RNF-4)."""
    __tablename__ = "bitacora"
    __table_args__ = (db.Index("ix_bitacora_entidad", "entidad", "id_entidad"),)
    id_bitacora = db.Column(db.BigInteger, primary_key=True)  # Identificador del evento.
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuario.id_usuario"))  # Usuario que realizó la acción (nulo para procesos automáticos).
    accion = db.Column(db.String(30), nullable=False)  # LECTURA, ALTA, CAMBIO, BAJA, INTENTO_DENEGADO.
    entidad = db.Column(db.String(40), nullable=False)  # Tabla afectada.
    id_entidad = db.Column(db.String(40), nullable=False)  # Identificador del registro afectado.
    ocurrido_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha y hora del evento.
    ip = db.Column(db.String(45))  # Dirección IP de origen.

class Especialidad(_mx("Especialidad"), db.Model):
    """Catálogo institucional de especialidades (mínimo 20)."""
    __tablename__ = "especialidad"
    id_especialidad = db.Column(db.Integer, primary_key=True)  # Identificador de la especialidad.
    nombre = db.Column(db.String(80), unique=True, nullable=False)  # Nombre de la especialidad.
    tipo = db.Column(db.String(10), nullable=False)  # Clínica o quirúrgica.
    descripcion = db.Column(db.String(255))  # Descripción breve.
    activa = db.Column(db.Boolean, nullable=False, server_default=db.FetchedValue())  # Baja lógica (RN-18).

class TarifaConsulta(_mx("TarifaConsulta"), db.Model):
    """Historial de tarifas de consulta por especialidad (RN-04)."""
    __tablename__ = "tarifa_consulta"
    __table_args__ = (db.UniqueConstraint("id_especialidad", "vigente_desde"),)
    id_tarifa_consulta = db.Column(db.Integer, primary_key=True)  # Identificador de la tarifa.
    id_especialidad = db.Column(db.Integer, db.ForeignKey("especialidad.id_especialidad"), nullable=False)  # Especialidad tarifada.
    monto = db.Column(db.Numeric(10, 2, asdecimal=True), nullable=False)  # Honorario de consulta en MXN.
    vigente_desde = db.Column(db.Date, nullable=False)  # Inicio de vigencia.

class Procedimiento(_mx("Procedimiento"), db.Model):
    """Catálogo de procedimientos quirúrgicos."""
    __tablename__ = "procedimiento"
    id_procedimiento = db.Column(db.Integer, primary_key=True)  # Identificador del procedimiento.
    nombre = db.Column(db.String(120), unique=True, nullable=False)  # Nombre del procedimiento.
    id_especialidad = db.Column(db.Integer, db.ForeignKey("especialidad.id_especialidad"), nullable=False)  # Especialidad que lo realiza.
    duracion_estimada_min = db.Column(db.SmallInteger, nullable=False)  # Duración estimada en minutos.

class TarifaProcedimiento(_mx("TarifaProcedimiento"), db.Model):
    """Historial de tarifas quirúrgicas independientes (RN-13)."""
    __tablename__ = "tarifa_procedimiento"
    __table_args__ = (db.UniqueConstraint("id_procedimiento", "vigente_desde"),)
    id_tarifa_procedimiento = db.Column(db.Integer, primary_key=True)  # Identificador de la tarifa.
    id_procedimiento = db.Column(db.Integer, db.ForeignKey("procedimiento.id_procedimiento"), nullable=False)  # Procedimiento tarifado.
    monto = db.Column(db.Numeric(10, 2, asdecimal=True), nullable=False)  # Tarifa en MXN.
    vigente_desde = db.Column(db.Date, nullable=False)  # Inicio de vigencia.

class TarifaHospitalizacion(_mx("TarifaHospitalizacion"), db.Model):
    """Parámetros del ciclo de honorarios por hospitalización (RN-13)."""
    __tablename__ = "tarifa_hospitalizacion"
    __table_args__ = (db.UniqueConstraint("id_especialidad", "vigente_desde"),)
    id_tarifa_hospitalizacion = db.Column(db.Integer, primary_key=True)  # Identificador del parámetro.
    id_especialidad = db.Column(db.Integer, db.ForeignKey("especialidad.id_especialidad"), nullable=False)  # Especialidad.
    monto_ciclo = db.Column(db.Numeric(10, 2, asdecimal=True), nullable=False)  # Honorario por ciclo de estancia (de 2 a 3 días).
    vigente_desde = db.Column(db.Date, nullable=False)  # Inicio de vigencia.

class TarifaCama(_mx("TarifaCama"), db.Model):
    """Historial del costo base de cama por día de hospitalización (RN-13)."""
    __tablename__ = "tarifa_cama"
    id_tarifa_cama = db.Column(db.SmallInteger, primary_key=True)  # Identificador de la tarifa.
    monto_dia = db.Column(db.Numeric(10, 2, asdecimal=True), nullable=False)  # Costo de cama por día en MXN.
    vigente_desde = db.Column(db.Date, unique=True, nullable=False)  # Inicio de vigencia.

class Jornada(_mx("Jornada"), db.Model):
    """Jornadas laborales permitidas (RN-15)."""
    __tablename__ = "jornada"
    id_jornada = db.Column(db.SmallInteger, primary_key=True)  # Identificador de la jornada.
    nombre = db.Column(db.String(20), unique=True, nullable=False)  # MATUTINA o VESPERTINA.
    hora_entrada = db.Column(db.Time, nullable=False)  # Hora de entrada.
    hora_salida = db.Column(db.Time, nullable=False)  # Hora de salida.

class TipoAusencia(_mx("TipoAusencia"), db.Model):
    """Tipos de ausencia médica."""
    __tablename__ = "tipo_ausencia"
    id_tipo_ausencia = db.Column(db.SmallInteger, primary_key=True)  # Identificador.
    nombre = db.Column(db.String(30), unique=True, nullable=False)  # VACACIONES, INCAPACIDAD, DESCANSO, AUSENCIA_IMPREVISTA.

class DiaFestivo(_mx("DiaFestivo"), db.Model):
    """Días inhábiles para el cálculo de horas hábiles (RN-07)."""
    __tablename__ = "dia_festivo"
    fecha = db.Column(db.Date, primary_key=True)  # Fecha inhábil.
    descripcion = db.Column(db.String(80), nullable=False)  # Motivo.

class DiagnosticoCie10(_mx("DiagnosticoCie10"), db.Model):
    """Catálogo de diagnósticos CIE-10."""
    __tablename__ = "diagnostico_cie10"
    codigo = db.Column(db.String(7), primary_key=True)  # Código CIE-10.
    descripcion = db.Column(db.String(255), nullable=False)  # Descripción del diagnóstico.

class Medicamento(_mx("Medicamento"), db.Model):
    """Réplica local del catálogo de Farmacia para prescripción."""
    __tablename__ = "medicamento"
    id_medicamento = db.Column(db.Integer, primary_key=True)  # Identificador local.
    clave_farmacia = db.Column(db.String(20), unique=True, nullable=False)  # Clave en el módulo de Farmacia.
    nombre = db.Column(db.String(120), nullable=False)  # Nombre genérico.
    principio_activo = db.Column(db.String(120), nullable=False)  # Principio activo.
    forma_farmaceutica = db.Column(db.String(40), nullable=False)  # Tableta, jarabe, solución inyectable, etc.
    presentacion = db.Column(db.String(80), nullable=False)  # Presentación comercial.
    es_controlado = db.Column(db.Boolean, nullable=False, server_default=db.FetchedValue())  # Medicamento controlado (RN-06, RN-07).

class Quirofano(_mx("Quirofano"), db.Model):
    """Salas quirúrgicas institucionales (4)."""
    __tablename__ = "quirofano"
    id_quirofano = db.Column(db.SmallInteger, primary_key=True)  # Identificador.
    nombre = db.Column(db.String(20), unique=True, nullable=False)  # Quirófano 1 a 4.
    activo = db.Column(db.Boolean, nullable=False, server_default=db.FetchedValue())  # Disponible para programación.

class EstadoCita(_mx("EstadoCita"), db.Model):
    """Estados de una cita."""
    __tablename__ = "estado_cita"
    id_estado_cita = db.Column(db.SmallInteger, primary_key=True)  # Identificador.
    nombre = db.Column(db.String(20), unique=True, nullable=False)  # PROGRAMADA, REASIGNADA, REPROGRAMADA, ATENDIDA, CANCELADA, NO_ASISTIO.

class EstadoInterconsulta(_mx("EstadoInterconsulta"), db.Model):
    """Estados de una interconsulta."""
    __tablename__ = "estado_interconsulta"
    id_estado_interconsulta = db.Column(db.SmallInteger, primary_key=True)  # Identificador.
    nombre = db.Column(db.String(20), unique=True, nullable=False)  # NUEVA, EN_ATENCION, VALORADA, ALTA_PENDIENTE, CERRADA.

class EstadoCirugia(_mx("EstadoCirugia"), db.Model):
    """Estados de una solicitud quirúrgica."""
    __tablename__ = "estado_cirugia"
    id_estado_cirugia = db.Column(db.SmallInteger, primary_key=True)  # Identificador.
    nombre = db.Column(db.String(20), unique=True, nullable=False)  # SOLICITADA, PROGRAMADA, REPROGRAMADA, EN_CURSO, REALIZADA, CANCELADA.

class Medico(_mx("Medico"), db.Model):
    """Médicos especialistas; la condición docente es un atributo (Act #1 y Act #2)."""
    __tablename__ = "medico"
    id_medico = db.Column(db.Integer, primary_key=True)  # Identificador del médico.
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuario.id_usuario"), unique=True, nullable=False)  # Cuenta de acceso.
    cedula_profesional = db.Column(db.String(12), unique=True, nullable=False)  # Cédula de especialidad.
    nombres = db.Column(db.String(60), nullable=False)  # Nombre(s).
    primer_apellido = db.Column(db.String(40), nullable=False)  # Primer apellido.
    segundo_apellido = db.Column(db.String(40))  # Segundo apellido.
    id_especialidad = db.Column(db.Integer, db.ForeignKey("especialidad.id_especialidad"), nullable=False)  # Especialidad.
    id_jornada = db.Column(db.SmallInteger, db.ForeignKey("jornada.id_jornada"), nullable=False)  # Jornada laboral (RN-15).
    institucion_egreso = db.Column(db.String(120), nullable=False)  # Institución de egreso (NOM-024).
    domicilio = db.Column(db.String(200), nullable=False)  # Domicilio del consultorio (NOM-024).
    telefono = db.Column(db.String(15), nullable=False)  # Teléfono del médico o del complejo.
    es_docente = db.Column(db.Boolean, nullable=False, server_default=db.FetchedValue())  # Condición de médico docente.
    fecha_contratacion = db.Column(db.Date, nullable=False)  # Fecha de contratación.
    fecha_baja = db.Column(db.Date)  # Baja lógica (RN-18).

class Ausencia(_mx("Ausencia"), db.Model):
    """Ausencias de médicos que alimentan la disponibilidad y la reasignación (RF-14, RN-03)."""
    __tablename__ = "ausencia"
    __table_args__ = (db.Index("ix_ausencia_medico", "id_medico", "inicio", "fin"),)
    id_ausencia = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_medico = db.Column(db.Integer, db.ForeignKey("medico.id_medico"), nullable=False)  # Médico ausente.
    id_tipo_ausencia = db.Column(db.SmallInteger, db.ForeignKey("tipo_ausencia.id_tipo_ausencia"), nullable=False)  # Tipo.
    inicio = db.Column(db.DateTime, nullable=False)  # Inicio de la ausencia.
    fin = db.Column(db.DateTime, nullable=False)  # Fin de la ausencia.
    motivo = db.Column(db.String(255))  # Motivo.
    registrada_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de registro.

class Residente(_mx("Residente"), db.Model):
    """Médicos residentes R1–R4 (Act #3)."""
    __tablename__ = "residente"
    id_residente = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuario.id_usuario"), unique=True, nullable=False)  # Cuenta de acceso.
    matricula = db.Column(db.String(12), unique=True, nullable=False)  # Matrícula académica.
    nombres = db.Column(db.String(60), nullable=False)  # Nombre(s).
    primer_apellido = db.Column(db.String(40), nullable=False)  # Primer apellido.
    segundo_apellido = db.Column(db.String(40))  # Segundo apellido.
    grado = db.Column(db.CHAR(2), nullable=False)  # Año de residencia.
    id_especialidad = db.Column(db.Integer, db.ForeignKey("especialidad.id_especialidad"), nullable=False)  # Especialidad de la residencia.
    fecha_ingreso = db.Column(db.Date, nullable=False)  # Ingreso a la residencia.
    fecha_baja = db.Column(db.Date)  # Baja lógica.

class Paciente(_mx("Paciente"), db.Model):
    """Réplica mínima del paciente (el registro inicial pertenece a Admisión)."""
    __tablename__ = "paciente"
    id_paciente = db.Column(db.Integer, primary_key=True)  # Identificador local.
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuario.id_usuario"), unique=True)  # Cuenta del paciente (opcional).
    curp = db.Column(db.CHAR(18), unique=True, nullable=False)  # CURP.
    id_externo = db.Column(db.String(40), unique=True)  # Identificador en el módulo de Admisión.
    nombres = db.Column(db.String(60), nullable=False)  # Nombre(s).
    primer_apellido = db.Column(db.String(40), nullable=False)  # Primer apellido.
    segundo_apellido = db.Column(db.String(40))  # Segundo apellido.
    fecha_nacimiento = db.Column(db.Date, nullable=False)  # Fecha de nacimiento (la edad se calcula).
    sexo = db.Column(db.CHAR(1), nullable=False)  # Sexo.
    telefono = db.Column(db.String(15), nullable=False)  # Teléfono para SMS.
    correo = db.Column(db.String(120))  # Correo para notificaciones.

class Referencia(_mx("Referencia"), db.Model):
    """Pases de referencia de Medicina General (RN-01). La vigencia se calcula."""
    __tablename__ = "referencia"
    id_referencia = db.Column(db.Integer, primary_key=True)  # Identificador.
    folio = db.Column(db.String(20), unique=True, nullable=False)  # Folio del pase.
    id_paciente = db.Column(db.Integer, db.ForeignKey("paciente.id_paciente"), nullable=False)  # Paciente referido.
    id_especialidad = db.Column(db.Integer, db.ForeignKey("especialidad.id_especialidad"), nullable=False)  # Especialidad destino.
    medico_general = db.Column(db.String(120), nullable=False)  # Nombre o ID externo del médico general.
    motivo = db.Column(db.String(500), nullable=False)  # Motivo de la referencia.
    fecha_emision = db.Column(db.Date, nullable=False)  # Fecha de emisión.

class Cita(_mx("Cita"), db.Model):
    """Citas de especialidad (primera vez y seguimiento)."""
    __tablename__ = "cita"
    __table_args__ = (db.Index("ux_cita_medico_bloque", "id_medico", "inicio", unique=True, postgresql_where=db.text("id_estado_cita IN (1, 2, 3)")), db.Index("ix_cita_paciente", "id_paciente"),)
    id_cita = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_paciente = db.Column(db.Integer, db.ForeignKey("paciente.id_paciente"), nullable=False)  # Paciente.
    id_medico = db.Column(db.Integer, db.ForeignKey("medico.id_medico"), nullable=False)  # Médico asignado actualmente.
    inicio = db.Column(db.DateTime, nullable=False)  # Inicio del bloque de 30 min (RN-15).
    id_estado_cita = db.Column(db.SmallInteger, db.ForeignKey("estado_cita.id_estado_cita"), nullable=False)  # Estado.
    registrada_por = db.Column(db.Integer, db.ForeignKey("usuario.id_usuario"), nullable=False)  # Usuario que agendó.
    registrada_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de registro.

class CitaPrimeraVez(_mx("CitaPrimeraVez"), db.Model):
    """Asociación 1:1 entre una cita de primera vez y su pase de referencia (RN-01)."""
    __tablename__ = "cita_primera_vez"
    id_cita = db.Column(db.Integer, db.ForeignKey("cita.id_cita"), primary_key=True)  # Cita de primera vez.
    id_referencia = db.Column(db.Integer, db.ForeignKey("referencia.id_referencia"), unique=True, nullable=False)  # Pase utilizado (uso único).

class HistorialCita(_mx("HistorialCita"), db.Model):
    """Reasignaciones y reprogramaciones de una cita (RN-03, RN-16)."""
    __tablename__ = "historial_cita"
    id_historial = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_cita = db.Column(db.Integer, db.ForeignKey("cita.id_cita"), nullable=False)  # Cita afectada.
    tipo = db.Column(db.String(14), nullable=False)  # Tipo de movimiento.
    id_medico_anterior = db.Column(db.Integer, db.ForeignKey("medico.id_medico"), nullable=False)  # Médico antes del cambio.
    id_medico_nuevo = db.Column(db.Integer, db.ForeignKey("medico.id_medico"), nullable=False)  # Médico después del cambio.
    inicio_anterior = db.Column(db.DateTime, nullable=False)  # Horario antes del cambio.
    inicio_nuevo = db.Column(db.DateTime, nullable=False)  # Horario después del cambio.
    id_ausencia = db.Column(db.Integer, db.ForeignKey("ausencia.id_ausencia"))  # Ausencia que originó la reasignación.
    realizado_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha del movimiento.

class Notificacion(_mx("Notificacion"), db.Model):
    """Notificaciones SMS o correo al paciente (RT-13)."""
    __tablename__ = "notificacion"
    id_notificacion = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_cita = db.Column(db.Integer, db.ForeignKey("cita.id_cita"), nullable=False)  # Cita notificada.
    canal = db.Column(db.String(6), nullable=False)  # Canal de envío.
    token_enlace = db.Column(db.CHAR(43), unique=True)  # Token de un solo uso para reprogramar (RN-16).
    token_usado = db.Column(db.Boolean, nullable=False, server_default=db.FetchedValue())  # El enlace ya se utilizó.
    estado_envio = db.Column(db.String(10), nullable=False)  # Estado del envío (ERR-25).
    creada_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de creación.

class Consulta(_mx("Consulta"), db.Model):
    """Atención especializada derivada de una cita (RF-10)."""
    __tablename__ = "consulta"
    id_consulta = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_cita = db.Column(db.Integer, db.ForeignKey("cita.id_cita"), unique=True, nullable=False)  # Cita atendida (paciente y médico se obtienen de ella).
    motivo = db.Column(db.String(500), nullable=False)  # Motivo de consulta.
    nota_evolucion = db.Column(db.Text, nullable=False)  # Nota de evolución.
    plan_tratamiento = db.Column(db.Text)  # Plan de tratamiento.
    version = db.Column(db.Integer, nullable=False, server_default=db.FetchedValue())  # Versión para control de concurrencia optimista (ERR-26).
    firmada_en = db.Column(db.DateTime)  # Firma; después ya no se modifica (RNF-4).

class Interconsulta(_mx("Interconsulta"), db.Model):
    """Solicitudes de Urgencias a la especialidad (RF-4)."""
    __tablename__ = "interconsulta"
    __table_args__ = (db.Index("ix_interconsulta_estado", "id_especialidad", "id_estado_interconsulta"),)
    id_interconsulta = db.Column(db.Integer, primary_key=True)  # Identificador.
    folio_urgencias = db.Column(db.String(20), unique=True, nullable=False)  # Folio del módulo de Urgencias.
    id_paciente = db.Column(db.Integer, db.ForeignKey("paciente.id_paciente"), nullable=False)  # Paciente.
    id_especialidad = db.Column(db.Integer, db.ForeignKey("especialidad.id_especialidad"), nullable=False)  # Especialidad solicitada.
    id_medico = db.Column(db.Integer, db.ForeignKey("medico.id_medico"))  # Especialista asignado.
    medico_urgencias = db.Column(db.String(120), nullable=False)  # Médico de urgencias solicitante (ID externo).
    motivo = db.Column(db.String(500), nullable=False)  # Motivo.
    solicitada_en = db.Column(db.DateTime, nullable=False)  # Fecha de solicitud.
    id_estado_interconsulta = db.Column(db.SmallInteger, db.ForeignKey("estado_interconsulta.id_estado_interconsulta"), nullable=False)  # Estado.

class Valoracion(_mx("Valoracion"), db.Model):
    """Valoraciones del especialista en una interconsulta."""
    __tablename__ = "valoracion"
    id_valoracion = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_interconsulta = db.Column(db.Integer, db.ForeignKey("interconsulta.id_interconsulta"), nullable=False)  # Interconsulta.
    valoracion = db.Column(db.Text, nullable=False)  # Valoración clínica.
    plan = db.Column(db.Text)  # Plan sugerido.
    registrada_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de registro.

class FirmaAlta(_mx("FirmaAlta"), db.Model):
    """Firmas del alta médica conjunta (RN-11)."""
    __tablename__ = "firma_alta"
    __table_args__ = (db.UniqueConstraint("id_interconsulta", "rol_firmante"),)
    id_firma = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_interconsulta = db.Column(db.Integer, db.ForeignKey("interconsulta.id_interconsulta"), nullable=False)  # Interconsulta.
    rol_firmante = db.Column(db.String(12), nullable=False)  # Rol que firma.
    firmante = db.Column(db.String(120), nullable=False)  # Cédula o ID del médico que firma.
    indicaciones = db.Column(db.Text)  # Indicaciones de egreso.
    firmado_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de la firma.

class SignosVitales(_mx("SignosVitales"), db.Model):
    """Signos vitales tomados en una consulta o valoración."""
    __tablename__ = "signos_vitales"
    id_signos = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_consulta = db.Column(db.Integer, db.ForeignKey("consulta.id_consulta"))  # Consulta (excluyente con valoración).
    id_valoracion = db.Column(db.Integer, db.ForeignKey("valoracion.id_valoracion"))  # Valoración (excluyente con consulta).
    peso_kg = db.Column(db.Numeric(5, 2, asdecimal=True), nullable=False)  # Peso.
    talla_cm = db.Column(db.Numeric(5, 1, asdecimal=True), nullable=False)  # Talla.
    presion_sistolica = db.Column(db.SmallInteger)  # mmHg.
    presion_diastolica = db.Column(db.SmallInteger)  # mmHg.
    frecuencia_cardiaca = db.Column(db.SmallInteger)  # Latidos por minuto.
    temperatura_c = db.Column(db.Numeric(4, 1, asdecimal=True))  # Grados Celsius.
    registrado_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de toma.

class DiagnosticoAtencion(_mx("DiagnosticoAtencion"), db.Model):
    """Diagnósticos CIE-10 asentados en una consulta o valoración."""
    __tablename__ = "diagnostico_atencion"
    __table_args__ = (db.Index("ux_diagnostico_principal_consulta", "id_consulta", unique=True, postgresql_where=db.text("es_principal AND id_consulta IS NOT NULL")),)
    id_diagnostico_atencion = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_consulta = db.Column(db.Integer, db.ForeignKey("consulta.id_consulta"))  # Consulta (excluyente con valoración).
    id_valoracion = db.Column(db.Integer, db.ForeignKey("valoracion.id_valoracion"))  # Valoración (excluyente con consulta).
    codigo_cie10 = db.Column(db.String(7), db.ForeignKey("diagnostico_cie10.codigo"), nullable=False)  # Diagnóstico.
    es_principal = db.Column(db.Boolean, nullable=False, server_default=db.FetchedValue())  # Diagnóstico principal.
    observacion = db.Column(db.String(255))  # Observación.

class Receta(_mx("Receta"), db.Model):
    """Recetas electrónicas (NOM-024-SSA3-2012). Médico, paciente y diagnóstico se obtienen de la atención de origen."""
    __tablename__ = "receta"
    id_receta = db.Column(db.Integer, primary_key=True)  # Identificador.
    folio = db.Column(db.String(20), unique=True, nullable=False)  # Folio de la receta.
    id_consulta = db.Column(db.Integer, db.ForeignKey("consulta.id_consulta"))  # Consulta de origen (excluyente).
    id_valoracion = db.Column(db.Integer, db.ForeignKey("valoracion.id_valoracion"))  # Valoración de origen (excluyente).
    emitida_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de emisión.
    vigencia_hasta = db.Column(db.DateTime)  # Vencimiento legal fijado al emitir (72 h hábiles, RN-07); nulo si no hay controlados.
    indicaciones = db.Column(db.Text)  # Indicaciones generales.
    firma_digital = db.Column(db.String(128), nullable=False)  # Huella de la firma electrónica del médico.

class RecetaDetalle(_mx("RecetaDetalle"), db.Model):
    """Medicamentos prescritos en una receta."""
    __tablename__ = "receta_detalle"
    __table_args__ = (db.UniqueConstraint("id_receta", "id_medicamento"),)
    id_receta_detalle = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_receta = db.Column(db.Integer, db.ForeignKey("receta.id_receta"), nullable=False)  # Receta.
    id_medicamento = db.Column(db.Integer, db.ForeignKey("medicamento.id_medicamento"), nullable=False)  # Medicamento.
    dosis = db.Column(db.String(60), nullable=False)  # Dosis.
    via_administracion = db.Column(db.String(30), nullable=False)  # Vía.
    frecuencia = db.Column(db.String(60), nullable=False)  # Frecuencia.
    duracion_dias = db.Column(db.SmallInteger, nullable=False)  # Duración del tratamiento.
    cantidad = db.Column(db.SmallInteger, nullable=False)  # Unidades a surtir.

class SolicitudQuirofano(_mx("SolicitudQuirofano"), db.Model):
    """Solicitudes de quirófano del especialista (RF-13)."""
    __tablename__ = "solicitud_quirofano"
    id_solicitud = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_paciente = db.Column(db.Integer, db.ForeignKey("paciente.id_paciente"), nullable=False)  # Paciente.
    id_medico = db.Column(db.Integer, db.ForeignKey("medico.id_medico"), nullable=False)  # Especialista solicitante y cirujano.
    id_procedimiento = db.Column(db.Integer, db.ForeignKey("procedimiento.id_procedimiento"), nullable=False)  # Procedimiento.
    id_interconsulta = db.Column(db.Integer, db.ForeignKey("interconsulta.id_interconsulta"))  # Interconsulta de origen (obligatoria si es emergencia).
    es_emergencia = db.Column(db.Boolean, nullable=False, server_default=db.FetchedValue())  # Emergencia real de Urgencias (RN-10).
    requiere_sangre = db.Column(db.Boolean, nullable=False)  # Requiere hemoderivados.
    anestesiologo = db.Column(db.String(120), nullable=False)  # Anestesiólogo (ID externo).
    medico_asistente = db.Column(db.String(120))  # Médico que asiste.
    num_enfermeros = db.Column(db.SmallInteger, nullable=False)  # Enfermeros requeridos.
    permite_residentes = db.Column(db.Boolean, nullable=False, server_default=db.FetchedValue())  # Admite residentes (RN-12).
    fecha_preferida = db.Column(db.Date, nullable=False)  # Fecha solicitada.
    justificacion = db.Column(db.String(500), nullable=False)  # Para qué se necesita.
    id_estado_cirugia = db.Column(db.SmallInteger, db.ForeignKey("estado_cirugia.id_estado_cirugia"), nullable=False)  # Estado.
    solicitada_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de solicitud.

class InsumoSolicitud(_mx("InsumoSolicitud"), db.Model):
    """Elementos requeridos por la cirugía."""
    __tablename__ = "insumo_solicitud"
    __table_args__ = (db.UniqueConstraint("id_solicitud", "descripcion"),)
    id_insumo_solicitud = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_solicitud = db.Column(db.Integer, db.ForeignKey("solicitud_quirofano.id_solicitud"), nullable=False)  # Solicitud.
    descripcion = db.Column(db.String(120), nullable=False)  # Insumo.
    cantidad = db.Column(db.SmallInteger, nullable=False)  # Cantidad.

class ProgramacionQuirofano(_mx("ProgramacionQuirofano"), db.Model):
    """Asignaciones de sala y horario; las reprogramaciones conservan la anterior como no vigente (RN-08, RN-10)."""
    __tablename__ = "programacion_quirofano"
    id_programacion = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_solicitud = db.Column(db.Integer, db.ForeignKey("solicitud_quirofano.id_solicitud"), nullable=False)  # Solicitud programada.
    id_quirofano = db.Column(db.SmallInteger, db.ForeignKey("quirofano.id_quirofano"), nullable=False)  # Sala asignada.
    inicio = db.Column(db.DateTime, nullable=False)  # Inicio.
    fin = db.Column(db.DateTime, nullable=False)  # Fin.
    vigente = db.Column(db.Boolean, nullable=False, server_default=db.FetchedValue())  # Programación vigente.
    motivo_cambio = db.Column(db.String(255))  # Motivo de la reprogramación.
    programada_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de registro.

class ParticipacionResidente(_mx("ParticipacionResidente"), db.Model):
    """Solicitudes de residentes para participar en cirugías (RF-16, RF-17)."""
    __tablename__ = "participacion_residente"
    __table_args__ = (db.UniqueConstraint("id_solicitud", "id_residente"),)
    id_participacion = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_solicitud = db.Column(db.Integer, db.ForeignKey("solicitud_quirofano.id_solicitud"), nullable=False)  # Cirugía.
    id_residente = db.Column(db.Integer, db.ForeignKey("residente.id_residente"), nullable=False)  # Residente.
    rol = db.Column(db.String(10), nullable=False)  # Rol solicitado.
    estado = db.Column(db.String(10), nullable=False)  # Estado.
    comentario = db.Column(db.String(255))  # Comentario de la resolución.
    solicitada_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de solicitud.
    resuelta_en = db.Column(db.DateTime)  # Fecha de resolución.

class OrdenHospitalizacion(_mx("OrdenHospitalizacion"), db.Model):
    """Órdenes de internamiento (RF-20)."""
    __tablename__ = "orden_hospitalizacion"
    __table_args__ = (db.Index("ux_orden_activa", "id_paciente", unique=True, postgresql_where=db.text("estado IN ('EMITIDA', 'ACEPTADA')")),)
    id_orden = db.Column(db.Integer, primary_key=True)  # Identificador.
    folio = db.Column(db.String(20), unique=True, nullable=False)  # Folio de la orden.
    id_paciente = db.Column(db.Integer, db.ForeignKey("paciente.id_paciente"), nullable=False)  # Paciente.
    id_medico = db.Column(db.Integer, db.ForeignKey("medico.id_medico"), nullable=False)  # Especialista que ordena.
    codigo_cie10 = db.Column(db.String(7), db.ForeignKey("diagnostico_cie10.codigo"), nullable=False)  # Diagnóstico de ingreso.
    motivo = db.Column(db.String(500), nullable=False)  # Motivo.
    indicaciones = db.Column(db.Text, nullable=False)  # Indicaciones médicas.
    estado = db.Column(db.String(10), nullable=False)  # Estado según Hospitalización; CERRADA al registrarse el egreso.
    emitida_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de emisión.

class Estancia(_mx("Estancia"), db.Model):
    """Estancia confirmada por el módulo de Hospitalización."""
    __tablename__ = "estancia"
    id_estancia = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_orden = db.Column(db.Integer, db.ForeignKey("orden_hospitalizacion.id_orden"), unique=True, nullable=False)  # Orden que originó la estancia.
    ingreso = db.Column(db.DateTime, nullable=False)  # Ingreso a piso.
    egreso = db.Column(db.DateTime)  # Egreso (nulo si sigue internado).
    cama_externa = db.Column(db.String(20))  # Cama asignada por Hospitalización.

class AltaHospitalizacion(_mx("AltaHospitalizacion"), db.Model):
    """Alta médica en piso autorizada por el especialista tratante (RN-11)."""
    __tablename__ = "alta_hospitalizacion"
    id_estancia = db.Column(db.Integer, db.ForeignKey("estancia.id_estancia"), primary_key=True)  # Estancia autorizada para egreso.
    id_medico = db.Column(db.Integer, db.ForeignKey("medico.id_medico"), nullable=False)  # Especialista que firma el alta.
    indicaciones = db.Column(db.Text, nullable=False)  # Indicaciones de egreso.
    firmada_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha de la autorización.

class VinculacionAcademica(_mx("VinculacionAcademica"), db.Model):
    """Tutela de un residente por un médico docente en una actividad (RF-21)."""
    __tablename__ = "vinculacion_academica"
    id_vinculacion = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_residente = db.Column(db.Integer, db.ForeignKey("residente.id_residente"), nullable=False)  # Residente.
    id_docente = db.Column(db.Integer, db.ForeignKey("medico.id_medico"), nullable=False)  # Médico docente.
    actividad = db.Column(db.String(120), nullable=False)  # Actividad formativa.
    inicio = db.Column(db.Date, nullable=False)  # Inicio.
    fin = db.Column(db.Date)  # Fin (nulo si está vigente).

class ResidenteConsulta(_mx("ResidenteConsulta"), db.Model):
    """Consultas a las que un residente fue vinculado (RF-5, RF-21)."""
    __tablename__ = "residente_consulta"
    __table_args__ = (db.UniqueConstraint("id_vinculacion", "id_consulta"),)
    id_residente_consulta = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_vinculacion = db.Column(db.Integer, db.ForeignKey("vinculacion_academica.id_vinculacion"), nullable=False)  # Vinculación.
    id_consulta = db.Column(db.Integer, db.ForeignKey("consulta.id_consulta"), nullable=False)  # Consulta.

class Evaluacion(_mx("Evaluacion"), db.Model):
    """Evaluaciones del docente al residente (RF-22)."""
    __tablename__ = "evaluacion"
    id_evaluacion = db.Column(db.Integer, primary_key=True)  # Identificador.
    id_vinculacion = db.Column(db.Integer, db.ForeignKey("vinculacion_academica.id_vinculacion"), nullable=False)  # Vinculación evaluada (residente y docente).
    calificacion = db.Column(db.Numeric(4, 2, asdecimal=True), nullable=False)  # Calificación (RN-17).
    comentarios = db.Column(db.String(1000), nullable=False)  # Retroalimentación.
    evaluada_en = db.Column(db.DateTime, nullable=False, server_default=db.FetchedValue())  # Fecha.


TABLAS = {"rol": Rol, "usuario": Usuario, "bitacora": Bitacora, "especialidad": Especialidad, "tarifa_consulta": TarifaConsulta, "procedimiento": Procedimiento, "tarifa_procedimiento": TarifaProcedimiento, "tarifa_hospitalizacion": TarifaHospitalizacion, "tarifa_cama": TarifaCama, "jornada": Jornada, "tipo_ausencia": TipoAusencia, "dia_festivo": DiaFestivo, "diagnostico_cie10": DiagnosticoCie10, "medicamento": Medicamento, "quirofano": Quirofano, "estado_cita": EstadoCita, "estado_interconsulta": EstadoInterconsulta, "estado_cirugia": EstadoCirugia, "medico": Medico, "ausencia": Ausencia, "residente": Residente, "paciente": Paciente, "referencia": Referencia, "cita": Cita, "cita_primera_vez": CitaPrimeraVez, "historial_cita": HistorialCita, "notificacion": Notificacion, "consulta": Consulta, "interconsulta": Interconsulta, "valoracion": Valoracion, "firma_alta": FirmaAlta, "signos_vitales": SignosVitales, "diagnostico_atencion": DiagnosticoAtencion, "receta": Receta, "receta_detalle": RecetaDetalle, "solicitud_quirofano": SolicitudQuirofano, "insumo_solicitud": InsumoSolicitud, "programacion_quirofano": ProgramacionQuirofano, "participacion_residente": ParticipacionResidente, "orden_hospitalizacion": OrdenHospitalizacion, "estancia": Estancia, "alta_hospitalizacion": AltaHospitalizacion, "vinculacion_academica": VinculacionAcademica, "residente_consulta": ResidenteConsulta, "evaluacion": Evaluacion}
