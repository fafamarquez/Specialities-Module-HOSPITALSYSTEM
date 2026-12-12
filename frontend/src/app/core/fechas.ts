// Utilidades de fechas. Trabajan con la hora local y con las cadenas ISO sin zona que usa el backend:
// 'yyyy-mm-dd' o 'yyyy-mm-ddTHH:mm:ss' (también aceptan 'yyyy-mm-dd HH:mm').

const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const MESES_LARGOS = [
  'enero',
  'febrero',
  'marzo',
  'abril',
  'mayo',
  'junio',
  'julio',
  'agosto',
  'septiembre',
  'octubre',
  'noviembre',
  'diciembre',
];
const DIAS = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
const DIAS_CORTOS = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb'];

const pad = (n: number) => String(n).padStart(2, '0');

export function parseFecha(iso: string): Date {
  const [d, t] = iso.split(/[T ]/);
  const [y, m, day] = d.split('-').map(Number);
  const [hh, mm] = (t ?? '00:00').split(':').map(Number);
  return new Date(y, m - 1, day, hh, mm);
}

export function toIso(d: Date): string {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

/** Fecha y hora local en el formato que espera el backend: 'yyyy-mm-ddTHH:mm:ss' (sin zona). */
export function isoLocal(d: Date): string {
  return `${toIso(d)}T${pad(d.getHours())}:${pad(d.getMinutes())}:00`;
}

/** Valor de un campo datetime-local ('yyyy-mm-ddTHH:mm') en el formato del backend. */
export function desdeCampoFechaHora(valor: string): string {
  return valor.length === 16 ? `${valor}:00` : valor;
}

/** 'HH:mm' de una fecha y hora ISO. */
export function horaDe(iso: string): string {
  return iso.slice(11, 16);
}

/** 'yyyy-mm-dd' de una fecha y hora ISO. */
export function fechaDe(iso: string): string {
  return iso.slice(0, 10);
}

export function hoyIso(): string {
  return toIso(new Date());
}

export function sumarDias(iso: string, dias: number): string {
  const d = parseFecha(iso.slice(0, 10));
  d.setDate(d.getDate() + dias);
  return toIso(d);
}

export function diasEntre(desdeIso: string, hastaIso: string): number {
  const a = parseFecha(desdeIso.slice(0, 10));
  const b = parseFecha(hastaIso.slice(0, 10));
  return Math.round((b.getTime() - a.getTime()) / 86400000);
}

export function esFinDeSemana(iso: string): boolean {
  const dia = parseFecha(iso.slice(0, 10)).getDay();
  return dia === 0 || dia === 6;
}

/** Desplaza `dias` días hábiles (lunes a viernes). Con 0 devuelve la misma fecha o el siguiente día hábil. */
export function sumarDiasHabiles(iso: string, dias: number): string {
  let fecha = iso.slice(0, 10);
  while (esFinDeSemana(fecha)) fecha = sumarDias(fecha, dias < 0 ? -1 : 1);
  const paso = dias < 0 ? -1 : 1;
  let restantes = Math.abs(dias);
  while (restantes > 0) {
    fecha = sumarDias(fecha, paso);
    if (!esFinDeSemana(fecha)) restantes--;
  }
  return fecha;
}

/** Lunes de la semana a la que pertenece la fecha. */
export function lunesDeSemana(iso: string): string {
  const dia = parseFecha(iso.slice(0, 10)).getDay();
  return sumarDias(iso, dia === 0 ? -6 : 1 - dia);
}

/** Índice del día de la semana con lunes = 0 ... domingo = 6. */
export function indiceDiaSemana(iso: string): number {
  const dia = parseFecha(iso.slice(0, 10)).getDay();
  return dia === 0 ? 6 : dia - 1;
}

export function fechaCorta(iso: string): string {
  const d = parseFecha(iso);
  return `${d.getDate()} ${MESES[d.getMonth()]} ${d.getFullYear()}`;
}

export function fechaLarga(iso: string): string {
  const d = parseFecha(iso);
  return `${DIAS[d.getDay()]} ${d.getDate()} de ${MESES_LARGOS[d.getMonth()]}`;
}

export function fechaDiaMes(iso: string): { dia: number; mes: string } {
  const d = parseFecha(iso);
  return { dia: d.getDate(), mes: MESES[d.getMonth()] };
}

export function diaCorto(iso: string): string {
  return DIAS_CORTOS[parseFecha(iso).getDay()];
}

export function fechaHora(valor: Date | string): string {
  const d = typeof valor === 'string' ? parseFecha(valor) : valor;
  return `${DIAS[d.getDay()]} ${d.getDate()} ${MESES[d.getMonth()]} ${d.getFullYear()}, ${pad(d.getHours())}:${pad(d.getMinutes())} h`;
}

export function capitalizar(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function minutos(hhmm: string): number {
  const [h, m] = hhmm.split(':').map(Number);
  return h * 60 + m;
}

export function hhmm(totalMinutos: number): string {
  return `${pad(Math.floor(totalMinutos / 60))}:${pad(totalMinutos % 60)}`;
}

export function horaActual(): string {
  const d = new Date();
  return hhmm(d.getHours() * 60 + d.getMinutes());
}

export function mxn(n: number): string {
  return n.toLocaleString('es-MX', {
    style: 'currency',
    currency: 'MXN',
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  });
}

export function saludo(): string {
  const h = new Date().getHours();
  return h < 12 ? 'Buenos días' : h < 19 ? 'Buenas tardes' : 'Buenas noches';
}
