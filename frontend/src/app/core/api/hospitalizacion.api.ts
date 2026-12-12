import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { ConMensaje, EnvioIntegracion, Honorarios, Orden, OrdenEmitida, OrdenIn } from '../models';
import { API, parametros } from './http';

/** Órdenes de hospitalización (CU-09), alta en piso (RN-11) y honorarios por hospitalización (CU-10). */
@Injectable({ providedIn: 'root' })
export class HospitalizacionApi {
  private readonly http = inject(HttpClient);

  /** ERR-29 si el paciente ya tiene una orden activa (RN-19). */
  emitir(datos: OrdenIn): Observable<OrdenEmitida> {
    return this.http.post<OrdenEmitida>(`${API}/ordenes-hospitalizacion`, datos);
  }

  orden(folio: string): Observable<Orden> {
    return this.http.get<Orden>(`${API}/ordenes-hospitalizacion/${encodeURIComponent(folio)}`);
  }

  /** Solo el especialista que emitió la orden, con la contraseña de su cuenta como firma. */
  altaEnPiso(folio: string, contrasena: string, indicaciones: string) {
    return this.http.post<ConMensaje<Orden & { integracion: EnvioIntegracion }>>(
      `${API}/ordenes-hospitalizacion/${encodeURIComponent(folio)}/alta`,
      { contrasena, indicaciones },
    );
  }

  /** Estancias del periodo (por omisión, del día 1 del mes a hoy) con ciclos, honorarios y cargo de cama. */
  honorarios(desde?: string, hasta?: string): Observable<Honorarios> {
    return this.http.get<Honorarios>(`${API}/especialistas/me/honorarios-hospitalizacion`, {
      params: parametros({ desde, hasta }),
    });
  }
}
