import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { of } from 'rxjs';
import { AcademicoApi, AdminApi, ExpedienteApi } from '../../core/api';
import { hoyIso } from '../../core/fechas';
import {
  Especialidad,
  Expediente,
  Grado,
  NuevoResidente,
  PacienteResumen,
  Residente,
  Vinculacion,
} from '../../core/models';
import { recurso } from '../../core/recurso';
import { GRADOS, GRADOS_CON_CIRUGIA, MIN_CONTRASENA, PATRONES } from '../../core/reglas';
import { SessionService } from '../../core/sesion/session.service';
import { ToastService } from '../../core/toast.service';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

type Filtro = 'Todos' | Grado;

/** Residente con todas sus actividades vigentes con el docente (el backend lo lista una vez por vinculación). */
interface FilaResidente extends Residente {
  actividades: Vinculacion[];
}

interface DatosEdicion {
  nombres: string;
  primer_apellido: string;
  segundo_apellido: string;
  grado: Grado;
}

type CampoNuevo = 'correo' | 'contrasena' | 'matricula' | 'nombres' | 'apellido' | 'especialidad' | 'ingreso' | 'actividad';

/** Residentes del docente: alta, edición, vinculación a actividades y consultas, y baja (CU-11). */
@Component({
  selector: 'app-residentes-docente',
  imports: [RouterLink, FormsModule, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './residentes.html',
  host: { '(document:keydown.escape)': 'cerrarDialogos()' },
})
export class ResidentesDocente {
  private readonly toast = inject(ToastService);
  private readonly api = inject(AcademicoApi);
  private readonly adminApi = inject(AdminApi);
  private readonly expedienteApi = inject(ExpedienteApi);
  private readonly sesion = inject(SessionService).sesion;

  protected readonly hoy = hoyIso();
  protected readonly grados = GRADOS;
  protected readonly filtros: readonly Filtro[] = ['Todos', ...GRADOS];
  protected readonly minContrasena = MIN_CONTRASENA;

  protected readonly residentes = recurso({
    cargar: () => this.api.misResidentes(),
    inicial: [] as Residente[],
    tituloError: 'No se pudieron cargar los residentes',
  });
  protected readonly especialidades = recurso({
    cargar: () => this.adminApi.especialidades(),
    inicial: [] as Especialidad[],
  });
  protected readonly filas = computed(() => {
    const mapa = new Map<number, FilaResidente>();
    for (const r of this.residentes.value()) {
      const v = r.vinculacion ? [r.vinculacion] : [];
      const actual = mapa.get(r.id_residente);
      if (actual) actual.actividades.push(...v);
      else mapa.set(r.id_residente, { ...r, actividades: v });
    }
    return [...mapa.values()];
  });
  protected readonly grado = signal<Filtro>('Todos');
  protected readonly filtrados = computed(() =>
    this.filas().filter((r) => this.grado() === 'Todos' || r.grado === this.grado()),
  );
  protected readonly conQuirofano = computed(
    () => this.filas().filter((r) => GRADOS_CON_CIRUGIA.includes(r.grado)).length,
  );
  protected readonly actividades = computed(() => this.residentes.value().length);

  protected readonly guardando = signal(false);

  // ---------- alta ----------
  protected readonly altaAbierta = signal(false);
  protected readonly intentoAlta = signal(false);
  protected nuevo: Omit<NuevoResidente, 'segundo_apellido'> & { segundo_apellido: string } = this.nuevoVacio();

  private nuevoVacio() {
    return {
      correo: '',
      contrasena: '',
      matricula: '',
      nombres: '',
      primer_apellido: '',
      segundo_apellido: '',
      grado: 'R1' as Grado,
      id_especialidad: this.sesion()?.id_especialidad ?? 0,
      fecha_ingreso: hoyIso(),
      actividad: '',
    };
  }

  protected invalidoAlta(campo: CampoNuevo): boolean {
    if (!this.intentoAlta()) return false;
    const n = this.nuevo;
    switch (campo) {
      case 'correo':
        return !PATRONES.correo.test(n.correo.trim());
      case 'contrasena':
        return n.contrasena.length < MIN_CONTRASENA;
      case 'matricula':
        return !n.matricula.trim() || n.matricula.trim().length > 12;
      case 'nombres':
        return !n.nombres.trim();
      case 'apellido':
        return !n.primer_apellido.trim();
      case 'especialidad':
        return !n.id_especialidad;
      case 'ingreso':
        return !n.fecha_ingreso;
      case 'actividad':
        return !n.actividad.trim();
    }
  }

  protected abrirAlta() {
    this.nuevo = this.nuevoVacio();
    this.intentoAlta.set(false);
    this.altaAbierta.set(true);
  }

  protected registrar() {
    this.intentoAlta.set(true);
    const campos: CampoNuevo[] = ['correo', 'contrasena', 'matricula', 'nombres', 'apellido', 'especialidad', 'ingreso', 'actividad'];
    if (campos.some((c) => this.invalidoAlta(c))) return;
    const n = this.nuevo;
    this.guardando.set(true);
    this.api
      .crearResidente({
        correo: n.correo.trim(),
        contrasena: n.contrasena,
        matricula: n.matricula.trim(),
        nombres: n.nombres.trim(),
        primer_apellido: n.primer_apellido.trim(),
        segundo_apellido: n.segundo_apellido.trim() || null,
        grado: n.grado,
        id_especialidad: n.id_especialidad,
        fecha_ingreso: n.fecha_ingreso,
        actividad: n.actividad.trim(),
      })
      .subscribe({
        next: (r) => {
          this.guardando.set(false);
          this.altaAbierta.set(false);
          this.toast.show('ok', 'Residente registrado', `${r.nombre} · ${r.grado}. ${r.mensaje}`);
          this.residentes.reload();
        },
        error: (e: unknown) => {
          this.guardando.set(false);
          this.toast.error(e, 'No se pudo registrar al residente');
        },
      });
  }

  // ---------- edición ----------
  protected readonly edicion = signal<FilaResidente | null>(null);
  protected datos: DatosEdicion = { nombres: '', primer_apellido: '', segundo_apellido: '', grado: 'R1' };
  protected readonly intentoEdicion = signal(false);

  protected abrirEdicion(r: FilaResidente) {
    this.datos = {
      nombres: r.nombres,
      primer_apellido: r.primer_apellido,
      segundo_apellido: r.segundo_apellido ?? '',
      grado: r.grado,
    };
    this.intentoEdicion.set(false);
    this.edicion.set(r);
  }

  protected invalidoEdicion(campo: 'nombres' | 'apellido'): boolean {
    if (!this.intentoEdicion()) return false;
    return campo === 'nombres' ? !this.datos.nombres.trim() : !this.datos.primer_apellido.trim();
  }

  protected guardarEdicion() {
    const r = this.edicion();
    if (!r) return;
    this.intentoEdicion.set(true);
    if (this.invalidoEdicion('nombres') || this.invalidoEdicion('apellido')) return;
    this.guardando.set(true);
    this.api
      .cambiarResidente(r.id_residente, {
        nombres: this.datos.nombres.trim(),
        primer_apellido: this.datos.primer_apellido.trim(),
        segundo_apellido: this.datos.segundo_apellido.trim() || null,
        grado: this.datos.grado,
      })
      .subscribe({
        next: (actualizado) => {
          this.guardando.set(false);
          this.edicion.set(null);
          this.toast.show('ok', 'Datos actualizados', `${actualizado.nombre} · ${actualizado.grado}`);
          this.residentes.reload();
        },
        error: (e: unknown) => {
          this.guardando.set(false);
          this.toast.error(e, 'No se pudieron guardar los datos');
        },
      });
  }

  // ---------- nueva actividad (vinculación) ----------
  protected readonly actividadDe = signal<FilaResidente | null>(null);
  protected nuevaActividad = '';

  protected abrirActividad(r: FilaResidente) {
    this.nuevaActividad = '';
    this.actividadDe.set(r);
  }

  protected guardarActividad() {
    const r = this.actividadDe();
    const actividad = this.nuevaActividad.trim();
    if (!r) return;
    if (!actividad) {
      this.toast.show('danger', 'Escribe la actividad', 'Describe la actividad formativa (máximo 120 caracteres).');
      return;
    }
    this.guardando.set(true);
    this.api.nuevaVinculacion(r.id_residente, actividad).subscribe({
      next: (v) => {
        this.guardando.set(false);
        this.actividadDe.set(null);
        this.toast.show('ok', 'Actividad registrada', `${r.nombre}: ${v.actividad}.`);
        this.residentes.reload();
      },
      error: (e: unknown) => {
        this.guardando.set(false);
        this.toast.error(e, 'No se pudo registrar la actividad');
      },
    });
  }

  // ---------- vincular consultas (RF-21) ----------
  protected readonly consultasDe = signal<FilaResidente | null>(null);
  protected readonly pacientes = recurso({
    params: () => (this.consultasDe() ? true : undefined),
    cargar: () => this.expedienteApi.misPacientes(),
    inicial: [] as PacienteResumen[],
  });
  protected readonly pacienteId = signal(0);
  protected readonly expediente = recurso({
    params: () => this.pacienteId() || undefined,
    cargar: (id) => (id ? this.expedienteApi.expediente(id) : of(null)),
    inicial: null as Expediente | null,
  });
  /** Consultas propias del docente con ese paciente (el backend rechaza las de otros médicos). */
  protected readonly consultas = computed(
    () => this.expediente.value()?.consultas.filter((c) => c.medico === this.sesion()?.nombre) ?? [],
  );
  protected readonly seleccionadas = signal<number[]>([]);

  protected abrirConsultas(r: FilaResidente) {
    this.pacienteId.set(0);
    this.seleccionadas.set([]);
    this.consultasDe.set(r);
  }

  protected cambiarPaciente(id: number) {
    this.pacienteId.set(id);
    this.seleccionadas.set([]);
  }

  protected alternarConsulta(id: number, activa: boolean) {
    this.seleccionadas.update((lista) => (activa ? [...lista, id] : lista.filter((x) => x !== id)));
  }

  protected guardarConsultas() {
    const r = this.consultasDe();
    if (!r) return;
    if (!this.seleccionadas().length) {
      this.toast.show('danger', 'Selecciona consultas', 'Marca al menos una consulta para vincular.');
      return;
    }
    this.guardando.set(true);
    this.api.vincularConsultas(r.id_residente, this.seleccionadas()).subscribe({
      next: (res) => {
        this.guardando.set(false);
        this.consultasDe.set(null);
        this.toast.show(
          'ok',
          'Consultas vinculadas',
          res.vinculadas.length
            ? `${r.nombre} podrá consultar en solo lectura ${res.vinculadas.length} consulta(s).`
            : 'Esas consultas ya estaban vinculadas.',
        );
      },
      error: (e: unknown) => {
        this.guardando.set(false);
        this.toast.error(e, 'No se pudieron vincular las consultas');
      },
    });
  }

  // ---------- baja ----------
  protected readonly baja = signal<FilaResidente | null>(null);

  protected confirmarBaja() {
    const r = this.baja();
    if (!r) return;
    this.guardando.set(true);
    this.api.bajaResidente(r.id_residente).subscribe({
      next: (m) => {
        this.guardando.set(false);
        this.baja.set(null);
        this.toast.show('ok', 'Residente dado de baja', m.mensaje);
        this.residentes.reload();
      },
      error: (e: unknown) => {
        this.guardando.set(false);
        this.toast.error(e, 'No se pudo dar de baja al residente');
      },
    });
  }

  protected cerrarDialogos() {
    if (this.guardando()) return;
    this.altaAbierta.set(false);
    this.edicion.set(null);
    this.actividadDe.set(null);
    this.consultasDe.set(null);
    this.baja.set(null);
  }
}
