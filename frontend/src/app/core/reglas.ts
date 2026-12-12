import { capitalizar } from './fechas';

// Reglas de negocio que el frontend necesita para validar en línea o explicar en pantalla. El backend
// vuelve a validar todo y es la fuente de verdad (rangos, vigencias, bloques disponibles…).

/** RNF-3: la sesión se cierra tras 15 minutos sin actividad. */
export const MINUTOS_INACTIVIDAD_SESION = 15;

/** RN-01: el pase de referencia de Medicina General vence a los 15 días naturales de su emisión. */
export const DIAS_VIGENCIA_REFERENCIA = 15;

/** RN-15: bloques de consulta de 30 minutos, de lunes a viernes, en dos horarios. */
export const MINUTOS_BLOQUE = 30;
export const HORARIOS_CONSULTA: readonly { inicio: string; fin: string }[] = [
  { inicio: '09:00', fin: '14:00' },
  { inicio: '15:00', fin: '20:00' },
];

/** RN-09: el quirófano se asigna dentro de la jornada o hasta 2 h antes o después. */
export const HORAS_VENTANA_QUIROFANO = 2;

/** RN-07: los controlados vencen a las 72 horas hábiles de la emisión. */
export const HORAS_VIGENCIA_CONTROLADA = 72;

/** RN-04: tarifa de consulta por especialidad. */
export const TARIFA_CONSULTA_MIN = 1200;
export const TARIFA_CONSULTA_MAX = 2000;

export function tarifaConsultaValida(tarifa: number): boolean {
  return Number.isFinite(tarifa) && tarifa >= TARIFA_CONSULTA_MIN && tarifa <= TARIFA_CONSULTA_MAX;
}

/** Duración estimada de un procedimiento quirúrgico, en minutos. */
export const DURACION_PROCEDIMIENTO_MIN = 15;
export const DURACION_PROCEDIMIENTO_MAX = 720;

/** RN-12: solo R3 y R4 pueden solicitar participación en cirugía. */
export const GRADOS = ['R1', 'R2', 'R3', 'R4'] as const;
export const GRADOS_CON_CIRUGIA: readonly string[] = ['R3', 'R4'];

/** RN-17: calificación de 0 a 10 con dos decimales y comentario obligatorio. */
export const CALIFICACION_MIN = 0;
export const CALIFICACION_MAX = 10;

export function calificacionValida(valor: number | null): boolean {
  return (
    valor !== null &&
    Number.isFinite(valor) &&
    valor >= CALIFICACION_MIN &&
    valor <= CALIFICACION_MAX &&
    Math.round(valor * 100) === valor * 100
  );
}

/** Formatos que valida el backend. */
export const PATRONES = {
  curp: /^[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d$/,
  cedula: /^\d{7,12}$/,
  telefono: /^\d{10,15}$/,
  correo: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
} as const;

/** Longitud mínima de la contraseña de una cuenta nueva. */
export const MIN_CONTRASENA = 8;

/** Iniciales para avatares: nombre de pila y primer apellido, sin títulos. */
export function iniciales(nombre: string): string {
  const partes = nombre
    .replace(/^(Dra?|Ing|Lic)\.\s*/i, '')
    .split(/\s+/)
    .filter(Boolean);
  if (partes.length >= 4) return (partes[0][0] + partes[2][0]).toUpperCase();
  if (partes.length >= 2) return (partes[0][0] + partes[1][0]).toUpperCase();
  return capitalizar(partes[0] ?? '')
    .slice(0, 2)
    .toUpperCase();
}

/** Nombre completo a partir de los campos separados que guarda el backend. */
export function nombreCompleto(p: {
  nombres: string;
  primer_apellido: string;
  segundo_apellido?: string | null;
}): string {
  return [p.nombres, p.primer_apellido, p.segundo_apellido].filter(Boolean).join(' ');
}

export function primerNombre(nombre: string): string {
  return nombre.replace(/^(Dra?|Ing|Lic)\.\s*/i, '').split(/\s+/)[0] ?? nombre;
}
