import { HttpErrorResponse } from '@angular/common/http';

/**
 * Error devuelto por la API. El backend responde `{codigo, mensaje, detalle?}`, con los códigos ERR-xx del
 * documento de requerimientos; el mensaje ya está redactado para el usuario y se muestra tal cual.
 */
export class ApiError extends Error {
  constructor(
    message: string,
    /** ERR-xx, NO_ENCONTRADO, ERROR (500) o RED (sin respuesta del servidor). */
    readonly codigo: string,
    readonly status: number,
    readonly detalle?: unknown,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

interface CuerpoError {
  codigo?: unknown;
  mensaje?: unknown;
  detalle?: unknown;
}

/** Convierte la respuesta HTTP fallida en ApiError. */
export function aApiError(e: HttpErrorResponse): ApiError {
  if (e.status === 0) {
    return new ApiError(
      'No hay conexión con el servidor del módulo. Verifica que el backend esté en ejecución.',
      'RED',
      0,
    );
  }
  const cuerpo: CuerpoError = e.error && typeof e.error === 'object' ? e.error : {};
  const codigo = typeof cuerpo.codigo === 'string' ? cuerpo.codigo : 'ERROR';
  const base =
    typeof cuerpo.mensaje === 'string' && cuerpo.mensaje
      ? cuerpo.mensaje
      : `El servidor respondió con un error (${e.status}).`;
  const campos = camposConError(cuerpo.detalle);
  const mensaje = campos.length ? `${base} Revisa: ${campos.join(', ')}.` : base;
  return new ApiError(mensaje, codigo, e.status, cuerpo.detalle);
}

/** Campos señalados por la validación del backend (detalle de marshmallow: {json: {campo: [...]}}). */
function camposConError(detalle: unknown): string[] {
  if (!detalle || typeof detalle !== 'object') return [];
  const campos: string[] = [];
  for (const ubicacion of Object.values(detalle as Record<string, unknown>)) {
    if (ubicacion && typeof ubicacion === 'object' && !Array.isArray(ubicacion)) {
      campos.push(...Object.keys(ubicacion).map((c) => c.replaceAll('_', ' ')));
    }
  }
  return campos;
}

export function mensajeDeError(error: unknown): string {
  return error instanceof ApiError
    ? error.message
    : 'Ocurrió un error inesperado. Intenta de nuevo en unos momentos.';
}

/** Código ERR-xx del error, o cadena vacía si no es un error de la API. */
export function codigoDeError(error: unknown): string {
  return error instanceof ApiError ? error.codigo : '';
}
