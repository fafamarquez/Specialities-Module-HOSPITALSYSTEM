/**
 * Contratos de la API REST del módulo (backend Flask, prefijo /api).
 *
 * Los nombres de los campos son los mismos que envía y recibe el backend: las fechas llegan como texto ISO
 * local sin zona ('2026-12-07' o '2026-12-07T10:30:00') y los montos como número.
 */

// ---------------------------------------------------------------- comunes

/** Confirmación MSG-xx que el backend agrega a las respuestas de escritura. */
export interface Mensaje {
  codigo: string;
  mensaje: string;
}

export type ConMensaje<T> = T & Mensaje;

/** Resultado del envío a otro módulo del hospital; si falló, la operación local se conserva (ERR-25). */
export interface EnvioIntegracion {
  enviado: boolean;
  simulado?: boolean;
  codigo?: string;
}

// ---------------------------------------------------------------- sesión

export type RolApi =
  | 'ESPECIALISTA'
  | 'DOCENTE'
  | 'RESIDENTE'
  | 'PACIENTE'
  | 'RECEPCION'
  | 'ADMINISTRADOR';

/** Perfiles del frontend: el docente es un especialista con es_docente, así que ve ambos menús. */
export type Rol = 'especialista' | 'docente' | 'residente' | 'paciente' | 'recepcion' | 'admin';

export interface LoginRespuesta {
  token: string;
  rol: RolApi;
  id_usuario: number;
}

export interface RefreshRespuesta {
  token: string;
  rol: RolApi;
}

export interface Usuario {
  id_usuario: number;
  correo: string;
  id_rol: number;
  activo: boolean;
  creado_en: string;
}

export interface Yo {
  usuario: Usuario;
  rol: RolApi;
  perfil: MedicoBase | ResidenteBase | Paciente | null;
}

/** Sesión guardada en el navegador. */
export interface Sesion {
  token: string;
  rol: RolApi;
  roles: Rol[];
  correo: string;
  nombre: string;
  /** Texto bajo el nombre en la barra lateral (rol, grado…). */
  detalle: string;
  id_usuario: number;
  id_medico?: number;
  id_residente?: number;
  id_paciente?: number;
  id_especialidad?: number;
  es_docente?: boolean;
  grado?: Grado;
}

// ---------------------------------------------------------------- catálogos

export type TipoEspecialidad = 'CLINICA' | 'QUIRURGICA';

export interface Especialidad {
  id_especialidad: number;
  nombre: string;
  tipo: TipoEspecialidad;
  descripcion: string | null;
  activa: boolean;
  tarifa_vigente: number | null;
  tarifa_desde: string | null;
}

export interface NuevaEspecialidad {
  nombre: string;
  tipo: TipoEspecialidad;
  descripcion?: string | null;
  tarifa?: number | null;
  vigente_desde?: string | null;
}

export interface CambioEspecialidad {
  nombre?: string;
  tipo?: TipoEspecialidad;
  descripcion?: string;
}

export interface TarifaConsulta {
  id_tarifa_consulta: number;
  id_especialidad: number;
  monto: number;
  vigente_desde: string;
}

export interface TarifaHospitalizacion {
  id_tarifa_hospitalizacion: number;
  id_especialidad: number;
  monto_ciclo: number;
  vigente_desde: string;
}

export interface TarifaCama {
  id_tarifa_cama: number;
  monto_dia: number;
  vigente_desde: string;
}

export interface TarifaProcedimiento {
  id_tarifa_procedimiento: number;
  id_procedimiento: number;
  monto: number;
  vigente_desde: string;
}

export interface Procedimiento {
  id_procedimiento: number;
  nombre: string;
  id_especialidad: number;
  duracion_estimada_min: number;
  tarifa_vigente: number | null;
}

export interface NuevoProcedimiento {
  nombre: string;
  id_especialidad: number;
  duracion_estimada_min: number;
  tarifa: number;
  vigente_desde: string;
}

export type NombreJornada = 'MATUTINA' | 'VESPERTINA';

export interface Jornada {
  id_jornada: number;
  nombre: NombreJornada;
  hora_entrada: string;
  hora_salida: string;
}

export interface TipoAusencia {
  id_tipo_ausencia: number;
  nombre: string;
}

export interface Quirofano {
  id_quirofano: number;
  nombre: string;
  activo: boolean;
}

export interface Catalogos {
  jornadas: Jornada[];
  tipos_ausencia: TipoAusencia[];
  quirofanos: Quirofano[];
}

export interface Cie10 {
  codigo: string;
  descripcion: string;
}

export interface Medicamento {
  id_medicamento: number;
  clave_farmacia: string;
  nombre: string;
  principio_activo: string;
  forma_farmaceutica: string;
  presentacion: string;
  es_controlado: boolean;
}

// ---------------------------------------------------------------- médicos y disponibilidad

export interface MedicoBase {
  id_medico: number;
  id_usuario: number;
  cedula_profesional: string;
  nombres: string;
  primer_apellido: string;
  segundo_apellido: string | null;
  id_especialidad: number;
  id_jornada: number;
  institucion_egreso: string;
  domicilio: string;
  telefono: string;
  es_docente: boolean;
  fecha_contratacion: string;
  fecha_baja: string | null;
}

export interface Medico extends MedicoBase {
  nombre: string;
  correo: string;
  especialidad: string;
  jornada: NombreJornada;
  activo: boolean;
}

export interface NuevoMedico {
  correo: string;
  contrasena: string;
  cedula_profesional: string;
  nombres: string;
  primer_apellido: string;
  segundo_apellido?: string | null;
  id_especialidad: number;
  id_jornada: number;
  institucion_egreso: string;
  domicilio: string;
  telefono: string;
  es_docente?: boolean;
  fecha_contratacion: string;
}

export interface CambioMedico {
  nombres?: string;
  primer_apellido?: string;
  segundo_apellido?: string | null;
  institucion_egreso?: string;
  domicilio?: string;
  telefono?: string;
  es_docente?: boolean;
  id_jornada?: number;
}

export interface Ausencia {
  id_ausencia: number;
  id_medico: number;
  id_tipo_ausencia: number;
  inicio: string;
  fin: string;
  motivo: string | null;
  registrada_en: string;
}

export interface NuevaAusencia {
  id_tipo_ausencia: number;
  inicio: string;
  fin: string;
  motivo?: string | null;
}

export interface ResultadoAusencia extends Mensaje {
  ausencia: Ausencia;
  resumen: {
    reasignadas: { id_cita: number; id_medico_nuevo: number }[];
    pendientes: { id_cita: number; codigo: string; mensaje: string }[];
  };
}

export interface Disponibilidad {
  id_medico: number;
  jornada: NombreJornada;
  /** Inicios de los bloques libres de 30 minutos. */
  bloques: string[];
}

// ---------------------------------------------------------------- pacientes, referencias y citas

export type Sexo = 'H' | 'M';

export interface Paciente {
  id_paciente: number;
  id_usuario: number | null;
  curp: string;
  id_externo: string | null;
  nombres: string;
  primer_apellido: string;
  segundo_apellido: string | null;
  fecha_nacimiento: string;
  sexo: Sexo;
  telefono: string;
  correo: string | null;
}

/** Paciente con nombre completo y edad calculados por el backend. */
export interface PacienteResumen extends Paciente {
  nombre: string;
  edad: number;
}

export interface DatosPaciente {
  curp: string;
  id_externo?: string | null;
  nombres: string;
  primer_apellido: string;
  segundo_apellido?: string | null;
  fecha_nacimiento: string;
  sexo: Sexo;
  telefono: string;
  correo?: string | null;
}

export interface Referencia {
  id_referencia: number;
  folio: string;
  id_paciente: number;
  id_especialidad: number;
  medico_general: string;
  motivo: string;
  fecha_emision: string;
  vence_el: string;
  vigente: boolean;
  utilizada: boolean;
}

export interface ReferenciaConPaciente extends Referencia {
  paciente: Paciente;
}

export interface NuevaReferencia {
  folio: string;
  id_paciente?: number | null;
  paciente?: DatosPaciente | null;
  id_especialidad: number;
  medico_general: string;
  motivo: string;
  fecha_emision: string;
}

export type EstadoCita =
  | 'PROGRAMADA'
  | 'REASIGNADA'
  | 'REPROGRAMADA'
  | 'ATENDIDA'
  | 'CANCELADA'
  | 'NO_ASISTIO';

export type TipoCita = 'PRIMERA_VEZ' | 'SEGUIMIENTO';

export interface CitaBase {
  id_cita: number;
  id_paciente: number;
  id_medico: number;
  inicio: string;
  id_estado_cita: number;
  registrada_por: number;
  registrada_en: string;
  estado: EstadoCita;
}

export interface Cita extends CitaBase {
  medico: string;
  especialidad: string;
  tipo: TipoCita;
}

/** Cita de la agenda del especialista: incluye el nombre del paciente. */
export interface CitaAgenda extends Cita {
  paciente: string;
}

export interface OpcionReprogramacion {
  id_medico: number;
  medico: string;
  bloques: string[];
}

export interface Reprogramacion {
  cita: Cita;
  opciones: OpcionReprogramacion[];
  historial: Cita[];
}

// ---------------------------------------------------------------- expediente y atención

export interface SignosVitales {
  id_signos: number;
  id_consulta: number | null;
  id_valoracion: number | null;
  peso_kg: number;
  talla_cm: number;
  presion_sistolica: number | null;
  presion_diastolica: number | null;
  frecuencia_cardiaca: number | null;
  temperatura_c: number | null;
  registrado_en: string;
}

export interface DiagnosticoAtencion {
  id_diagnostico_atencion: number;
  id_consulta: number | null;
  id_valoracion: number | null;
  codigo_cie10: string;
  es_principal: boolean;
  observacion: string | null;
  descripcion: string;
}

export interface RecetaResumen {
  id_receta: number;
  folio: string;
  id_consulta: number | null;
  id_valoracion: number | null;
  emitida_en: string;
  vigencia_hasta: string | null;
  indicaciones: string | null;
  firma_digital: string;
}

export interface Consulta {
  id_consulta: number;
  id_cita: number;
  motivo: string;
  nota_evolucion: string;
  plan_tratamiento: string | null;
  version: number;
  firmada_en: string | null;
}

export interface ConsultaExpediente extends Consulta {
  fecha: string;
  medico: string;
  especialidad: string;
  signos: SignosVitales[];
  diagnosticos: DiagnosticoAtencion[];
  recetas: RecetaResumen[];
}

export interface Valoracion {
  id_valoracion: number;
  id_interconsulta: number;
  valoracion: string;
  plan: string | null;
  registrada_en: string;
}

export interface ValoracionExpediente extends Valoracion {
  signos: SignosVitales[];
  diagnosticos: DiagnosticoAtencion[];
  recetas: RecetaResumen[];
}

export type RolFirmante = 'ESPECIALISTA' | 'URGENCIAS';

export interface FirmaAlta {
  id_firma: number;
  id_interconsulta: number;
  rol_firmante: RolFirmante;
  firmante: string;
  indicaciones: string | null;
  firmado_en: string;
}

export type EstadoInterconsulta = 'NUEVA' | 'EN_ATENCION' | 'VALORADA' | 'ALTA_PENDIENTE' | 'CERRADA';

export interface InterconsultaBase {
  id_interconsulta: number;
  folio_urgencias: string;
  id_paciente: number;
  id_especialidad: number;
  id_medico: number | null;
  medico_urgencias: string;
  motivo: string;
  solicitada_en: string;
  id_estado_interconsulta: number;
  estado: EstadoInterconsulta;
}

export interface InterconsultaExpediente extends InterconsultaBase {
  valoraciones: ValoracionExpediente[];
  firmas_alta: FirmaAlta[];
}

export type EstadoCirugia =
  | 'SOLICITADA'
  | 'PROGRAMADA'
  | 'REPROGRAMADA'
  | 'EN_CURSO'
  | 'REALIZADA'
  | 'CANCELADA';

export interface SolicitudQuirofano {
  id_solicitud: number;
  id_paciente: number;
  id_medico: number;
  id_procedimiento: number;
  id_interconsulta: number | null;
  es_emergencia: boolean;
  requiere_sangre: boolean;
  anestesiologo: string;
  medico_asistente: string | null;
  num_enfermeros: number;
  permite_residentes: boolean;
  fecha_preferida: string;
  justificacion: string;
  id_estado_cirugia: number;
  solicitada_en: string;
}

export interface Programacion {
  id_programacion: number;
  id_solicitud: number;
  id_quirofano: number;
  inicio: string;
  fin: string;
  vigente: boolean;
  motivo_cambio: string | null;
  programada_en: string;
}

export interface CirugiaExpediente extends SolicitudQuirofano {
  estado: EstadoCirugia;
  procedimiento: string;
  programacion: Programacion | null;
}

export type EstadoOrden = 'EMITIDA' | 'ACEPTADA' | 'RECHAZADA' | 'CERRADA';

export interface OrdenHospitalizacion {
  id_orden: number;
  folio: string;
  id_paciente: number;
  id_medico: number;
  codigo_cie10: string;
  motivo: string;
  indicaciones: string;
  estado: EstadoOrden;
  emitida_en: string;
}

export interface Estancia {
  id_estancia: number;
  id_orden: number;
  ingreso: string;
  egreso: string | null;
  cama_externa: string | null;
}

export interface OrdenExpediente extends OrdenHospitalizacion {
  estancia: Estancia | null;
}

export interface Expediente {
  paciente: PacienteResumen;
  consultas: ConsultaExpediente[];
  interconsultas: InterconsultaExpediente[];
  cirugias: CirugiaExpediente[];
  ordenes_hospitalizacion: OrdenExpediente[];
  solo_lectura: boolean;
}

export interface Atencion {
  cita: CitaBase;
  paciente: PacienteResumen;
  consulta: Consulta | null;
  version: number | null;
}

export interface SignosIn {
  peso_kg: number;
  talla_cm: number;
  presion_sistolica?: number | null;
  presion_diastolica?: number | null;
  frecuencia_cardiaca?: number | null;
  temperatura_c?: number | null;
}

export interface DiagnosticoIn {
  codigo_cie10: string;
  es_principal: boolean;
  observacion?: string | null;
}

export interface ConsultaIn {
  id_cita: number;
  motivo: string;
  nota_evolucion: string;
  plan_tratamiento?: string | null;
  signos?: SignosIn | null;
  diagnosticos: DiagnosticoIn[];
  firmar: boolean;
  version?: number | null;
}

// ---------------------------------------------------------------- interconsultas y alta

export interface Interconsulta extends InterconsultaBase {
  paciente: string;
}

export interface InterconsultaDetalle extends Interconsulta {
  valoraciones: Valoracion[];
  firmas: FirmaAlta[];
}

export interface ValoracionIn {
  valoracion: string;
  plan?: string | null;
  signos?: SignosIn | null;
  diagnosticos: DiagnosticoIn[];
}

export interface ResultadoValoracion extends Mensaje {
  valoracion: Valoracion;
  interconsulta: Interconsulta;
  integracion: EnvioIntegracion;
}

/** Respuesta de la firma del especialista: 200 si el alta quedó autorizada, 202 si falta la otra firma. */
export interface ResultadoFirma extends Interconsulta, Mensaje {
  integracion: EnvioIntegracion | null;
  aviso?: { codigo: string; mensaje: string };
}

// ---------------------------------------------------------------- recetas

export interface DatosReceta {
  medico: {
    nombre: string;
    especialidad: string;
    cedula: string;
    institucion: string;
    institucion_egreso: string;
    domicilio: string;
    telefono: string;
  };
  paciente: {
    nombre: string;
    edad: number;
    sexo: Sexo;
    peso_kg: number | null;
    talla_cm: number | null;
    curp: string;
  };
  diagnostico: string | null;
}

export interface BorradorReceta extends DatosReceta {
  faltantes: string[];
  origen_firmado: boolean;
}

export interface MedicamentoRecetaIn {
  id_medicamento: number;
  dosis: string;
  via_administracion: string;
  frecuencia: string;
  duracion_dias: number;
  cantidad: number;
}

export interface MedicamentoReceta extends MedicamentoRecetaIn {
  id_receta_detalle: number;
  id_receta: number;
  nombre: string;
  clave_farmacia: string;
  forma_farmaceutica: string;
  presentacion: string;
  es_controlado: boolean;
}

export interface Receta extends RecetaResumen, DatosReceta {
  medicamentos: MedicamentoReceta[];
  controlada: boolean;
  ventana_surtimiento: string | null;
}

export interface RecetaIn {
  id_consulta?: number | null;
  id_valoracion?: number | null;
  medicamentos: MedicamentoRecetaIn[];
  indicaciones?: string | null;
}

export interface RecetaEmitida extends Receta, Mensaje {
  integracion: EnvioIntegracion;
}

// ---------------------------------------------------------------- quirófano

export interface Insumo {
  id_insumo_solicitud: number;
  id_solicitud: number;
  descripcion: string;
  cantidad: number;
}

export interface Cirugia extends SolicitudQuirofano {
  estado: EstadoCirugia;
  procedimiento: string;
  paciente: string;
  cirujano: string;
  insumos: Insumo[];
  programacion: (Programacion & { quirofano: string | null }) | null;
}

export interface CirugiaPropia extends Cirugia {
  residentes_pendientes: number;
}

export type PeriodoCirugias = 'futuras' | 'activas' | 'historial';

export type RolParticipacion = 'OBSERVADOR' | 'AUXILIAR';
export type EstadoParticipacion = 'SOLICITADA' | 'ACEPTADA' | 'RECHAZADA';

export interface Participacion {
  id_participacion: number;
  id_solicitud: number;
  id_residente: number;
  rol: RolParticipacion;
  estado: EstadoParticipacion;
  comentario: string | null;
  solicitada_en: string;
  resuelta_en: string | null;
}

export interface ParticipacionDetalle extends Participacion {
  residente: string;
  grado: Grado;
}

export interface CirugiaDetalle extends Cirugia {
  participaciones: ParticipacionDetalle[];
  historial_programacion: Programacion[];
}

export interface ParticipacionConCirugia extends Participacion {
  cirugia: Cirugia;
}

export interface InsumoIn {
  descripcion: string;
  cantidad: number;
}

export interface SolicitudQuirofanoIn {
  id_paciente: number;
  id_procedimiento: number;
  requiere_sangre: boolean;
  anestesiologo: string;
  medico_asistente?: string | null;
  num_enfermeros: number;
  permite_residentes?: boolean;
  es_emergencia?: boolean;
  id_interconsulta?: number | null;
  fecha_preferida: string;
  justificacion: string;
  insumos: InsumoIn[];
}

// ---------------------------------------------------------------- hospitalización y honorarios

export interface AltaHospitalizacion {
  id_estancia: number;
  id_medico: number;
  indicaciones: string;
  firmada_en: string;
}

export interface Orden extends OrdenHospitalizacion {
  estancia: Estancia | null;
  alta: AltaHospitalizacion | null;
}

export interface OrdenIn {
  id_paciente: number;
  codigo_cie10: string;
  motivo: string;
  indicaciones: string;
}

export interface OrdenEmitida extends Orden, Mensaje {
  integracion: EnvioIntegracion;
}

export interface EstanciaHonorarios {
  id_estancia: number;
  id_medico: number;
  id_paciente: number;
  ingreso: string;
  egreso: string | null;
  dias: number;
  monto_ciclo: number;
  ciclos: number;
  importe: number;
  monto_dia: number;
  cargo_cama: number;
  paciente: string;
  en_curso: boolean;
}

export interface Honorarios {
  desde: string;
  hasta: string;
  estancias: EstanciaHonorarios[];
  total: number;
  total_cama: number;
}

// ---------------------------------------------------------------- académico

export type Grado = 'R1' | 'R2' | 'R3' | 'R4';

export interface ResidenteBase {
  id_residente: number;
  id_usuario: number;
  matricula: string;
  nombres: string;
  primer_apellido: string;
  segundo_apellido: string | null;
  grado: Grado;
  id_especialidad: number;
  fecha_ingreso: string;
  fecha_baja: string | null;
}

export interface Vinculacion {
  id_vinculacion: number;
  id_residente: number;
  id_docente: number;
  actividad: string;
  inicio: string;
  fin: string | null;
}

export interface Residente extends ResidenteBase {
  nombre: string;
  vinculacion: Vinculacion | null;
}

export interface NuevoResidente {
  correo: string;
  contrasena: string;
  matricula: string;
  nombres: string;
  primer_apellido: string;
  segundo_apellido?: string | null;
  grado: Grado;
  id_especialidad: number;
  fecha_ingreso: string;
  actividad: string;
}

export interface CambioResidente {
  nombres?: string;
  primer_apellido?: string;
  segundo_apellido?: string | null;
  grado?: Grado;
}

export interface Evaluacion {
  id_evaluacion: number;
  id_vinculacion: number;
  calificacion: number;
  comentarios: string;
  evaluada_en: string;
}

export interface EvaluacionHistorial extends Evaluacion {
  actividad: string;
  docente: string;
}

export interface Evaluaciones {
  evaluaciones: EvaluacionHistorial[];
  promedio: number | null;
}

export interface EvaluacionIn {
  id_residente: number;
  calificacion: number;
  comentarios: string;
}
