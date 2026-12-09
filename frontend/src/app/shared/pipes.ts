import { Pipe, PipeTransform } from '@angular/core';
import { capitalizar, fechaCorta, fechaHora, fechaLarga, horaDe, mxn } from '../core/fechas';
import { iniciales } from '../core/reglas';

/** Fecha legible a partir de 'yyyy-mm-dd' o 'yyyy-mm-ddTHH:mm:ss'. */
@Pipe({ name: 'fecha' })
export class FechaPipe implements PipeTransform {
  transform(
    v: string | null | undefined,
    formato: 'corta' | 'larga' | 'hora' | 'soloHora' = 'corta',
  ): string {
    if (!v) return '-';
    if (formato === 'larga') return fechaLarga(v);
    if (formato === 'hora') return fechaHora(v);
    if (formato === 'soloHora') return horaDe(v);
    return fechaCorta(v);
  }
}

@Pipe({ name: 'mxn' })
export class MxnPipe implements PipeTransform {
  transform(v: number | null | undefined): string {
    return v === null || v === undefined ? '-' : mxn(v);
  }
}

@Pipe({ name: 'iniciales' })
export class InicialesPipe implements PipeTransform {
  transform(nombre: string): string {
    return iniciales(nombre);
  }
}

/** Valores del backend cuya forma legible no sale de quitar los guiones bajos. */
const ETIQUETAS: Record<string, string> = {
  NO_ASISTIO: 'No asistió',
  PRIMERA_VEZ: 'Primera vez',
  EN_ATENCION: 'En atención',
  ALTA_PENDIENTE: 'Alta pendiente',
  EN_CURSO: 'En curso',
  CLINICA: 'Clínica',
  QUIRURGICA: 'Quirúrgica',
  RECEPCION: 'Recepción',
  ADMINISTRADOR: 'Administración',
};

/** Texto legible de un valor de catálogo del backend ('NO_ASISTIO' → 'No asistió'). */
export function etiqueta(valor: string | null | undefined): string {
  if (!valor) return '-';
  return ETIQUETAS[valor] ?? capitalizar(valor.toLowerCase().replaceAll('_', ' '));
}

@Pipe({ name: 'etiqueta' })
export class EtiquetaPipe implements PipeTransform {
  transform(v: string | null | undefined): string {
    return etiqueta(v);
  }
}

const CLASE_ESTADO: Record<string, string> = {
  // citas
  PROGRAMADA: 'primary',
  REASIGNADA: 'warn',
  REPROGRAMADA: 'warn',
  ATENDIDA: 'ok',
  CANCELADA: 'danger',
  NO_ASISTIO: 'danger',
  PRIMERA_VEZ: 'violet',
  SEGUIMIENTO: 'primary',
  // interconsultas
  NUEVA: 'danger',
  EN_ATENCION: 'info',
  VALORADA: 'info',
  ALTA_PENDIENTE: 'warn',
  CERRADA: 'ok',
  // cirugías y participaciones
  SOLICITADA: 'warn',
  EN_CURSO: 'info',
  REALIZADA: 'ok',
  ACEPTADA: 'ok',
  RECHAZADA: 'danger',
  // órdenes de hospitalización
  EMITIDA: 'primary',
  // textos propios del frontend
  Activo: 'ok',
  Activa: 'ok',
  Vigente: 'ok',
  Firmada: 'ok',
  Internado: 'info',
  Inactivo: 'plain',
  Inactiva: 'plain',
  Vencida: 'plain',
  Borrador: 'plain',
};

/** Clase de insignia según el estado de cualquier entidad del dominio. */
@Pipe({ name: 'estado' })
export class EstadoPipe implements PipeTransform {
  transform(v: string | null | undefined): string {
    return 'badge ' + (CLASE_ESTADO[v ?? ''] ?? 'plain');
  }
}

export const SHARED_PIPES = [FechaPipe, MxnPipe, InicialesPipe, EtiquetaPipe, EstadoPipe];
