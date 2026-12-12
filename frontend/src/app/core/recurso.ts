import { inject, ResourceRef } from '@angular/core';
import { rxResource } from '@angular/core/rxjs-interop';
import { catchError, Observable, of } from 'rxjs';
import { codigoDeError } from './api/api-error';
import { ToastService } from './toast.service';

interface OpcionesRecurso<T, P> {
  /** Parámetros reactivos de la consulta; si devuelve `undefined` la consulta no se ejecuta. */
  params?: () => P | undefined;
  cargar: (params: P) => Observable<T>;
  /** Valor mientras carga o si la consulta falla. */
  inicial: T;
  tituloError?: string;
  /** Si se indica, recibe el error en lugar de mostrar el aviso (para pantallas que lo explican en línea). */
  alFallar?: (error: unknown) => void;
}

/**
 * Recurso de solo lectura alimentado por la API. Si la consulta falla, avisa al usuario y
 * deja el valor inicial, de modo que la vista nunca queda en estado de error sin mensaje.
 * Debe crearse en un contexto de inyección (inicializador de campo o constructor).
 */
export function recurso<T, P = true>(opciones: OpcionesRecurso<T, P>): ResourceRef<T> {
  const toast = inject(ToastService);
  return rxResource<T, P | undefined>({
    params: opciones.params ?? (() => true as P),
    defaultValue: opciones.inicial,
    stream: ({ params }) =>
      opciones.cargar(params as P).pipe(
        catchError((e: unknown) => {
          if (opciones.alFallar) opciones.alFallar(e);
          // Con la sesión expirada (ERR-01) el interceptor ya llevó al usuario al inicio de sesión.
          else if (codigoDeError(e) !== 'ERR-01') {
            toast.error(e, opciones.tituloError ?? 'No se pudo cargar la información');
          }
          return of(opciones.inicial);
        }),
      ),
  });
}
