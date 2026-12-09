import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';
import {
  EnvioIntegracion,
  Interconsulta,
  InterconsultaDetalle,
  ConMensaje,
  ResultadoFirma,
  ResultadoValoracion,
  ValoracionIn,
} from '../models';
import { API } from './http';

/** InterconsultaController y AltaController: interconsultas de Urgencias (CU-04) y alta conjunta (CU-05). */
@Injectable({ providedIn: 'root' })
export class InterconsultasApi {
  private readonly http = inject(HttpClient);

  /** Nuevas de la especialidad del médico y las asignadas a él que siguen abiertas. */
  bandeja(): Observable<Interconsulta[]> {
    return this.http
      .get<{ interconsultas: Interconsulta[] }>(`${API}/interconsultas`)
      .pipe(map((r) => r.interconsultas));
  }

  detalle(id: number): Observable<InterconsultaDetalle> {
    return this.http.get<InterconsultaDetalle>(`${API}/interconsultas/${id}`);
  }

  /** Toma la interconsulta; ERR-13 si otro especialista ya la tomó. */
  asignar(id: number) {
    return this.http.patch<ConMensaje<Interconsulta & { integracion: EnvioIntegracion }>>(
      `${API}/interconsultas/${id}/asignar`,
      {},
    );
  }

  valorar(id: number, datos: ValoracionIn): Observable<ResultadoValoracion> {
    return this.http.post<ResultadoValoracion>(`${API}/interconsultas/${id}/valoraciones`, datos);
  }

  /** Firma del especialista con la contraseña de su cuenta (RN-11). */
  firmarAlta(id: number, contrasena: string, indicaciones?: string | null): Observable<ResultadoFirma> {
    return this.http.post<ResultadoFirma>(`${API}/interconsultas/${id}/firmas`, {
      contrasena,
      indicaciones: indicaciones || null,
    });
  }
}
