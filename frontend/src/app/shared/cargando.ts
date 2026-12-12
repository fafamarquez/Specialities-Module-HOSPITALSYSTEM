import { Component, input } from '@angular/core';
import { LucideDynamicIcon } from '@lucide/angular';

/** Indicador de carga para secciones que esperan respuesta de la API. */
@Component({
  selector: 'app-cargando',
  imports: [LucideDynamicIcon],
  template: `
    <div class="cargando" role="status" aria-live="polite">
      <svg lucideIcon="loader-circle" [size]="20"></svg>
      <span>{{ texto() }}</span>
    </div>
  `,
})
export class Cargando {
  readonly texto = input('Cargando…');
}
