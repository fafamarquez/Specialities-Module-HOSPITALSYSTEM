import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { AdminApi } from '../../core/api';
import { hoyIso } from '../../core/fechas';
import { Catalogos, Especialidad, Medico } from '../../core/models';
import { recurso } from '../../core/recurso';
import { MIN_CONTRASENA, PATRONES } from '../../core/reglas';
import { ToastService } from '../../core/toast.service';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

type Campo =
  | 'correo'
  | 'contrasena'
  | 'cedula'
  | 'nombres'
  | 'apellido'
  | 'especialidad'
  | 'jornada'
  | 'institucion'
  | 'domicilio'
  | 'telefono'
  | 'contratacion';

interface Formulario {
  correo: string;
  contrasena: string;
  cedula: string;
  nombres: string;
  primer_apellido: string;
  segundo_apellido: string;
  id_especialidad: number;
  id_jornada: number;
  institucion_egreso: string;
  domicilio: string;
  telefono: string;
  es_docente: boolean;
  fecha_contratacion: string;
}

/** Campos que solo se capturan al dar de alta (no se modifican después). */
const SOLO_ALTA: readonly Campo[] = ['correo', 'contrasena', 'cedula', 'especialidad', 'contratacion'];

/** Médicos especialistas: alta, edición (incluido el cambio de jornada) y baja lógica (CU-19). */
@Component({
  selector: 'app-medicos',
  imports: [FormsModule, RouterLink, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './medicos.html',
  host: { '(document:keydown.escape)': 'cerrarDialogos()' },
})
export class MedicosAdmin {
  private readonly toast = inject(ToastService);
  private readonly api = inject(AdminApi);

  protected readonly hoy = hoyIso();
  protected readonly minContrasena = MIN_CONTRASENA;

  protected readonly medicos = recurso({
    cargar: () => this.api.medicos({ activos: false }),
    inicial: [] as Medico[],
    tituloError: 'No se pudo cargar la lista de médicos',
  });
  protected readonly especialidades = recurso({
    cargar: () => this.api.especialidades(),
    inicial: [] as Especialidad[],
  });
  protected readonly catalogos = recurso({
    cargar: () => this.api.catalogos(),
    inicial: { jornadas: [], tipos_ausencia: [], quirofanos: [] } as Catalogos,
  });

  protected readonly q = signal('');
  protected readonly esp = signal(0);
  protected readonly verBajas = signal(false);
  protected readonly filtrados = computed(() => {
    const q = this.q().trim().toLowerCase();
    return this.medicos
      .value()
      .filter(
        (m) =>
          (this.verBajas() || m.activo) &&
          (!this.esp() || m.id_especialidad === this.esp()) &&
          (m.nombre.toLowerCase().includes(q) || m.cedula_profesional.includes(q)),
      );
  });

  protected horario(m: Medico): string {
    const j = this.catalogos.value().jornadas.find((x) => x.id_jornada === m.id_jornada);
    return j ? `${j.hora_entrada.slice(0, 5)}-${j.hora_salida.slice(0, 5)}` : '';
  }

  // ---------- alta y edición ----------
  protected readonly dialogo = signal<'nuevo' | Medico | null>(null);
  protected f: Formulario = this.vacio();
  protected readonly intento = signal(false);
  protected readonly guardando = signal(false);

  private vacio(): Formulario {
    return {
      correo: '',
      contrasena: '',
      cedula: '',
      nombres: '',
      primer_apellido: '',
      segundo_apellido: '',
      id_especialidad: 0,
      id_jornada: 0,
      institucion_egreso: '',
      domicilio: '',
      telefono: '',
      es_docente: false,
      fecha_contratacion: hoyIso(),
    };
  }

  protected abrir(destino: 'nuevo' | Medico) {
    this.f = this.vacio();
    if (destino !== 'nuevo') {
      this.f = {
        ...this.f,
        correo: destino.correo,
        cedula: destino.cedula_profesional,
        nombres: destino.nombres,
        primer_apellido: destino.primer_apellido,
        segundo_apellido: destino.segundo_apellido ?? '',
        id_especialidad: destino.id_especialidad,
        id_jornada: destino.id_jornada,
        institucion_egreso: destino.institucion_egreso,
        domicilio: destino.domicilio,
        telefono: destino.telefono,
        es_docente: destino.es_docente,
        fecha_contratacion: destino.fecha_contratacion,
      };
    }
    this.intento.set(false);
    this.dialogo.set(destino);
  }

  protected invalido(campo: Campo): boolean {
    if (!this.intento()) return false;
    if (this.dialogo() !== 'nuevo' && SOLO_ALTA.includes(campo)) return false;
    const f = this.f;
    switch (campo) {
      case 'correo':
        return !PATRONES.correo.test(f.correo.trim());
      case 'contrasena':
        return f.contrasena.length < MIN_CONTRASENA;
      case 'cedula':
        return !PATRONES.cedula.test(f.cedula.trim());
      case 'nombres':
        return !f.nombres.trim();
      case 'apellido':
        return !f.primer_apellido.trim();
      case 'especialidad':
        return !f.id_especialidad;
      case 'jornada':
        return !f.id_jornada;
      case 'institucion':
        return !f.institucion_egreso.trim();
      case 'domicilio':
        return !f.domicilio.trim();
      case 'telefono':
        return !PATRONES.telefono.test(f.telefono.trim());
      case 'contratacion':
        return !f.fecha_contratacion;
    }
  }

  protected guardar() {
    const destino = this.dialogo();
    if (!destino) return;
    this.intento.set(true);
    const campos: Campo[] = [
      'correo',
      'contrasena',
      'cedula',
      'nombres',
      'apellido',
      'especialidad',
      'jornada',
      'institucion',
      'domicilio',
      'telefono',
      'contratacion',
    ];
    if (campos.some((c) => this.invalido(c))) {
      this.toast.show('danger', 'Revisa los campos marcados', 'Completa los datos obligatorios del médico.');
      return;
    }
    const f = this.f;
    const comunes = {
      nombres: f.nombres.trim(),
      primer_apellido: f.primer_apellido.trim(),
      segundo_apellido: f.segundo_apellido.trim() || null,
      institucion_egreso: f.institucion_egreso.trim(),
      domicilio: f.domicilio.trim(),
      telefono: f.telefono.trim(),
      es_docente: f.es_docente,
      id_jornada: f.id_jornada,
    };
    const nuevo = destino === 'nuevo';
    const peticion = nuevo
      ? this.api.crearMedico({
          ...comunes,
          correo: f.correo.trim(),
          contrasena: f.contrasena,
          cedula_profesional: f.cedula.trim(),
          id_especialidad: f.id_especialidad,
          fecha_contratacion: f.fecha_contratacion,
        })
      : this.api.cambiarMedico(destino.id_medico, comunes);
    this.guardando.set(true);
    peticion.subscribe({
      next: (m) => {
        this.guardando.set(false);
        this.dialogo.set(null);
        this.toast.show('ok', nuevo ? 'Médico registrado' : 'Datos actualizados', `${m.nombre} · ${m.especialidad}`);
        this.medicos.reload();
      },
      error: (e: unknown) => {
        this.guardando.set(false);
        this.toast.error(e, 'No se pudieron guardar los datos');
      },
    });
  }

  // ---------- baja ----------
  protected readonly baja = signal<Medico | null>(null);

  protected confirmarBaja() {
    const m = this.baja();
    if (!m) return;
    this.guardando.set(true);
    this.api.bajaMedico(m.id_medico).subscribe({
      next: (r) => {
        this.guardando.set(false);
        this.baja.set(null);
        this.toast.show('ok', `${m.nombre} dado de baja`, r.mensaje);
        this.medicos.reload();
      },
      error: (e: unknown) => {
        this.guardando.set(false);
        this.toast.error(e, 'No se pudo dar de baja al médico');
      },
    });
  }

  protected cerrarDialogos() {
    if (this.guardando()) return;
    this.dialogo.set(null);
    this.baja.set(null);
  }
}
