import { Component, computed, inject, linkedSignal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { LucideDynamicIcon } from '@lucide/angular';
import { AcademicoApi } from '../../core/api';
import { Evaluaciones } from '../../core/models';
import { recurso } from '../../core/recurso';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

/** Circunferencia del anillo de calificación (r = 50). */
const CIRCUNFERENCIA = 2 * Math.PI * 50;

/** Evaluaciones del residente y su promedio (CU-15). */
@Component({
  selector: 'app-evaluacion-residente',
  imports: [DecimalPipe, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './evaluacion.html',
})
export class EvaluacionResidente {
  private readonly api = inject(AcademicoApi);

  protected readonly circunferencia = CIRCUNFERENCIA;
  protected readonly datos = recurso({
    cargar: () => this.api.misEvaluaciones(),
    inicial: { evaluaciones: [], promedio: null } as Evaluaciones,
    tituloError: 'No se pudieron cargar tus evaluaciones',
  });
  protected readonly evaluaciones = computed(() => this.datos.value().evaluaciones);
  protected readonly seleccionId = linkedSignal(() => this.evaluaciones()[0]?.id_evaluacion ?? 0);
  protected readonly seleccion = computed(() =>
    this.evaluaciones().find((e) => e.id_evaluacion === this.seleccionId()),
  );
}
