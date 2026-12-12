import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { map, of, switchMap } from 'rxjs';
import { codigoDeError, ExpedienteApi, HospitalizacionApi, mensajeDeError } from '../../../core/api';
import { hoyIso } from '../../../core/fechas';
import { EstanciaHonorarios, Honorarios, Orden, OrdenEmitida, PacienteResumen } from '../../../core/models';
import { recurso } from '../../../core/recurso';
import { ToastService } from '../../../core/toast.service';
import { Cargando } from '../../../shared/cargando';
import { SHARED_PIPES } from '../../../shared/pipes';
import { DxSeleccionado, SelectorCie10 } from '../../../shared/selector-cie10';

type Campo = 'paciente' | 'dx' | 'motivo' | 'indicaciones';

/** Órdenes de hospitalización (CU-09), alta en piso (RN-11) y honorarios por estancia (CU-10). */
@Component({
  selector: 'app-hospitalizacion',
  imports: [FormsModule, RouterLink, LucideDynamicIcon, Cargando, SelectorCie10, ...SHARED_PIPES],
  templateUrl: './hospitalizacion.html',
  host: { '(document:keydown.escape)': 'cerrarAlta()' },
})
export class Hospitalizacion {
  private readonly toast = inject(ToastService);
  private readonly api = inject(HospitalizacionApi);
  private readonly expedienteApi = inject(ExpedienteApi);
  private readonly pacienteSolicitado =
    Number(inject(ActivatedRoute).snapshot.queryParamMap.get('paciente')) || 0;

  protected readonly hoy = hoyIso();
  protected readonly tab = signal<'orden' | 'honorarios'>('orden');

  protected readonly pacientes = recurso({
    cargar: () => this.expedienteApi.misPacientes(),
    inicial: [] as PacienteResumen[],
    tituloError: 'No se pudieron cargar tus pacientes',
  });

  // ---------- honorarios y pacientes internados ----------
  protected desde = this.hoy.slice(0, 8) + '01';
  protected hasta = this.hoy;
  private readonly periodo = signal({ desde: this.desde, hasta: this.hasta });
  protected readonly honorarios = recurso({
    params: () => this.periodo(),
    cargar: (p) => this.api.honorarios(p.desde, p.hasta),
    inicial: null as Honorarios | null,
    tituloError: 'No se pudieron calcular los honorarios',
  });
  /** Estancias abiertas: el backend las incluye en cualquier periodo que llegue hasta hoy. */
  protected readonly internados = computed(
    () => this.honorarios.value()?.estancias.filter((e) => e.en_curso) ?? [],
  );

  protected consultarHonorarios() {
    if (!this.desde || !this.hasta || this.desde > this.hasta) {
      this.toast.show('danger', 'Revisa el periodo', 'La fecha inicial debe ser anterior o igual a la final.');
      return;
    }
    this.periodo.set({ desde: this.desde, hasta: this.hasta });
  }

  // ---------- orden de hospitalización ----------
  protected readonly idPaciente = linkedSignal(() =>
    this.pacientes.value().some((p) => p.id_paciente === this.pacienteSolicitado)
      ? this.pacienteSolicitado
      : 0,
  );
  protected readonly diagnostico = signal<DxSeleccionado[]>([]);
  protected motivo = '';
  protected indicaciones = '';
  protected readonly intento = signal(false);
  protected readonly emitiendo = signal(false);
  protected readonly emitida = signal<OrdenEmitida | null>(null);

  protected invalido(campo: Campo): boolean {
    if (!this.intento()) return false;
    switch (campo) {
      case 'paciente':
        return !this.idPaciente();
      case 'dx':
        return !this.diagnostico().length;
      case 'motivo':
        return !this.motivo.trim();
      case 'indicaciones':
        return !this.indicaciones.trim();
    }
  }

  protected emitir() {
    this.intento.set(true);
    if ((['paciente', 'dx', 'motivo', 'indicaciones'] as const).some((c) => this.invalido(c))) {
      this.toast.show(
        'danger',
        'Revisa los campos marcados',
        'Paciente, diagnóstico CIE-10, motivo e indicaciones son obligatorios.',
      );
      return;
    }
    this.emitiendo.set(true);
    this.api
      .emitir({
        id_paciente: this.idPaciente(),
        codigo_cie10: this.diagnostico()[0].codigo,
        motivo: this.motivo.trim(),
        indicaciones: this.indicaciones.trim(),
      })
      .subscribe({
        next: (orden) => {
          this.emitiendo.set(false);
          this.emitida.set(orden);
          this.toast.show('ok', 'Orden de hospitalización emitida', orden.mensaje);
          if (!orden.integracion.enviado) {
            this.toast.show(
              'warn',
              'Hospitalización no recibió la orden',
              'La orden quedó registrada; el envío se reintentará.',
            );
          }
          this.intento.set(false);
          this.idPaciente.set(0);
          this.diagnostico.set([]);
          this.motivo = '';
          this.indicaciones = '';
        },
        error: (e: unknown) => {
          this.emitiendo.set(false);
          this.toast.error(e, 'No se pudo emitir la orden');
        },
      });
  }

  // ---------- alta en piso (RN-11) ----------
  protected readonly altaDe = signal<EstanciaHonorarios | null>(null);
  /** La orden de la estancia se busca en el expediente del paciente (honorarios no trae el folio). */
  protected readonly ordenAlta = recurso({
    params: () => this.altaDe() ?? undefined,
    cargar: (e) =>
      this.expedienteApi.expediente(e.id_paciente).pipe(
        map(
          (exp) =>
            exp.ordenes_hospitalizacion.find((o) => o.estancia?.id_estancia === e.id_estancia)?.folio,
        ),
        switchMap((folio) => (folio ? this.api.orden(folio) : of(null))),
      ),
    inicial: null as Orden | null,
    tituloError: 'No se encontró la orden de hospitalización',
  });
  protected altaIndicaciones = '';
  protected altaContrasena = '';
  protected readonly errorAlta = signal('');
  protected readonly firmando = signal(false);

  protected abrirAlta(e: EstanciaHonorarios) {
    this.altaIndicaciones = '';
    this.altaContrasena = '';
    this.errorAlta.set('');
    this.altaDe.set(e);
  }

  protected cerrarAlta() {
    if (!this.firmando()) this.altaDe.set(null);
  }

  protected firmarAlta() {
    const orden = this.ordenAlta.value();
    if (!orden) return;
    if (!this.altaIndicaciones.trim() || !this.altaContrasena) {
      this.errorAlta.set('Escribe las indicaciones de egreso y tu contraseña.');
      return;
    }
    this.firmando.set(true);
    this.errorAlta.set('');
    this.api.altaEnPiso(orden.folio, this.altaContrasena, this.altaIndicaciones.trim()).subscribe({
      next: (r) => {
        this.firmando.set(false);
        this.altaDe.set(null);
        this.toast.show('ok', 'Alta autorizada', r.mensaje);
        if (!r.integracion.enviado) {
          this.toast.show(
            'warn',
            'Hospitalización no recibió el alta',
            'El alta quedó firmada; el envío se reintentará.',
          );
        }
        this.honorarios.reload();
      },
      error: (e: unknown) => {
        this.firmando.set(false);
        this.altaContrasena = '';
        if (codigoDeError(e) === 'ERR-04' || codigoDeError(e) === 'ERR-23') {
          this.errorAlta.set(mensajeDeError(e));
        } else {
          this.toast.error(e, 'No se pudo autorizar el alta');
        }
      },
    });
  }
}
