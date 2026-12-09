import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { LucideDynamicIcon } from '@lucide/angular';
import { Observable } from 'rxjs';
import { AdminApi } from '../../core/api';
import { fechaCorta, hoyIso, mxn } from '../../core/fechas';
import { Especialidad, Mensaje, TarifaCama, TipoEspecialidad } from '../../core/models';
import { recurso } from '../../core/recurso';
import { TARIFA_CONSULTA_MAX, TARIFA_CONSULTA_MIN, tarifaConsultaValida } from '../../core/reglas';
import { ToastService } from '../../core/toast.service';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

type Dialogo =
  | { tipo: 'nueva' }
  | { tipo: 'editar'; e: Especialidad }
  | { tipo: 'consulta'; e: Especialidad }
  | { tipo: 'hospitalizacion'; e: Especialidad }
  | { tipo: 'baja'; e: Especialidad };

interface Formulario {
  nombre: string;
  tipo: TipoEspecialidad;
  descripcion: string;
  monto: number | null;
  vigenteDesde: string;
}

/** Especialidades, tarifas de consulta y de hospitalización, y tarifa de cama (CU-18). */
@Component({
  selector: 'app-especialidades',
  imports: [FormsModule, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './especialidades.html',
  host: { '(document:keydown.escape)': 'cerrar()' },
})
export class EspecialidadesAdmin {
  private readonly toast = inject(ToastService);
  private readonly api = inject(AdminApi);

  protected readonly hoy = hoyIso();
  protected readonly tarifaMin = TARIFA_CONSULTA_MIN;
  protected readonly tarifaMax = TARIFA_CONSULTA_MAX;
  protected readonly tab = signal<'especialidades' | 'cama'>('especialidades');

  protected readonly especialidades = recurso({
    cargar: () => this.api.especialidades(),
    inicial: [] as Especialidad[],
    tituloError: 'No se pudo cargar el catálogo de especialidades',
  });
  protected readonly q = signal('');
  protected readonly filtradas = computed(() => {
    const q = this.q().trim().toLowerCase();
    return this.especialidades.value().filter((e) => e.nombre.toLowerCase().includes(q));
  });
  protected readonly activas = computed(() => this.especialidades.value().filter((e) => e.activa).length);

  // ---------- diálogos ----------
  protected readonly dialogo = signal<Dialogo | null>(null);
  protected f: Formulario = this.vacio();
  protected readonly intento = signal(false);
  protected readonly guardando = signal(false);

  private vacio(): Formulario {
    return { nombre: '', tipo: 'CLINICA', descripcion: '', monto: null, vigenteDesde: hoyIso() };
  }

  protected abrir(d: Dialogo) {
    this.f = this.vacio();
    if (d.tipo === 'editar') {
      this.f.nombre = d.e.nombre;
      this.f.tipo = d.e.tipo;
      this.f.descripcion = d.e.descripcion ?? '';
    }
    if (d.tipo === 'consulta') this.f.monto = d.e.tarifa_vigente;
    this.intento.set(false);
    this.dialogo.set(d);
  }

  protected cerrar() {
    if (!this.guardando()) this.dialogo.set(null);
  }

  protected invalido(campo: 'nombre' | 'descripcion' | 'tarifaConsulta' | 'monto' | 'vigencia'): boolean {
    if (!this.intento()) return false;
    const d = this.dialogo();
    switch (campo) {
      case 'nombre':
        return this.f.nombre.trim().length < 3 || this.f.nombre.trim().length > 80;
      case 'descripcion':
        return this.f.descripcion.trim().length > 255;
      case 'tarifaConsulta':
        // Al crear, la tarifa es opcional; si se escribe, debe respetar RN-04.
        return d?.tipo === 'nueva' && this.f.monto === null ? false : !tarifaConsultaValida(this.f.monto ?? NaN);
      case 'monto':
        return this.f.monto === null || !(this.f.monto > 0);
      case 'vigencia':
        return !this.f.vigenteDesde;
    }
  }

  protected guardar() {
    const d = this.dialogo();
    if (!d) return;
    this.intento.set(true);
    let peticion: Observable<Mensaje>;
    let titulo: string;
    switch (d.tipo) {
      case 'nueva':
        if (this.invalido('nombre') || this.invalido('descripcion') || this.invalido('tarifaConsulta') || this.invalido('vigencia')) return;
        peticion = this.api.crearEspecialidad({
          nombre: this.f.nombre.trim(),
          tipo: this.f.tipo,
          descripcion: this.f.descripcion.trim() || null,
          tarifa: this.f.monto,
          vigente_desde: this.f.monto === null ? null : this.f.vigenteDesde,
        });
        titulo = 'Especialidad registrada';
        break;
      case 'editar':
        if (this.invalido('nombre') || this.invalido('descripcion')) return;
        peticion = this.api.cambiarEspecialidad(d.e.id_especialidad, {
          nombre: this.f.nombre.trim(),
          tipo: this.f.tipo,
          descripcion: this.f.descripcion.trim(),
        });
        titulo = 'Especialidad actualizada';
        break;
      case 'consulta':
        if (this.invalido('tarifaConsulta') || this.invalido('vigencia')) return;
        peticion = this.api.nuevaTarifaConsulta(d.e.id_especialidad, this.f.monto!, this.f.vigenteDesde);
        titulo = `Tarifa de consulta de ${d.e.nombre}: ${mxn(this.f.monto!)}`;
        break;
      case 'hospitalizacion':
        if (this.invalido('monto') || this.invalido('vigencia')) return;
        peticion = this.api.nuevaTarifaHospitalizacion(d.e.id_especialidad, this.f.monto!, this.f.vigenteDesde);
        titulo = `Honorario por ciclo de ${d.e.nombre}: ${mxn(this.f.monto!)}`;
        break;
      case 'baja':
        peticion = this.api.deshabilitarEspecialidad(d.e.id_especialidad);
        titulo = `${d.e.nombre} deshabilitada`;
        break;
    }
    this.guardando.set(true);
    peticion.subscribe({
      next: (r) => {
        this.guardando.set(false);
        this.dialogo.set(null);
        this.toast.show('ok', titulo, r.mensaje);
        this.especialidades.reload();
      },
      error: (e: unknown) => {
        this.guardando.set(false);
        this.toast.error(e, 'No se pudo completar la operación');
      },
    });
  }

  // ---------- tarifa de cama (RN-13) ----------
  protected readonly tarifasCama = recurso({
    params: () => (this.tab() === 'cama' ? true : undefined),
    cargar: () => this.api.tarifasCama(),
    inicial: [] as TarifaCama[],
    tituloError: 'No se pudo cargar la tarifa de cama',
  });
  protected montoCama: number | null = null;
  protected desdeCama = hoyIso();
  protected readonly intentoCama = signal(false);

  protected camaInvalida(): boolean {
    return this.intentoCama() && (this.montoCama === null || !(this.montoCama > 0) || !this.desdeCama);
  }

  protected guardarCama() {
    this.intentoCama.set(true);
    if (this.camaInvalida()) return;
    this.guardando.set(true);
    this.api.nuevaTarifaCama(this.montoCama!, this.desdeCama).subscribe({
      next: (t) => {
        this.guardando.set(false);
        this.intentoCama.set(false);
        this.montoCama = null;
        this.toast.show('ok', 'Tarifa de cama registrada', `${mxn(t.monto_dia)} por día desde el ${fechaCorta(t.vigente_desde)}.`);
        this.tarifasCama.reload();
      },
      error: (e: unknown) => {
        this.guardando.set(false);
        this.toast.error(e, 'No se pudo registrar la tarifa de cama');
      },
    });
  }
}
