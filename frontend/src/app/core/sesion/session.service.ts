import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { AuthApi } from '../api/auth.api';
import { MedicoBase, Paciente, ResidenteBase, Rol, RolApi, Sesion, Yo } from '../models';
import { MINUTOS_INACTIVIDAD_SESION, nombreCompleto } from '../reglas';
import { ROLES } from './roles';

const CLAVE_ALMACEN = 'medesp.sesion';
const EVENTOS_ACTIVIDAD = ['pointerdown', 'pointermove', 'keydown', 'wheel', 'touchstart'] as const;
/** Evita reprogramar el temporizador en cada movimiento del puntero. */
const INTERVALO_REGISTRO_MS = 15_000;
const LIMITE_INACTIVIDAD_MS = MINUTOS_INACTIVIDAD_SESION * 60_000;
/** El JWT del backend dura 15 minutos: con actividad, se renueva cuando le quedan menos de 5. */
const MARGEN_RENOVACION_MS = 5 * 60_000;

export type MotivoCierre = 'inactividad' | 'expirada';

interface SesionAlmacenada extends Sesion {
  ultimaActividad: number;
}

/** Vencimiento del JWT en milisegundos (0 si no se puede leer). */
function vencimientoToken(token: string): number {
  try {
    const carga = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    const exp = (JSON.parse(atob(carga)) as { exp?: number }).exp;
    return typeof exp === 'number' ? exp * 1000 : 0;
  } catch {
    return 0;
  }
}

/** Arma la sesión del frontend con el token y la respuesta de /auth/yo. */
export function crearSesion(token: string, yo: Yo): Sesion {
  const base = {
    token,
    rol: yo.rol,
    correo: yo.usuario.correo,
    id_usuario: yo.usuario.id_usuario,
  };
  const rol: RolApi = yo.rol;
  if ((rol === 'ESPECIALISTA' || rol === 'DOCENTE') && yo.perfil) {
    const m = yo.perfil as MedicoBase;
    const roles: Rol[] = m.es_docente ? ['especialista', 'docente'] : ['especialista'];
    return {
      ...base,
      roles,
      nombre: nombreCompleto(m),
      detalle: m.es_docente ? 'Médico especialista · Docente' : 'Médico especialista',
      id_medico: m.id_medico,
      id_especialidad: m.id_especialidad,
      es_docente: m.es_docente,
    };
  }
  if (rol === 'RESIDENTE' && yo.perfil) {
    const r = yo.perfil as ResidenteBase;
    return {
      ...base,
      roles: ['residente'],
      nombre: nombreCompleto(r),
      detalle: `Médico residente ${r.grado} · ${r.matricula}`,
      id_residente: r.id_residente,
      id_especialidad: r.id_especialidad,
      grado: r.grado,
    };
  }
  if (rol === 'PACIENTE' && yo.perfil) {
    const p = yo.perfil as Paciente;
    return {
      ...base,
      roles: ['paciente'],
      nombre: nombreCompleto(p),
      detalle: `Paciente · ${p.curp}`,
      id_paciente: p.id_paciente,
    };
  }
  const roles: Rol[] = rol === 'RECEPCION' ? ['recepcion'] : rol === 'ADMINISTRADOR' ? ['admin'] : [];
  return {
    ...base,
    roles,
    nombre: yo.usuario.correo.split('@')[0],
    detalle: roles[0] ? ROLES[roles[0]].etiqueta : rol,
  };
}

/**
 * Sesión del usuario autenticado con el JWT del backend. Se conserva en sessionStorage (se pierde al
 * cerrar la pestaña), se cierra sola tras 15 minutos sin actividad (RNF-3) y renueva el token mientras
 * haya actividad (POST /auth/refresh).
 */
@Injectable({ providedIn: 'root' })
export class SessionService {
  private readonly router = inject(Router);
  private readonly authApi = inject(AuthApi);
  private ultimaActividad = 0;
  private temporizador: ReturnType<typeof setTimeout> | undefined;
  private renovando = false;
  private readonly actual = signal<Sesion | null>(this.restaurar());

  readonly sesion = this.actual.asReadonly();
  readonly autenticado = computed(() => this.actual() !== null);
  readonly roles = computed<Rol[]>(() => this.actual()?.roles ?? []);

  constructor() {
    if (typeof document !== 'undefined') {
      const registrar = () => this.registrarActividad();
      for (const evento of EVENTOS_ACTIVIDAD) {
        document.addEventListener(evento, registrar, { passive: true });
      }
    }
    if (this.actual()) this.programarCierre();
  }

  token(): string | null {
    return this.actual()?.token ?? null;
  }

  iniciar(sesion: Sesion) {
    this.ultimaActividad = Date.now();
    this.actual.set(sesion);
    this.guardar();
    this.programarCierre();
  }

  cerrar(motivo?: MotivoCierre) {
    clearTimeout(this.temporizador);
    this.actual.set(null);
    sessionStorage.removeItem(CLAVE_ALMACEN);
    this.router.navigate(['/login'], motivo ? { queryParams: { motivo } } : undefined);
  }

  tieneRol(rol: Rol): boolean {
    return this.roles().includes(rol);
  }

  /** Pantalla de inicio según el primer rol del usuario. */
  inicio(): string {
    const rol = this.roles()[0];
    return rol ? ROLES[rol].inicio : '/login';
  }

  private registrarActividad() {
    const sesion = this.actual();
    if (!sesion) return;
    const ahora = Date.now();
    if (ahora - this.ultimaActividad < INTERVALO_REGISTRO_MS) return;
    this.ultimaActividad = ahora;
    this.guardar();
    this.programarCierre();
    if (vencimientoToken(sesion.token) - ahora < MARGEN_RENOVACION_MS) this.renovar();
  }

  private renovar() {
    if (this.renovando) return;
    this.renovando = true;
    this.authApi.refresh().subscribe({
      next: ({ token }) => {
        this.renovando = false;
        const sesion = this.actual();
        if (!sesion) return;
        this.actual.set({ ...sesion, token });
        this.guardar();
      },
      // Si el token ya venció, el interceptor cierra la sesión con el aviso correspondiente.
      error: () => (this.renovando = false),
    });
  }

  private programarCierre() {
    clearTimeout(this.temporizador);
    const restante = Math.max(0, this.ultimaActividad + LIMITE_INACTIVIDAD_MS - Date.now());
    this.temporizador = setTimeout(() => this.cerrar('inactividad'), restante);
  }

  private guardar() {
    const sesion = this.actual();
    if (!sesion) return;
    const almacenada: SesionAlmacenada = { ...sesion, ultimaActividad: this.ultimaActividad };
    sessionStorage.setItem(CLAVE_ALMACEN, JSON.stringify(almacenada));
  }

  private restaurar(): Sesion | null {
    try {
      const texto = sessionStorage.getItem(CLAVE_ALMACEN);
      if (!texto) return null;
      const { ultimaActividad, ...sesion } = JSON.parse(texto) as SesionAlmacenada;
      const ahora = Date.now();
      if (ahora - ultimaActividad > LIMITE_INACTIVIDAD_MS || vencimientoToken(sesion.token) <= ahora) {
        sessionStorage.removeItem(CLAVE_ALMACEN);
        return null;
      }
      this.ultimaActividad = ultimaActividad;
      return sesion;
    } catch {
      return null;
    }
  }
}
