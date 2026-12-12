import { Injectable, signal } from '@angular/core';
import { mensajeDeError } from './api/api-error';

export interface Toast {
  id: number;
  tipo: 'ok' | 'warn' | 'danger' | 'info';
  titulo: string;
  mensaje?: string;
}

const DURACION_MS = 4500;

/** Avisos breves de confirmación, advertencia o error (RNF-7). */
@Injectable({ providedIn: 'root' })
export class ToastService {
  private readonly lista = signal<Toast[]>([]);
  readonly toasts = this.lista.asReadonly();
  private seq = 0;

  show(tipo: Toast['tipo'], titulo: string, mensaje?: string) {
    const id = ++this.seq;
    this.lista.update((t) => [...t, { id, tipo, titulo, mensaje }]);
    setTimeout(() => this.dismiss(id), DURACION_MS);
  }

  /** Muestra un error de la API con un mensaje comprensible para el usuario. */
  error(error: unknown, titulo = 'No se pudo completar la operación') {
    this.show('danger', titulo, mensajeDeError(error));
  }

  dismiss(id: number) {
    this.lista.update((t) => t.filter((x) => x.id !== id));
  }
}
