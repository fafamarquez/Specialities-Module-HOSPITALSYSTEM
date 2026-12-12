import { HttpClient, HttpHeaders } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { LoginRespuesta, RefreshRespuesta, Yo } from '../models';
import { API } from './http';

/** AuthController: inicio de sesión con JWT y renovación del token. */
@Injectable({ providedIn: 'root' })
export class AuthApi {
  private readonly http = inject(HttpClient);

  login(correo: string, contrasena: string): Observable<LoginRespuesta> {
    return this.http.post<LoginRespuesta>(`${API}/auth/login`, { correo, contrasena });
  }

  /** Datos de la cuenta y su perfil (médico, residente o paciente). Acepta un token aún no guardado. */
  yo(token?: string): Observable<Yo> {
    const headers = token ? new HttpHeaders({ Authorization: `Bearer ${token}` }) : undefined;
    return this.http.get<Yo>(`${API}/auth/yo`, { headers });
  }

  refresh(): Observable<RefreshRespuesta> {
    return this.http.post<RefreshRespuesta>(`${API}/auth/refresh`, {});
  }
}
