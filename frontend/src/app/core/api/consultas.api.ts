import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';
import { Atencion, Cie10, ConMensaje, Consulta, ConsultaIn } from '../models';
import { API, parametros } from './http';

/** ConsultaController: atención especializada (CU-02), catálogo CIE-10 y reporte de visita. */
@Injectable({ providedIn: 'root' })
export class ConsultasApi {
  private readonly http = inject(HttpClient);

  /** Cita, paciente y borrador de la consulta (si existe) con su versión (RNF-4). */
  atencion(idCita: number): Observable<Atencion> {
    return this.http.get<Atencion>(`${API}/citas/${idCita}/atencion`);
  }

  /** Guarda el borrador o firma la consulta; ERR-26 si otra edición cambió la versión. */
  guardar(datos: ConsultaIn) {
    return this.http.post<ConMensaje<Consulta>>(`${API}/consultas`, datos);
  }

  /** Búsqueda por código o descripción (máximo 30). */
  cie10(q: string): Observable<Cie10[]> {
    return this.http
      .get<{ diagnosticos: Cie10[] }>(`${API}/cie10`, { params: parametros({ q }) })
      .pipe(map((r) => r.diagnosticos));
  }

  reportePdf(idConsulta: number): Observable<Blob> {
    return this.http.get(`${API}/consultas/${idConsulta}/reporte.pdf`, { responseType: 'blob' });
  }
}
