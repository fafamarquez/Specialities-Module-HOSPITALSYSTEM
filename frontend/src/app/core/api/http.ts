import { HttpParams } from '@angular/common/http';

/**
 * Prefijo de la API del módulo. En desarrollo, `ng serve` reenvía /api al backend Flask (proxy.conf.json);
 * en producción, el servidor web debe publicar el backend bajo la misma ruta.
 */
export const API = '/api';

type Valor = string | number | boolean | null | undefined;

/** Parámetros de consulta sin los valores vacíos. */
export function parametros(valores: Record<string, Valor>): HttpParams {
  let p = new HttpParams();
  for (const [clave, valor] of Object.entries(valores)) {
    if (valor !== null && valor !== undefined && valor !== '') p = p.set(clave, String(valor));
  }
  return p;
}
