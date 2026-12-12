import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';
import {
  Cirugia,
  CirugiaDetalle,
  CirugiaPropia,
  ConMensaje,
  Participacion,
  PeriodoCirugias,
  SolicitudQuirofanoIn,
} from '../models';
import { API } from './http';

/** QuirofanoController: solicitud con asignación automática (CU-07) y cirugías del especialista (CU-08). */
@Injectable({ providedIn: 'root' })
export class QuirofanoApi {
  private readonly http = inject(HttpClient);

  /** El sistema asigna sala y horario (RN-09); ERR-18 si no hay espacio en 14 días. */
  solicitar(datos: SolicitudQuirofanoIn) {
    return this.http.post<ConMensaje<Cirugia>>(`${API}/solicitudes-quirofano`, datos);
  }

  misCirugias(periodo: PeriodoCirugias): Observable<CirugiaPropia[]> {
    return this.http
      .get<{ cirugias: CirugiaPropia[] }>(`${API}/especialistas/me/cirugias`, {
        params: { periodo },
      })
      .pipe(map((r) => r.cirugias));
  }

  detalle(idSolicitud: number): Observable<CirugiaDetalle> {
    return this.http.get<CirugiaDetalle>(`${API}/solicitudes-quirofano/${idSolicitud}`);
  }

  /** ERR-20 si la cirugía no admite residentes o el especialista no es docente. */
  resolverParticipacion(
    idParticipacion: number,
    decision: 'ACEPTADA' | 'RECHAZADA',
    comentario?: string | null,
  ) {
    return this.http.patch<ConMensaje<Participacion>>(`${API}/participaciones/${idParticipacion}`, {
      decision,
      comentario: comentario || null,
    });
  }
}
