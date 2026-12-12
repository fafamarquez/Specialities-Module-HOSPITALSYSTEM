import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';
import { Expediente, PacienteResumen } from '../models';
import { API, parametros } from './http';

/** ExpedienteController: pacientes del especialista o del residente y expediente clínico (CU-01, CU-13). */
@Injectable({ providedIn: 'root' })
export class ExpedienteApi {
  private readonly http = inject(HttpClient);

  /** Pacientes con citas, interconsultas, cirugías u órdenes del especialista. */
  misPacientes(q = ''): Observable<PacienteResumen[]> {
    return this.http
      .get<{ pacientes: PacienteResumen[] }>(`${API}/especialistas/me/pacientes`, {
        params: parametros({ q }),
      })
      .pipe(map((r) => r.pacientes));
  }

  /** Pacientes de las consultas vinculadas al residente (RN-12). */
  pacientesResidente(q = ''): Observable<PacienteResumen[]> {
    return this.http
      .get<{ pacientes: PacienteResumen[] }>(`${API}/residentes/me/pacientes`, {
        params: parametros({ q }),
      })
      .pipe(map((r) => r.pacientes));
  }

  /** ERR-02 si el paciente no está bajo la atención del usuario; solo_lectura para residentes. */
  expediente(idPaciente: number): Observable<Expediente> {
    return this.http.get<Expediente>(`${API}/pacientes/${idPaciente}/expediente`);
  }
}
