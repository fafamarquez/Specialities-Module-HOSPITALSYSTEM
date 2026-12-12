import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';
import { BorradorReceta, Medicamento, Receta, RecetaEmitida, RecetaIn } from '../models';
import { API, parametros } from './http';

export type OrigenReceta = { id_consulta: number } | { id_valoracion: number };

/** RecetaController: receta electrónica NOM-024 (CU-06, RN-07). */
@Injectable({ providedIn: 'root' })
export class RecetasApi {
  private readonly http = inject(HttpClient);

  /** Búsqueda por nombre o principio activo (máximo 50). */
  medicamentos(q: string): Observable<Medicamento[]> {
    return this.http
      .get<{ medicamentos: Medicamento[] }>(`${API}/medicamentos`, { params: parametros({ q }) })
      .pipe(map((r) => r.medicamentos));
  }

  /** Datos precargados del médico, paciente y diagnóstico, con los faltantes de la NOM-024. */
  borrador(origen: OrigenReceta): Observable<BorradorReceta> {
    return this.http.get<BorradorReceta>(`${API}/recetas/borrador`, {
      params: parametros(origen),
    });
  }

  /** Requiere una consulta firmada o una valoración propia; ERR-16 si faltan datos obligatorios. */
  emitir(datos: RecetaIn): Observable<RecetaEmitida> {
    return this.http.post<RecetaEmitida>(`${API}/recetas`, datos);
  }

  receta(folio: string): Observable<Receta> {
    return this.http.get<Receta>(`${API}/recetas/${encodeURIComponent(folio)}`);
  }

  pdf(folio: string): Observable<Blob> {
    return this.http.get(`${API}/recetas/${encodeURIComponent(folio)}/pdf`, {
      responseType: 'blob',
    });
  }
}
