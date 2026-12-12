# -*- coding: utf-8 -*-
"""Esquemas de entrada (marshmallow) usados por flask-smorest para validar y documentar la API (RT-4)."""
from marshmallow import Schema, fields, validate, validates_schema, ValidationError, pre_load

F = fields
Req = dict(required=True)


class Login(Schema):
    correo = F.Email(**Req)
    contrasena = F.String(**Req, validate=validate.Length(min=1))


# ---------------------------------------------------------------- administración
class EspecialidadIn(Schema):
    nombre = F.String(**Req, validate=validate.Length(min=3, max=80))
    tipo = F.String(**Req, validate=validate.OneOf(["CLINICA", "QUIRURGICA"]))
    descripcion = F.String(load_default=None, validate=validate.Length(max=255))
    tarifa = F.Decimal(load_default=None, places=2)
    vigente_desde = F.Date(load_default=None)


class EspecialidadCambio(Schema):
    nombre = F.String(validate=validate.Length(min=3, max=80))
    tipo = F.String(validate=validate.OneOf(["CLINICA", "QUIRURGICA"]))
    descripcion = F.String(validate=validate.Length(max=255))


class TarifaIn(Schema):
    monto = F.Decimal(**Req, places=2)
    vigente_desde = F.Date(**Req)


class TarifaHospIn(Schema):
    monto_ciclo = F.Decimal(**Req, places=2, validate=validate.Range(min=0.01))
    vigente_desde = F.Date(**Req)


class TarifaCamaIn(Schema):
    monto_dia = F.Decimal(**Req, places=2, validate=validate.Range(min=0.01))
    vigente_desde = F.Date(**Req)


class ProcedimientoIn(Schema):
    nombre = F.String(**Req, validate=validate.Length(min=3, max=120))
    id_especialidad = F.Integer(**Req)
    duracion_estimada_min = F.Integer(**Req, validate=validate.Range(15, 720))
    tarifa = F.Decimal(**Req, places=2, validate=validate.Range(min=0.01))
    vigente_desde = F.Date(**Req)


class MedicoIn(Schema):
    correo = F.Email(**Req)
    contrasena = F.String(**Req, validate=validate.Length(min=8))
    cedula_profesional = F.String(**Req, validate=validate.Regexp(r"^\d{7,12}$"))
    nombres = F.String(**Req, validate=validate.Length(min=1, max=60))
    primer_apellido = F.String(**Req, validate=validate.Length(min=1, max=40))
    segundo_apellido = F.String(load_default=None, validate=validate.Length(max=40))
    id_especialidad = F.Integer(**Req)
    id_jornada = F.Integer(**Req)
    institucion_egreso = F.String(**Req, validate=validate.Length(max=120))
    domicilio = F.String(**Req, validate=validate.Length(max=200))
    telefono = F.String(**Req, validate=validate.Regexp(r"^\d{10,15}$"))
    es_docente = F.Boolean(load_default=False)
    fecha_contratacion = F.Date(**Req)


class MedicoCambio(Schema):
    nombres = F.String(validate=validate.Length(min=1, max=60))
    primer_apellido = F.String(validate=validate.Length(min=1, max=40))
    segundo_apellido = F.String(validate=validate.Length(max=40), allow_none=True)
    institucion_egreso = F.String(validate=validate.Length(max=120))
    domicilio = F.String(validate=validate.Length(max=200))
    telefono = F.String(validate=validate.Regexp(r"^\d{10,15}$"))
    es_docente = F.Boolean()
    id_jornada = F.Integer()


class AusenciaIn(Schema):
    id_tipo_ausencia = F.Integer(**Req)
    inicio = F.DateTime(**Req)
    fin = F.DateTime(**Req)
    motivo = F.String(load_default=None, validate=validate.Length(max=255))

    @validates_schema
    def _orden(self, d, **_):
        if d["fin"] <= d["inicio"]:
            raise ValidationError("El fin debe ser posterior al inicio.", "fin")


class RangoFechas(Schema):
    desde = F.Date(load_default=None)
    hasta = F.Date(load_default=None)


# ---------------------------------------------------------------- pacientes, referencias y citas
class PacienteIn(Schema):
    curp = F.String(**Req, validate=validate.Regexp(r"^[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d$"))
    id_externo = F.String(load_default=None, validate=validate.Length(max=40))
    nombres = F.String(**Req, validate=validate.Length(min=1, max=60))
    primer_apellido = F.String(**Req, validate=validate.Length(min=1, max=40))
    segundo_apellido = F.String(load_default=None, validate=validate.Length(max=40))
    fecha_nacimiento = F.Date(**Req)
    sexo = F.String(**Req, validate=validate.OneOf(["H", "M"]))
    telefono = F.String(**Req, validate=validate.Regexp(r"^\d{10,15}$"))
    correo = F.Email(load_default=None)


class ReferenciaIn(Schema):
    folio = F.String(**Req, validate=validate.Length(min=1, max=20))
    id_paciente = F.Integer(load_default=None)
    paciente = F.Nested(PacienteIn, load_default=None)
    id_especialidad = F.Integer(**Req)
    medico_general = F.String(**Req, validate=validate.Length(max=120))
    motivo = F.String(**Req, validate=validate.Length(max=500))
    fecha_emision = F.Date(**Req)

    @validates_schema
    def _paciente(self, d, **_):
        if not d.get("id_paciente") and not d.get("paciente"):
            raise ValidationError("Indique id_paciente o los datos del paciente.", "paciente")


class CitaPrimeraVezIn(Schema):
    folio_referencia = F.String(**Req)
    id_medico = F.Integer(**Req)
    inicio = F.DateTime(**Req)


class CitaSeguimientoIn(Schema):
    id_paciente = F.Integer(**Req)
    inicio = F.DateTime(**Req)


class ReprogramarIn(Schema):
    id_medico = F.Integer(**Req)
    inicio = F.DateTime(**Req)


class DisponibilidadQuery(Schema):
    desde = F.Date(load_default=None)
    dias = F.Integer(load_default=14, validate=validate.Range(1, 60))


# ---------------------------------------------------------------- atención clínica
class SignosIn(Schema):
    peso_kg = F.Decimal(**Req, places=2, validate=validate.Range(0.5, 400))
    talla_cm = F.Decimal(**Req, places=1, validate=validate.Range(30, 250))
    presion_sistolica = F.Integer(load_default=None, validate=validate.Range(50, 260))
    presion_diastolica = F.Integer(load_default=None, validate=validate.Range(30, 160))
    frecuencia_cardiaca = F.Integer(load_default=None, validate=validate.Range(20, 250))
    temperatura_c = F.Decimal(load_default=None, places=1, validate=validate.Range(30, 45))


class DiagnosticoIn(Schema):
    codigo_cie10 = F.String(**Req, validate=validate.Length(max=7))
    es_principal = F.Boolean(load_default=False)
    observacion = F.String(load_default=None, validate=validate.Length(max=255))


class ConsultaIn(Schema):
    id_cita = F.Integer(**Req)
    motivo = F.String(**Req, validate=validate.Length(min=1, max=500))
    nota_evolucion = F.String(**Req, validate=validate.Length(min=1))
    plan_tratamiento = F.String(load_default=None)
    signos = F.Nested(SignosIn, load_default=None)
    diagnosticos = F.List(F.Nested(DiagnosticoIn), load_default=list)
    firmar = F.Boolean(load_default=False)
    version = F.Integer(load_default=None)


class BusquedaQuery(Schema):
    q = F.String(load_default="")


class InterconsultaIn(Schema):
    folio_urgencias = F.String(**Req, validate=validate.Length(max=20))
    paciente = F.Nested(PacienteIn, **Req)
    id_especialidad = F.Integer(**Req)
    medico_urgencias = F.String(**Req, validate=validate.Length(max=120))
    motivo = F.String(**Req, validate=validate.Length(max=500))


class ValoracionIn(Schema):
    valoracion = F.String(**Req, validate=validate.Length(min=1))
    plan = F.String(load_default=None)
    signos = F.Nested(SignosIn, load_default=None)
    diagnosticos = F.List(F.Nested(DiagnosticoIn), load_default=list)


class FirmaEspecialistaIn(Schema):
    contrasena = F.String(**Req)
    indicaciones = F.String(load_default=None)


class FirmaUrgenciasIn(Schema):
    firmante = F.String(**Req, validate=validate.Length(max=120))
    indicaciones = F.String(load_default=None)


class MedicamentoRecetaIn(Schema):
    id_medicamento = F.Integer(**Req)
    dosis = F.String(**Req, validate=validate.Length(min=1, max=60))
    via_administracion = F.String(**Req, validate=validate.Length(min=1, max=30))
    frecuencia = F.String(**Req, validate=validate.Length(min=1, max=60))
    duracion_dias = F.Integer(**Req, validate=validate.Range(min=1))
    cantidad = F.Integer(**Req, validate=validate.Range(min=1))


class RecetaIn(Schema):
    id_consulta = F.Integer(load_default=None)
    id_valoracion = F.Integer(load_default=None)
    medicamentos = F.List(F.Nested(MedicamentoRecetaIn), **Req, validate=validate.Length(min=1))
    indicaciones = F.String(load_default=None)

    @validates_schema
    def _origen(self, d, **_):
        if bool(d.get("id_consulta")) == bool(d.get("id_valoracion")):
            raise ValidationError("Indique id_consulta o id_valoracion (solo uno).", "id_consulta")


# ---------------------------------------------------------------- quirófano y hospitalización
class InsumoIn(Schema):
    descripcion = F.String(**Req, validate=validate.Length(min=1, max=120))
    cantidad = F.Integer(**Req, validate=validate.Range(min=1))


class SolicitudQuirofanoIn(Schema):
    id_paciente = F.Integer(**Req)
    id_procedimiento = F.Integer(**Req)
    requiere_sangre = F.Boolean(**Req)
    anestesiologo = F.String(**Req, validate=validate.Length(min=1, max=120))
    medico_asistente = F.String(load_default=None, validate=validate.Length(max=120))
    num_enfermeros = F.Integer(**Req, validate=validate.Range(min=1))
    permite_residentes = F.Boolean(load_default=False)
    es_emergencia = F.Boolean(load_default=False)
    id_interconsulta = F.Integer(load_default=None)
    fecha_preferida = F.Date(**Req)
    justificacion = F.String(**Req, validate=validate.Length(min=1, max=500))
    insumos = F.List(F.Nested(InsumoIn), load_default=list)

    @pre_load
    def sin_horario_manual(self, data, **kw):
        """RN-09: la sala y el horario los asigna el sistema; intentar fijarlos es ERR-17."""
        if isinstance(data, dict) and any(k in data for k in ("inicio", "inicio_preferido", "fin", "hora", "id_quirofano")):
            from app.errores import NegocioError
            raise NegocioError("ERR-17")
        return data


class CirugiasQuery(Schema):
    periodo = F.String(load_default="futuras", validate=validate.OneOf(["historial", "activas", "futuras"]))


class ParticipacionIn(Schema):
    id_solicitud = F.Integer(**Req)
    rol = F.String(**Req, validate=validate.OneOf(["OBSERVADOR", "AUXILIAR"]))


class ResolucionIn(Schema):
    decision = F.String(**Req, validate=validate.OneOf(["ACEPTADA", "RECHAZADA"]))
    comentario = F.String(load_default=None, validate=validate.Length(max=255))


class OrdenIn(Schema):
    id_paciente = F.Integer(**Req)
    codigo_cie10 = F.String(**Req)
    motivo = F.String(**Req, validate=validate.Length(min=1, max=500))
    indicaciones = F.String(**Req, validate=validate.Length(min=1))


class RespuestaOrdenIn(Schema):
    aceptada = F.Boolean(**Req)
    ingreso = F.DateTime(load_default=None)
    cama = F.String(load_default=None, validate=validate.Length(max=20))


class EgresoIn(Schema):
    egreso = F.DateTime(**Req)


class AltaPisoIn(Schema):
    contrasena = F.String(**Req)               # firma electrónica: contraseña de la cuenta
    indicaciones = F.String(**Req, validate=validate.Length(min=1))


# ---------------------------------------------------------------- académico
class ResidenteIn(Schema):
    correo = F.Email(**Req)
    contrasena = F.String(**Req, validate=validate.Length(min=8))
    matricula = F.String(**Req, validate=validate.Length(min=1, max=12))
    nombres = F.String(**Req, validate=validate.Length(min=1, max=60))
    primer_apellido = F.String(**Req, validate=validate.Length(min=1, max=40))
    segundo_apellido = F.String(load_default=None, validate=validate.Length(max=40))
    grado = F.String(**Req, validate=validate.OneOf(["R1", "R2", "R3", "R4"]))
    id_especialidad = F.Integer(**Req)
    fecha_ingreso = F.Date(**Req)
    actividad = F.String(**Req, validate=validate.Length(min=1, max=120))


class ResidenteCambio(Schema):
    nombres = F.String(validate=validate.Length(min=1, max=60))
    primer_apellido = F.String(validate=validate.Length(min=1, max=40))
    segundo_apellido = F.String(validate=validate.Length(max=40), allow_none=True)
    grado = F.String(validate=validate.OneOf(["R1", "R2", "R3", "R4"]))


class VincularConsultasIn(Schema):
    ids_consulta = F.List(F.Integer(), **Req, validate=validate.Length(min=1))


class EvaluacionIn(Schema):
    id_residente = F.Integer(**Req)
    calificacion = F.Decimal(**Req, places=2)
    comentarios = F.String(**Req, validate=validate.Length(min=1, max=1000))
