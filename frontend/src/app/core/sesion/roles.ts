import { Rol } from '../models';

/** Etiqueta y pantalla de inicio de cada rol. */
export const ROLES: Record<Rol, { etiqueta: string; inicio: string }> = {
  especialista: { etiqueta: 'Médico Especialista', inicio: '/especialista/panel' },
  docente: { etiqueta: 'Médico Docente', inicio: '/docente/residentes' },
  residente: { etiqueta: 'Médico Residente', inicio: '/residente/expedientes' },
  paciente: { etiqueta: 'Paciente', inicio: '/paciente/citas' },
  recepcion: { etiqueta: 'Recepción', inicio: '/recepcion/primera-vez' },
  admin: { etiqueta: 'Administrador', inicio: '/admin/especialidades' },
};
