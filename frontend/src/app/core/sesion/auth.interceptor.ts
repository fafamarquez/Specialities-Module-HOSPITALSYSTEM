import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, from, Observable, switchMap, throwError } from 'rxjs';
import { aApiError, ApiError } from '../api/api-error';
import { API } from '../api/http';
import { SessionService } from './session.service';

/** Los errores de descargas (PDF) llegan como Blob: se lee el JSON del cuerpo antes de convertirlos. */
function normalizar(e: HttpErrorResponse): Observable<ApiError> {
  if (e.error instanceof Blob && e.error.type.includes('json')) {
    return from(e.error.text()).pipe(
      switchMap((texto) => {
        let cuerpo: unknown = null;
        try {
          cuerpo = JSON.parse(texto);
        } catch {
          // cuerpo no válido: se usa el mensaje genérico
        }
        return [aApiError(new HttpErrorResponse({ error: cuerpo, status: e.status, url: e.url ?? undefined }))];
      }),
    );
  }
  return from([aApiError(e)]);
}

/**
 * Agrega el JWT a las peticiones de la API, convierte las respuestas de error en ApiError y cierra la
 * sesión si el backend la rechaza por expirada (ERR-01).
 */
export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const sesion = inject(SessionService);
  const token = sesion.token();
  const peticion =
    token && req.url.startsWith(API) && !req.headers.has('Authorization')
      ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } })
      : req;
  return next(peticion).pipe(
    catchError((e: unknown) => {
      if (!(e instanceof HttpErrorResponse)) return throwError(() => e);
      return normalizar(e).pipe(
        switchMap((error) => {
          if (error.codigo === 'ERR-01' && sesion.autenticado() && peticion.headers.has('Authorization')) {
            sesion.cerrar('expirada');
          }
          return throwError(() => error);
        }),
      );
    }),
  );
};
