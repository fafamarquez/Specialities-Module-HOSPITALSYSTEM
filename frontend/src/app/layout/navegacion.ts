import { Rol } from '../core/models';

/** Pendientes que se muestran como insignia en el menú del especialista. */
export interface Contadores {
  interconsultas: number;
  residentesPendientes: number;
}

export interface ElementoNav {
  ruta: string;
  etiqueta: string;
  icono: string;
  /** Contador que se muestra como insignia junto al elemento. */
  contador?: keyof Contadores;
}

export interface GrupoNav {
  seccion: string;
  elementos: ElementoNav[];
}

/** Menú lateral de cada rol (RNF-1: cada actor ve solo sus funciones). */
export const NAVEGACION: Record<Rol, GrupoNav[]> = {
  especialista: [
    {
      seccion: 'Atención',
      elementos: [
        { ruta: '/especialista/panel', etiqueta: 'Panel', icono: 'layout-dashboard' },
        { ruta: '/especialista/pacientes', etiqueta: 'Mis pacientes', icono: 'users' },
        { ruta: '/especialista/agenda', etiqueta: 'Agenda y citas', icono: 'calendar-days' },
        {
          ruta: '/especialista/interconsultas',
          etiqueta: 'Interconsultas',
          icono: 'siren',
          contador: 'interconsultas',
        },
      ],
    },
    {
      seccion: 'Órdenes',
      elementos: [
        { ruta: '/especialista/receta', etiqueta: 'Receta electrónica', icono: 'pill' },
        { ruta: '/especialista/hospitalizacion', etiqueta: 'Hospitalización', icono: 'bed-double' },
      ],
    },
    {
      seccion: 'Quirófano',
      elementos: [
        {
          ruta: '/especialista/quirofano',
          etiqueta: 'Solicitar quirófano',
          icono: 'calendar-clock',
        },
        {
          ruta: '/especialista/cirugias',
          etiqueta: 'Mis cirugías',
          icono: 'scissors',
          contador: 'residentesPendientes',
        },
      ],
    },
  ],
  docente: [
    {
      seccion: 'Docencia',
      elementos: [
        { ruta: '/docente/residentes', etiqueta: 'Residentes', icono: 'users' },
        { ruta: '/docente/evaluar', etiqueta: 'Evaluar residente', icono: 'clipboard-check' },
      ],
    },
  ],
  residente: [
    {
      seccion: 'Formación',
      elementos: [
        { ruta: '/residente/expedientes', etiqueta: 'Expedientes', icono: 'folder-open' },
        { ruta: '/residente/cirugias', etiqueta: 'Cirugías programadas', icono: 'scissors' },
        { ruta: '/residente/evaluacion', etiqueta: 'Mis evaluaciones', icono: 'award' },
      ],
    },
  ],
  paciente: [
    {
      seccion: 'Mi atención',
      elementos: [{ ruta: '/paciente/citas', etiqueta: 'Mis citas', icono: 'calendar-days' }],
    },
  ],
  recepcion: [
    {
      seccion: 'Consulta externa',
      elementos: [
        { ruta: '/recepcion/primera-vez', etiqueta: 'Cita de primera vez', icono: 'calendar-plus' },
      ],
    },
  ],
  admin: [
    {
      seccion: 'Catálogos',
      elementos: [
        { ruta: '/admin/especialidades', etiqueta: 'Especialidades y tarifas', icono: 'layers' },
        {
          ruta: '/admin/tarifas-quirurgicas',
          etiqueta: 'Procedimientos y tarifas',
          icono: 'receipt',
        },
      ],
    },
    {
      seccion: 'Personal',
      elementos: [
        { ruta: '/admin/medicos', etiqueta: 'Médicos', icono: 'user-cog' },
        { ruta: '/admin/disponibilidad', etiqueta: 'Disponibilidad', icono: 'clock' },
      ],
    },
  ],
};
