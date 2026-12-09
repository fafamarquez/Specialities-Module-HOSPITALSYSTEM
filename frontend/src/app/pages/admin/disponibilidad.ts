import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { of } from 'rxjs';
import { AdminApi } from '../../core/api';
import { desdeCampoFechaHora, horaDe } from '../../core/fechas';
import { Ausencia, Catalogos, Medico, ResultadoAusencia } from '../../core/models';
import { recurso } from '../../core/recurso';
import { HORARIOS_CONSULTA } from '../../core/reglas';
import { ToastService } from '../../core/toast.service';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

/** Jornada de los médicos y ausencias con reasignación automática de citas (CU-20, RN-03). */
@Component({
  selector: 'app-disponibilidad',
  imports: [FormsModule, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './disponibilidad.html',
})
export class Disponibilidad {
  private readonly toast = inject(ToastService);
  private readonly api = inject(AdminApi);
  private readonly medicoSolicitado =
    Number(inject(ActivatedRoute).snapshot.queryParamMap.get('medico')) || 0;

  protected readonly medicos = recurso({
    cargar: () => this.api.medicos(),
    inicial: [] as Medico[],
    tituloError: 'No se pudo cargar la lista de médicos',
  });
  protected readonly catalogos = recurso({
    cargar: () => this.api.catalogos(),
    inicial: { jornadas: [], tipos_ausencia: [], quirofanos: [] } as Catalogos,
  });
  protected readonly idMedico = linkedSignal(() => {
    const lista = this.medicos.value();
    return (lista.find((m) => m.id_medico === this.medicoSolicitado) ?? lista[0])?.id_medico ?? 0;
  });
  protected readonly medico = computed(() =>
    this.medicos.value().find((m) => m.id_medico === this.idMedico()),
  );
  private readonly nombreMedico = computed(
    () => new Map(this.medicos.value().map((m) => [m.id_medico, m.nombre])),
  );

  // ---------- jornada ----------
  protected readonly idJornada = linkedSignal(() => this.medico()?.id_jornada ?? 0);
  protected readonly jornada = computed(() =>
    this.catalogos.value().jornadas.find((j) => j.id_jornada === this.idJornada()),
  );
  /** Horarios de consulta que quedan dentro de la jornada (RN-15). */
  protected readonly horariosConsulta = computed(() => {
    const j = this.jornada();
    if (!j) return [];
    const entrada = j.hora_entrada.slice(0, 5);
    const salida = j.hora_salida.slice(0, 5);
    return HORARIOS_CONSULTA.map((h) => ({
      inicio: h.inicio > entrada ? h.inicio : entrada,
      fin: h.fin < salida ? h.fin : salida,
    })).filter((h) => h.inicio < h.fin);
  });
  protected readonly guardandoJornada = signal(false);

  protected guardarJornada() {
    const m = this.medico();
    if (!m || this.idJornada() === m.id_jornada) return;
    this.guardandoJornada.set(true);
    this.api.cambiarMedico(m.id_medico, { id_jornada: this.idJornada() }).subscribe({
      next: (r) => {
        this.guardandoJornada.set(false);
        this.toast.show('ok', 'Jornada actualizada', `${r.nombre}: ${r.jornada.toLowerCase()}.`);
        this.medicos.reload();
      },
      error: (e: unknown) => {
        this.guardandoJornada.set(false);
        this.idJornada.set(m.id_jornada);
        this.toast.error(e, 'No se pudo cambiar la jornada');
      },
    });
  }

  // ---------- ausencias ----------
  protected readonly ausencias = recurso({
    params: () => this.idMedico() || undefined,
    cargar: (id) => (id ? this.api.ausencias(id) : of([] as Ausencia[])),
    inicial: [] as Ausencia[],
    tituloError: 'No se pudieron cargar las ausencias',
  });
  protected tipoAusencia(a: Ausencia): string {
    return this.catalogos.value().tipos_ausencia.find((t) => t.id_tipo_ausencia === a.id_tipo_ausencia)?.nombre ?? '-';
  }

  protected idTipo = 0;
  protected inicio = '';
  protected fin = '';
  protected motivo = '';
  protected readonly intento = signal(false);
  protected readonly registrando = signal(false);
  protected readonly resultado = linkedSignal<number, ResultadoAusencia | null>({
    source: this.idMedico,
    computation: () => null,
  });
  protected readonly horaDe = horaDe;

  protected invalido(campo: 'tipo' | 'inicio' | 'fin'): boolean {
    if (!this.intento()) return false;
    switch (campo) {
      case 'tipo':
        return !this.idTipo;
      case 'inicio':
        return !this.inicio;
      case 'fin':
        return !this.fin || (!!this.inicio && this.fin <= this.inicio);
    }
  }

  protected medicoNuevo(id: number): string {
    return this.nombreMedico().get(id) ?? `médico ${id}`;
  }

  protected registrar() {
    const m = this.medico();
    if (!m) return;
    this.intento.set(true);
    if (this.invalido('tipo') || this.invalido('inicio') || this.invalido('fin')) {
      this.toast.show('danger', 'Revisa la ausencia', 'Tipo, inicio y un fin posterior al inicio son obligatorios.');
      return;
    }
    this.registrando.set(true);
    this.api
      .registrarAusencia(m.id_medico, {
        id_tipo_ausencia: this.idTipo,
        inicio: desdeCampoFechaHora(this.inicio),
        fin: desdeCampoFechaHora(this.fin),
        motivo: this.motivo.trim() || null,
      })
      .subscribe({
        next: (r) => {
          this.registrando.set(false);
          this.resultado.set(r);
          this.intento.set(false);
          this.idTipo = 0;
          this.inicio = '';
          this.fin = '';
          this.motivo = '';
          this.toast.show(r.resumen.pendientes.length ? 'warn' : 'ok', 'Ausencia registrada', r.mensaje);
          this.ausencias.reload();
        },
        error: (e: unknown) => {
          this.registrando.set(false);
          this.toast.error(e, 'No se pudo registrar la ausencia');
        },
      });
  }
}
