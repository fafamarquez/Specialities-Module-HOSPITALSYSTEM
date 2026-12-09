import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';
import {
  Ausencia,
  CambioEspecialidad,
  CambioMedico,
  Catalogos,
  ConMensaje,
  Disponibilidad,
  Especialidad,
  Medico,
  Mensaje,
  NuevaAusencia,
  NuevaEspecialidad,
  NuevoMedico,
  NuevoProcedimiento,
  Procedimiento,
  ResultadoAusencia,
  TarifaCama,
  TarifaConsulta,
  TarifaHospitalizacion,
  TarifaProcedimiento,
} from '../models';
import { API, parametros } from './http';

/** AdminController: especialidades y tarifas (CU-18), médicos (CU-19), disponibilidad (CU-20) y catálogos. */
@Injectable({ providedIn: 'root' })
export class AdminApi {
  private readonly http = inject(HttpClient);

  // ---------- especialidades y tarifas ----------
  especialidades(): Observable<Especialidad[]> {
    return this.http
      .get<{ especialidades: Especialidad[] }>(`${API}/especialidades`)
      .pipe(map((r) => r.especialidades));
  }

  crearEspecialidad(datos: NuevaEspecialidad) {
    return this.http.post<ConMensaje<Omit<Especialidad, 'tarifa_vigente' | 'tarifa_desde'>>>(
      `${API}/especialidades`,
      datos,
    );
  }

  cambiarEspecialidad(id: number, datos: CambioEspecialidad) {
    return this.http.put<ConMensaje<Omit<Especialidad, 'tarifa_vigente' | 'tarifa_desde'>>>(
      `${API}/especialidades/${id}`,
      datos,
    );
  }

  /** Baja lógica (RN-18); ERR-24 si hay compromisos futuros, ERR-30 si se rompe el mínimo del catálogo. */
  deshabilitarEspecialidad(id: number): Observable<Mensaje> {
    return this.http.delete<Mensaje>(`${API}/especialidades/${id}`);
  }

  nuevaTarifaConsulta(id: number, monto: number, vigente_desde: string) {
    return this.http.post<ConMensaje<TarifaConsulta>>(`${API}/especialidades/${id}/tarifas`, {
      monto,
      vigente_desde,
    });
  }

  nuevaTarifaHospitalizacion(id: number, monto_ciclo: number, vigente_desde: string) {
    return this.http.post<ConMensaje<TarifaHospitalizacion>>(
      `${API}/especialidades/${id}/tarifa-hospitalizacion`,
      { monto_ciclo, vigente_desde },
    );
  }

  tarifasCama(): Observable<TarifaCama[]> {
    return this.http
      .get<{ tarifas: TarifaCama[] }>(`${API}/tarifas-cama`)
      .pipe(map((r) => r.tarifas));
  }

  nuevaTarifaCama(monto_dia: number, vigente_desde: string) {
    return this.http.post<ConMensaje<TarifaCama>>(`${API}/tarifas-cama`, {
      monto_dia,
      vigente_desde,
    });
  }

  procedimientos(): Observable<Procedimiento[]> {
    return this.http
      .get<{ procedimientos: Procedimiento[] }>(`${API}/procedimientos`)
      .pipe(map((r) => r.procedimientos));
  }

  crearProcedimiento(datos: NuevoProcedimiento) {
    return this.http.post<ConMensaje<Omit<Procedimiento, 'tarifa_vigente'>>>(
      `${API}/procedimientos`,
      datos,
    );
  }

  nuevaTarifaProcedimiento(id: number, monto: number, vigente_desde: string) {
    return this.http.post<ConMensaje<TarifaProcedimiento>>(
      `${API}/procedimientos/${id}/tarifas`,
      { monto, vigente_desde },
    );
  }

  // ---------- médicos ----------
  /** Médicos (por omisión solo los activos). */
  medicos(filtro: { id_especialidad?: number | null; activos?: boolean } = {}): Observable<Medico[]> {
    const params = parametros({
      id_especialidad: filtro.id_especialidad,
      activos: filtro.activos === false ? '0' : '1',
    });
    return this.http.get<{ medicos: Medico[] }>(`${API}/medicos`, { params }).pipe(map((r) => r.medicos));
  }

  medico(id: number): Observable<Medico> {
    return this.http.get<Medico>(`${API}/medicos/${id}`);
  }

  crearMedico(datos: NuevoMedico) {
    return this.http.post<ConMensaje<Medico>>(`${API}/medicos`, datos);
  }

  /** ERR-24 si el cambio de jornada deja fuera citas futuras. */
  cambiarMedico(id: number, datos: CambioMedico) {
    return this.http.put<ConMensaje<Medico>>(`${API}/medicos/${id}`, datos);
  }

  bajaMedico(id: number): Observable<Mensaje> {
    return this.http.delete<Mensaje>(`${API}/medicos/${id}`);
  }

  // ---------- disponibilidad ----------
  ausencias(idMedico: number): Observable<Ausencia[]> {
    return this.http
      .get<{ ausencias: Ausencia[] }>(`${API}/medicos/${idMedico}/ausencias`)
      .pipe(map((r) => r.ausencias));
  }

  /** Registra la ausencia y reasigna las citas afectadas (RN-03); devuelve el resumen (MSG-12). */
  registrarAusencia(idMedico: number, datos: NuevaAusencia): Observable<ResultadoAusencia> {
    return this.http.post<ResultadoAusencia>(`${API}/medicos/${idMedico}/ausencias`, datos);
  }

  /** Bloques libres de 30 min del médico desde una fecha (RN-15). */
  disponibilidad(idMedico: number, desde?: string, dias = 14): Observable<Disponibilidad> {
    return this.http.get<Disponibilidad>(`${API}/medicos/${idMedico}/disponibilidad`, {
      params: parametros({ desde, dias }),
    });
  }

  catalogos(): Observable<Catalogos> {
    return this.http.get<Catalogos>(`${API}/catalogos`);
  }
}
