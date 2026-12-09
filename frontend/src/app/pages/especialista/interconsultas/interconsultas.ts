import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { of } from 'rxjs';
import { InterconsultasApi, mensajeDeError } from '../../../core/api';
import { hoyIso } from '../../../core/fechas';
import { EnvioIntegracion, Interconsulta, InterconsultaDetalle } from '../../../core/models';
import { recurso } from '../../../core/recurso';
import { SessionService } from '../../../core/sesion/session.service';
import { ToastService } from '../../../core/toast.service';
import { Cargando } from '../../../shared/cargando';
import { SHARED_PIPES } from '../../../shared/pipes';
import { DxSeleccionado, SelectorCie10 } from '../../../shared/selector-cie10';

@Component({
  selector: 'app-interconsultas',
  imports: [RouterLink, FormsModule, LucideDynamicIcon, Cargando, SelectorCie10, ...SHARED_PIPES],
  templateUrl: './interconsultas.html',
  styleUrl: './interconsultas.scss',
  host: { '(document:keydown.escape)': 'cerrarFirma()' },
})
export class Interconsultas {
  private readonly toast = inject(ToastService);
  private readonly api = inject(InterconsultasApi);
  private readonly idMedico = inject(SessionService).sesion()?.id_medico;

  protected readonly hoy = hoyIso();
  protected readonly items = recurso({
    cargar: () => this.api.bandeja(),
    inicial: [] as Interconsulta[],
    tituloError: 'No se pudieron cargar las interconsultas',
  });
  private readonly seleccionId = signal<number | null>(null);
  protected readonly sel = computed(
    () =>
      this.items.value().find((i) => i.id_interconsulta === this.seleccionId()) ??
      this.items.value()[0] ??
      null,
  );
  /** Las asignadas al médico muestran valoraciones y firmas; las nuevas solo sus datos. */
  protected readonly propia = computed(() => {
    const i = this.sel();
    return !!i && i.id_medico === this.idMedico;
  });
  protected readonly detalle = recurso({
    params: () => (this.propia() ? this.sel()!.id_interconsulta : undefined),
    cargar: (id) => (id ? this.api.detalle(id) : of(null)),
    inicial: null as InterconsultaDetalle | null,
  });
  protected readonly firmaEspecialista = computed(() =>
    this.detalle.value()?.firmas.find((f) => f.rol_firmante === 'ESPECIALISTA'),
  );
  protected readonly firmaUrgencias = computed(() =>
    this.detalle.value()?.firmas.find((f) => f.rol_firmante === 'URGENCIAS'),
  );
  protected readonly procesando = signal(false);

  // ---------- valoración ----------
  protected valoracion = '';
  protected plan = '';
  protected readonly diagnosticos = signal<DxSeleccionado[]>([]);
  protected readonly intentoValoracion = signal(false);

  // ---------- firma de alta ----------
  protected readonly confirmar = signal(false);
  protected contrasena = '';
  protected indicaciones = '';
  protected readonly errorFirma = signal('');

  protected seleccionar(i: Interconsulta) {
    this.seleccionId.set(i.id_interconsulta);
    this.limpiarValoracion();
  }

  protected tomar(i: Interconsulta) {
    this.procesando.set(true);
    this.api.asignar(i.id_interconsulta).subscribe({
      next: (r) => {
        this.procesando.set(false);
        this.reemplazar(r);
        this.toast.show('info', 'Interconsulta asignada', 'Registra tu valoración para Urgencias.');
        this.avisarIntegracion(r.integracion);
      },
      error: (e: unknown) => {
        this.procesando.set(false);
        this.toast.error(e, 'No se pudo tomar la interconsulta');
        this.items.reload();
      },
    });
  }

  protected guardarValoracion(i: Interconsulta) {
    this.intentoValoracion.set(true);
    if (!this.valoracion.trim()) {
      this.toast.show('danger', 'Valoración incompleta', 'Describe la valoración clínica.');
      return;
    }
    this.procesando.set(true);
    this.api
      .valorar(i.id_interconsulta, {
        valoracion: this.valoracion.trim(),
        plan: this.plan.trim() || null,
        diagnosticos: this.diagnosticos().map((d) => ({
          codigo_cie10: d.codigo,
          es_principal: d.es_principal,
        })),
      })
      .subscribe({
        next: (r) => {
          this.procesando.set(false);
          this.reemplazar(r.interconsulta);
          this.limpiarValoracion();
          this.detalle.reload();
          this.toast.show('ok', 'Valoración registrada', 'Quedó disponible para el médico de Urgencias.');
          this.avisarIntegracion(r.integracion);
        },
        error: (e: unknown) => {
          this.procesando.set(false);
          this.toast.error(e, 'No se pudo guardar la valoración');
        },
      });
  }

  protected abrirFirma() {
    this.contrasena = '';
    this.indicaciones = '';
    this.errorFirma.set('');
    this.confirmar.set(true);
  }

  protected cerrarFirma() {
    if (!this.procesando()) this.confirmar.set(false);
  }

  protected firmar(i: Interconsulta) {
    if (!this.contrasena) {
      this.errorFirma.set('Escribe la contraseña de tu cuenta para firmar.');
      return;
    }
    this.procesando.set(true);
    this.api.firmarAlta(i.id_interconsulta, this.contrasena, this.indicaciones.trim()).subscribe({
      next: (r) => {
        this.procesando.set(false);
        this.confirmar.set(false);
        this.reemplazar(r);
        this.detalle.reload();
        if (r.estado === 'CERRADA') {
          this.toast.show('ok', 'Alta médica conjunta autorizada', r.mensaje);
        } else {
          this.toast.show('warn', 'Firma registrada, alta en espera', r.aviso?.mensaje ?? r.mensaje);
        }
        this.avisarIntegracion(r.integracion);
      },
      error: (e: unknown) => {
        this.procesando.set(false);
        this.errorFirma.set(mensajeDeError(e));
      },
    });
  }

  private limpiarValoracion() {
    this.valoracion = '';
    this.plan = '';
    this.diagnosticos.set([]);
    this.intentoValoracion.set(false);
  }

  /** ERR-25: la operación local se conserva aunque el aviso a Urgencias no haya llegado. */
  private avisarIntegracion(envio: EnvioIntegracion | null | undefined) {
    if (envio && !envio.enviado) {
      this.toast.show(
        'warn',
        'Urgencias no recibió el aviso',
        'La operación quedó registrada; el envío se reintentará.',
      );
    }
  }

  private reemplazar(actualizada: Interconsulta) {
    this.items.update((lista) =>
      lista.map((i) => (i.id_interconsulta === actualizada.id_interconsulta ? actualizada : i)),
    );
    this.seleccionId.set(actualizada.id_interconsulta);
  }
}
