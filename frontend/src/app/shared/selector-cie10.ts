import { Component, DestroyRef, inject, input, model, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { LucideDynamicIcon } from '@lucide/angular';
import { debounceTime, distinctUntilChanged, of, Subject, switchMap, tap } from 'rxjs';
import { ConsultasApi } from '../core/api';
import { Cie10 } from '../core/models';
import { ToastService } from '../core/toast.service';

export interface DxSeleccionado extends Cie10 {
  es_principal: boolean;
}

/**
 * Búsqueda en el catálogo CIE-10 del backend. En modo múltiple permite varios diagnósticos con uno
 * principal; en modo simple, uno solo.
 */
@Component({
  selector: 'app-selector-cie10',
  imports: [FormsModule, LucideDynamicIcon],
  template: `
    <div class="input-icon">
      <svg lucideIcon="search" [size]="16"></svg>
      <input
        class="input"
        [id]="idCampo()"
        autocomplete="off"
        placeholder="Busca por código o descripción (p. ej. I10 o hipertensión)"
        [ngModel]="texto"
        [ngModelOptions]="{ standalone: true }"
        (ngModelChange)="buscar($event)"
        [class.invalid]="invalido()"
      />
    </div>
    @if (buscando()) {
      <span class="help">Buscando en el catálogo…</span>
    } @else if (sinResultados()) {
      <span class="help">Sin coincidencias en el catálogo CIE-10.</span>
    }
    @if (resultados().length) {
      <div class="list card resultados">
        @for (r of resultados(); track r.codigo) {
          <button type="button" class="list-item clickable" (click)="agregar(r)">
            <span class="mono">{{ r.codigo }}</span>
            <div class="main">
              <div class="sub">{{ r.descripcion }}</div>
            </div>
            <svg lucideIcon="plus" [size]="14"></svg>
          </button>
        }
      </div>
    }
    @for (d of seleccion(); track d.codigo) {
      <div class="row between elegido">
        @if (multiple()) {
          <label class="check">
            <input
              type="radio"
              [name]="idCampo() + '-principal'"
              [checked]="d.es_principal"
              (change)="marcarPrincipal(d.codigo)"
            />
            <span
              ><span class="mono">{{ d.codigo }}</span> · {{ d.descripcion }}
              @if (d.es_principal) {
                <span class="badge primary">Principal</span>
              }
            </span>
          </label>
        } @else {
          <span><span class="mono">{{ d.codigo }}</span> · {{ d.descripcion }}</span>
        }
        <button
          type="button"
          class="btn sm ghost icon"
          (click)="quitar(d.codigo)"
          [attr.aria-label]="'Quitar ' + d.codigo"
        >
          <svg lucideIcon="trash-2" [size]="15"></svg>
        </button>
      </div>
    }
  `,
  styles: `
    :host {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .resultados {
      max-height: 220px;
      overflow: auto;
    }
    .resultados .list-item {
      width: 100%;
      border: 0;
      background: none;
      text-align: left;
      font: inherit;
      color: inherit;
    }
    .elegido {
      padding: 4px 0;
    }
  `,
})
export class SelectorCie10 {
  private readonly toast = inject(ToastService);
  private readonly consultasApi = inject(ConsultasApi);

  readonly multiple = input(true);
  readonly invalido = input(false);
  readonly idCampo = input('dx');
  readonly seleccion = model<DxSeleccionado[]>([]);

  protected texto = '';
  private readonly consultas = new Subject<string>();
  protected readonly resultados = signal<Cie10[]>([]);
  protected readonly buscando = signal(false);
  protected readonly sinResultados = signal(false);

  constructor() {
    this.consultas
      .pipe(
        debounceTime(300),
        distinctUntilChanged(),
        tap(() => this.sinResultados.set(false)),
        switchMap((q) => {
          if (q.length < 2) return of([] as Cie10[]);
          this.buscando.set(true);
          return this.consultasApi.cie10(q);
        }),
        takeUntilDestroyed(inject(DestroyRef)),
      )
      .subscribe({
        next: (lista) => {
          this.buscando.set(false);
          this.resultados.set(lista);
          this.sinResultados.set(!lista.length && this.texto.trim().length >= 2);
        },
        error: (e: unknown) => {
          this.buscando.set(false);
          this.toast.error(e, 'No se pudo consultar el catálogo CIE-10');
        },
      });
  }

  protected buscar(texto: string) {
    this.texto = texto;
    this.consultas.next(texto.trim());
  }

  protected agregar(dx: Cie10) {
    const actual = this.seleccion();
    if (!actual.some((d) => d.codigo === dx.codigo)) {
      this.seleccion.set(
        this.multiple()
          ? [...actual, { ...dx, es_principal: !actual.length }]
          : [{ ...dx, es_principal: true }],
      );
    }
    this.texto = '';
    this.resultados.set([]);
  }

  protected quitar(codigo: string) {
    const resto = this.seleccion().filter((d) => d.codigo !== codigo);
    if (resto.length && !resto.some((d) => d.es_principal)) {
      resto[0] = { ...resto[0], es_principal: true };
    }
    this.seleccion.set(resto);
  }

  protected marcarPrincipal(codigo: string) {
    this.seleccion.set(this.seleccion().map((d) => ({ ...d, es_principal: d.codigo === codigo })));
  }
}
