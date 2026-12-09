import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';
import {
  CambioResidente,
  Cirugia,
  ConMensaje,
  Evaluacion,
  EvaluacionIn,
  Evaluaciones,
  Mensaje,
  NuevoResidente,
  Participacion,
  ParticipacionConCirugia,
  Residente,
  RolParticipacion,
  Vinculacion,
} from '../models';
import { API } from './http';

/** AcademicoController: residentes y vinculación (CU-11), evaluaciones (CU-12, CU-15) y cirugías (CU-14). */
@Injectable({ providedIn: 'root' })
export class AcademicoApi {
  private readonly http = inject(HttpClient);

  // ---------- docente ----------
  misResidentes(): Observable<Residente[]> {
    return this.http
      .get<{ residentes: Residente[] }>(`${API}/docentes/me/residentes`)
      .pipe(map((r) => r.residentes));
  }

  /** Crea la cuenta del residente y lo vincula al docente con la actividad indicada. */
  crearResidente(datos: NuevoResidente) {
    return this.http.post<ConMensaje<Residente>>(`${API}/residentes`, datos);
  }

  /** ERR-28 si el residente no está bajo la tutela del docente. */
  cambiarResidente(id: number, datos: CambioResidente) {
    return this.http.put<ConMensaje<Residente>>(`${API}/residentes/${id}`, datos);
  }

  bajaResidente(id: number): Observable<Mensaje> {
    return this.http.delete<Mensaje>(`${API}/residentes/${id}`);
  }

  nuevaVinculacion(id: number, actividad: string) {
    return this.http.post<ConMensaje<Vinculacion>>(`${API}/residentes/${id}/vinculaciones`, {
      actividad,
    });
  }

  /** Da acceso de solo lectura a los expedientes de esas consultas (RF-21). */
  vincularConsultas(id: number, ids_consulta: number[]) {
    return this.http.post<ConMensaje<{ vinculadas: number[] }>>(
      `${API}/residentes/${id}/consultas`,
      { ids_consulta },
    );
  }

  /** ERR-27 si la calificación no está entre 0 y 10. */
  evaluar(datos: EvaluacionIn) {
    return this.http.post<ConMensaje<Evaluacion>>(`${API}/evaluaciones`, datos);
  }

  evaluacionesDe(idResidente: number): Observable<Evaluaciones> {
    return this.http.get<Evaluaciones>(`${API}/residentes/${idResidente}/evaluaciones`);
  }

  // ---------- residente ----------
  misEvaluaciones(): Observable<Evaluaciones> {
    return this.http.get<Evaluaciones>(`${API}/residentes/me/evaluaciones`);
  }

  /** Cirugías programadas que admiten residentes; ERR-19 para R1 y R2. */
  cirugiasDisponibles(): Observable<Cirugia[]> {
    return this.http
      .get<{ cirugias: Cirugia[] }>(`${API}/cirugias/disponibles-residentes`)
      .pipe(map((r) => r.cirugias));
  }

  solicitarParticipacion(id_solicitud: number, rol: RolParticipacion) {
    return this.http.post<ConMensaje<Participacion>>(`${API}/participaciones`, {
      id_solicitud,
      rol,
    });
  }

  misParticipaciones(): Observable<ParticipacionConCirugia[]> {
    return this.http
      .get<{ participaciones: ParticipacionConCirugia[] }>(`${API}/residentes/me/participaciones`)
      .pipe(map((r) => r.participaciones));
  }
}
