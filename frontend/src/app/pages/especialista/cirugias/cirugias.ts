import { Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { forkJoin, of } from 'rxjs';
import { QuirofanoApi } from '../../../core/api';
import { CirugiaDetalle, CirugiaPropia, ParticipacionDetalle, PeriodoCirugias } from '../../../core/models';
import { recurso } from '../../../core/recurso';
import { GRADOS_CON_CIRUGIA } from '../../../core/reglas';
import { ToastService } from '../../../core/toast.service';
import { Cargando } from '../../../shared/cargando';
import { SHARED_PIPES } from '../../../shared/pipes';

const VACIO: Record<PeriodoCirugias, CirugiaPropia[]> = { futuras: [], activas: [], historial: [] };

/** Mis cirugías (CU-08): programadas, en curso e historial, y solicitudes de participación de residentes. */
@Component({
  selector: 'app-cirugias',
  imports: [FormsModule, RouterLink, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './cirugias.html',
})
export class Cirugias {
  private readonly toast = inject(ToastService);
  private readonly api = inject(QuirofanoApi);

  protected readonly gradosConCirugia = GRADOS_CON_CIRUGIA.join(' y ');
  protected readonly periodos: { valor: PeriodoCirugias; etiqueta: string }[] = [
    { valor: 'futuras', etiqueta: 'Programadas' },
    { valor: 'activas', etiqueta: 'En curso' },
    { valor: 'historial', etiqueta: 'Historial' },
  ];

  protected readonly cirugias = recurso({
    cargar: () =>
      forkJoin({
        futuras: this.api.misCirugias('futuras'),
        activas: this.api.misCirugias('activas'),
        historial: this.api.misCirugias('historial'),
      }),
    inicial: VACIO,
    tituloError: 'No se pudieron cargar tus cirugías',
  });
  protected readonly periodo = signal<PeriodoCirugias>('futuras');
  protected readonly lista = computed(() => this.cirugias.value()[this.periodo()]);

  private readonly seleccionId = signal<number | null>(null);
  protected readonly seleccion = computed(
    () =>
      this.lista().find((c) => c.id_solicitud === this.seleccionId()) ?? this.lista()[0] ?? null,
  );
  protected readonly detalle = recurso({
    params: () => this.seleccion()?.id_solicitud,
    cargar: (id) => (id ? this.api.detalle(id) : of(null)),
    inicial: null as CirugiaDetalle | null,
    tituloError: 'No se pudo cargar el detalle de la cirugía',
  });

  protected readonly resolviendo = signal<number | null>(null);
  /** Comentario opcional por solicitud de participación. */
  protected comentarios: Record<number, string> = {};

  protected cambiarPeriodo(p: PeriodoCirugias) {
    this.periodo.set(p);
    this.seleccionId.set(null);
  }

  protected seleccionar(c: CirugiaPropia) {
    this.seleccionId.set(c.id_solicitud);
  }

  protected resolver(p: ParticipacionDetalle, decision: 'ACEPTADA' | 'RECHAZADA') {
    this.resolviendo.set(p.id_participacion);
    this.api.resolverParticipacion(p.id_participacion, decision, this.comentarios[p.id_participacion]?.trim()).subscribe({
      next: (r) => {
        this.resolviendo.set(null);
        this.toast.show(
          decision === 'ACEPTADA' ? 'ok' : 'info',
          decision === 'ACEPTADA' ? 'Participación aceptada' : 'Participación rechazada',
          `${p.residente} (${p.grado}). ${r.mensaje}`,
        );
        this.detalle.reload();
        this.cirugias.reload();
      },
      error: (e: unknown) => {
        this.resolviendo.set(null);
        this.toast.error(e, 'No se pudo resolver la solicitud');
      },
    });
  }
}
