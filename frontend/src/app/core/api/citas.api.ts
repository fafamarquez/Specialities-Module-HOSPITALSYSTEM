import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';
import {
  Cita,
  CitaAgenda,
  ConMensaje,
  DatosPaciente,
  Mensaje,
  NuevaReferencia,
  Paciente,
  Referencia,
  ReferenciaConPaciente,
  Reprogramacion,
} from '../models';
import { API, parametros } from './http';

/** CitaController: pacientes y pases de referencia, citas de primera vez y seguimiento, reprogramación. */
@Injectable({ providedIn: 'root' })
export class CitasApi {
  private readonly http = inject(HttpClient);

  // ---------- pacientes y referencias (Recepción) ----------
  /** Registra o actualiza (por CURP) los datos del paciente. */
  registrarPaciente(datos: DatosPaciente) {
    return this.http.post<ConMensaje<Paciente>>(`${API}/pacientes`, datos);
  }

  /** Búsqueda por CURP, nombre o primer apellido (máximo 50). */
  buscarPacientes(q: string): Observable<Paciente[]> {
    return this.http
      .get<{ pacientes: Paciente[] }>(`${API}/pacientes`, { params: parametros({ q }) })
      .pipe(map((r) => r.pacientes));
  }

  /** Captura del pase físico cuando Medicina General no lo envió por API (CU-17 A1). */
  capturarReferencia(datos: NuevaReferencia): Observable<Referencia> {
    return this.http.post<Referencia>(`${API}/referencias`, datos);
  }

  /** ERR-05 si el folio no existe. */
  referencia(folio: string): Observable<ReferenciaConPaciente> {
    return this.http.get<ReferenciaConPaciente>(`${API}/referencias/${encodeURIComponent(folio)}`);
  }

  // ---------- citas ----------
  /** inicio: ISO local sin zona del bloque elegido (RN-15). */
  agendarPrimeraVez(folio_referencia: string, id_medico: number, inicio: string) {
    return this.http.post<ConMensaje<Cita>>(`${API}/citas/primera-vez`, {
      folio_referencia,
      id_medico,
      inicio,
    });
  }

  /** ERR-10 si el especialista no ha atendido antes al paciente (RN-02). */
  agendarSeguimiento(id_paciente: number, inicio: string) {
    return this.http.post<ConMensaje<Cita>>(`${API}/citas/seguimiento`, { id_paciente, inicio });
  }

  /** Citas del especialista desde hoy (máximo 200). */
  miAgenda(): Observable<CitaAgenda[]> {
    return this.http
      .get<{ citas: CitaAgenda[] }>(`${API}/especialistas/me/agenda`)
      .pipe(map((r) => r.citas));
  }

  cancelar(idCita: number): Observable<Mensaje> {
    return this.http.delete<Mensaje>(`${API}/citas/${idCita}`);
  }

  /** Historial de citas del paciente con sesión (de la más reciente a la más antigua). */
  misCitas(): Observable<Cita[]> {
    return this.http.get<{ citas: Cita[] }>(`${API}/pacientes/me/citas`).pipe(map((r) => r.citas));
  }

  // ---------- enlace público de reprogramación (RN-16) ----------
  /** ERR-11 si el enlace ya se usó o la cita ya empezó. */
  opcionesReprogramacion(token: string): Observable<Reprogramacion> {
    return this.http.get<Reprogramacion>(`${API}/citas/reprogramar/${encodeURIComponent(token)}`);
  }

  reprogramar(token: string, id_medico: number, inicio: string) {
    return this.http.put<ConMensaje<Cita>>(`${API}/citas/reprogramar/${encodeURIComponent(token)}`, {
      id_medico,
      inicio,
    });
  }
}
