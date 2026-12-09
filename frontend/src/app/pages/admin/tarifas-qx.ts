import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { LucideDynamicIcon } from '@lucide/angular';
import { Observable } from 'rxjs';
import { AdminApi } from '../../core/api';
import { hoyIso, mxn } from '../../core/fechas';
import { Especialidad, Mensaje, Procedimiento } from '../../core/models';
import { recurso } from '../../core/recurso';
import { DURACION_PROCEDIMIENTO_MAX, DURACION_PROCEDIMIENTO_MIN } from '../../core/reglas';
import { ToastService } from '../../core/toast.service';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

type Campo = 'nombre' | 'especialidad' | 'duracion' | 'monto' | 'vigencia';

interface Formulario {
  nombre: string;
  idEspecialidad: number;
  duracion: number | null;
  monto: number | null;
  vigenteDesde: string;
}

/** Procedimientos quirúrgicos y su tarifa vigente (RF-24). */
@Component({
  selector: 'app-tarifas-qx',
  imports: [FormsModule, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './tarifas-qx.html',
  host: { '(document:keydown.escape)': 'cerrar()' },
})
export class TarifasQx {
  private readonly toast = inject(ToastService);
  private readonly api = inject(AdminApi);

  protected readonly duracionMin = DURACION_PROCEDIMIENTO_MIN;
  protected readonly duracionMax = DURACION_PROCEDIMIENTO_MAX;

  protected readonly procedimientos = recurso({
    cargar: () => this.api.procedimientos(),
    inicial: [] as Procedimiento[],
    tituloError: 'No se pudieron cargar los procedimientos',
  });
  protected readonly especialidades = recurso({
    cargar: () => this.api.especialidades(),
    inicial: [] as Especialidad[],
  });
  private readonly nombreEspecialidad = computed(
    () => new Map(this.especialidades.value().map((e) => [e.id_especialidad, e.nombre])),
  );
  protected readonly filtroEspecialidad = signal(0);
  protected readonly q = signal('');
  protected readonly filtrados = computed(() => {
    const q = this.q().trim().toLowerCase();
    const esp = this.filtroEspecialidad();
    return this.procedimientos
      .value()
      .filter((p) => (!esp || p.id_especialidad === esp) && p.nombre.toLowerCase().includes(q));
  });

  protected especialidadDe(p: Procedimiento): string {
    return this.nombreEspecialidad().get(p.id_especialidad) ?? '-';
  }

  // ---------- diálogos ----------
  /** 'nuevo' para dar de alta; un procedimiento para registrar su nueva tarifa. */
  protected readonly dialogo = signal<'nuevo' | Procedimiento | null>(null);
  protected f: Formulario = this.vacio();
  protected readonly intento = signal(false);
  protected readonly guardando = signal(false);

  private vacio(): Formulario {
    return { nombre: '', idEspecialidad: 0, duracion: 60, monto: null, vigenteDesde: hoyIso() };
  }

  protected abrir(destino: 'nuevo' | Procedimiento) {
    this.f = this.vacio();
    if (destino !== 'nuevo') this.f.monto = destino.tarifa_vigente;
    this.intento.set(false);
    this.dialogo.set(destino);
  }

  protected cerrar() {
    if (!this.guardando()) this.dialogo.set(null);
  }

  protected invalido(campo: Campo): boolean {
    if (!this.intento()) return false;
    const f = this.f;
    switch (campo) {
      case 'nombre':
        return f.nombre.trim().length < 3 || f.nombre.trim().length > 120;
      case 'especialidad':
        return !f.idEspecialidad;
      case 'duracion':
        return (
          !Number.isInteger(f.duracion) ||
          f.duracion! < DURACION_PROCEDIMIENTO_MIN ||
          f.duracion! > DURACION_PROCEDIMIENTO_MAX
        );
      case 'monto':
        return f.monto === null || !(f.monto > 0);
      case 'vigencia':
        return !f.vigenteDesde;
    }
  }

  protected guardar() {
    const destino = this.dialogo();
    if (!destino) return;
    this.intento.set(true);
    const nuevo = destino === 'nuevo';
    const campos: Campo[] = nuevo ? ['nombre', 'especialidad', 'duracion', 'monto', 'vigencia'] : ['monto', 'vigencia'];
    if (campos.some((c) => this.invalido(c))) return;
    this.guardando.set(true);
    const peticion: Observable<Mensaje> = nuevo
      ? this.api.crearProcedimiento({
          nombre: this.f.nombre.trim(),
          id_especialidad: this.f.idEspecialidad,
          duracion_estimada_min: this.f.duracion!,
          tarifa: this.f.monto!,
          vigente_desde: this.f.vigenteDesde,
        })
      : this.api.nuevaTarifaProcedimiento(destino.id_procedimiento, this.f.monto!, this.f.vigenteDesde);
    peticion.subscribe({
      next: (r) => {
        this.guardando.set(false);
        this.dialogo.set(null);
        this.toast.show(
          'ok',
          nuevo ? 'Procedimiento registrado' : 'Tarifa registrada',
          nuevo ? `${this.f.nombre.trim()} · ${mxn(this.f.monto!)}` : `${destino.nombre}: ${mxn(this.f.monto!)}. ${r.mensaje}`,
        );
        this.procedimientos.reload();
      },
      error: (e: unknown) => {
        this.guardando.set(false);
        this.toast.error(e, 'No se pudo guardar');
      },
    });
  }
}
