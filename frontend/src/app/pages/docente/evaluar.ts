import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { of } from 'rxjs';
import { AcademicoApi } from '../../core/api';
import { Evaluaciones, Residente } from '../../core/models';
import { recurso } from '../../core/recurso';
import { CALIFICACION_MAX, CALIFICACION_MIN, calificacionValida } from '../../core/reglas';
import { ToastService } from '../../core/toast.service';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

const MAX_COMENTARIOS = 1000;
/** Circunferencia del anillo de calificación (r = 50). */
const CIRCUNFERENCIA = 2 * Math.PI * 50;

/** Evaluación del residente con calificación de 0 a 10 y comentarios obligatorios (CU-12, RN-17). */
@Component({
  selector: 'app-evaluar-residente',
  imports: [DecimalPipe, FormsModule, RouterLink, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './evaluar.html',
})
export class EvaluarResidente {
  private readonly toast = inject(ToastService);
  private readonly api = inject(AcademicoApi);

  protected readonly minimo = CALIFICACION_MIN;
  protected readonly maximo = CALIFICACION_MAX;
  protected readonly maxComentarios = MAX_COMENTARIOS;
  protected readonly circunferencia = CIRCUNFERENCIA;

  private readonly vinculaciones = recurso({
    cargar: () => this.api.misResidentes(),
    inicial: [] as Residente[],
    tituloError: 'No se pudieron cargar los residentes',
  });
  /** El backend lista al residente una vez por actividad vigente; aquí basta una vez. */
  protected readonly residentes = computed(() => {
    const vistos = new Set<number>();
    return this.vinculaciones.value().filter((r) => !vistos.has(r.id_residente) && !!vistos.add(r.id_residente));
  });
  protected readonly cargando = computed(() => this.vinculaciones.isLoading());
  protected readonly idResidente = linkedSignal(() => this.residentes()[0]?.id_residente ?? 0);
  protected readonly residente = computed(() =>
    this.residentes().find((r) => r.id_residente === this.idResidente()),
  );
  protected readonly historial = recurso({
    params: () => this.idResidente() || undefined,
    cargar: (id) => (id ? this.api.evaluacionesDe(id) : of(null)),
    inicial: null as Evaluaciones | null,
    tituloError: 'No se pudo cargar el historial de evaluaciones',
  });

  protected readonly calificacion = linkedSignal<number, number | null>({
    source: this.idResidente,
    computation: () => null,
  });
  protected readonly comentarios = linkedSignal({ source: this.idResidente, computation: () => '' });
  protected readonly intento = linkedSignal({ source: this.idResidente, computation: () => false });
  protected readonly publicando = signal(false);

  protected calificacionInvalida(): boolean {
    return this.intento() && !calificacionValida(this.calificacion());
  }

  protected comentariosInvalidos(): boolean {
    const texto = this.comentarios().trim();
    return this.intento() && (!texto || texto.length > MAX_COMENTARIOS);
  }

  protected publicar() {
    const r = this.residente();
    if (!r) return;
    this.intento.set(true);
    if (this.calificacionInvalida() || this.comentariosInvalidos()) {
      this.toast.show(
        'danger',
        'Revisa la evaluación',
        `La calificación va de ${CALIFICACION_MIN} a ${CALIFICACION_MAX} con hasta dos decimales y los comentarios son obligatorios.`,
      );
      return;
    }
    this.publicando.set(true);
    this.api
      .evaluar({
        id_residente: r.id_residente,
        calificacion: this.calificacion()!,
        comentarios: this.comentarios().trim(),
      })
      .subscribe({
        next: (e) => {
          this.publicando.set(false);
          this.toast.show('ok', 'Evaluación registrada', `${r.nombre}: ${e.calificacion}. ${e.mensaje}`);
          this.calificacion.set(null);
          this.comentarios.set('');
          this.intento.set(false);
          this.historial.reload();
        },
        error: (err: unknown) => {
          this.publicando.set(false);
          this.toast.error(err, 'No se pudo registrar la evaluación');
        },
      });
  }
}
