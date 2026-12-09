import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { map, switchMap } from 'rxjs';
import { AuthApi, mensajeDeError } from '../../core/api';
import { MINUTOS_INACTIVIDAD_SESION } from '../../core/reglas';
import { crearSesion, SessionService } from '../../core/sesion/session.service';

@Component({
  selector: 'app-login',
  imports: [FormsModule, LucideDynamicIcon],
  templateUrl: './login.html',
  styleUrl: './login.scss',
})
export class Login {
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly session = inject(SessionService);
  private readonly authApi = inject(AuthApi);

  protected readonly minutosSesion = MINUTOS_INACTIVIDAD_SESION;
  protected readonly motivo = this.route.snapshot.queryParamMap.get('motivo');
  protected correo = '';
  protected contrasena = '';
  protected readonly enviando = signal(false);
  protected readonly error = signal('');

  protected entrar() {
    const correo = this.correo.trim();
    if (!correo || !this.contrasena) {
      this.error.set('Escribe tu correo institucional y tu contraseña.');
      return;
    }
    this.error.set('');
    this.enviando.set(true);
    this.authApi
      .login(correo, this.contrasena)
      .pipe(
        switchMap(({ token }) => this.authApi.yo(token).pipe(map((yo) => crearSesion(token, yo)))),
      )
      .subscribe({
        next: (sesion) => {
          if (!sesion.roles.length) {
            this.enviando.set(false);
            this.error.set('Tu cuenta no tiene un perfil asignado en el módulo.');
            return;
          }
          this.session.iniciar(sesion);
          const volver = this.route.snapshot.queryParamMap.get('volver');
          const destino =
            volver?.startsWith('/') && !volver.startsWith('/login') ? volver : this.session.inicio();
          this.router.navigateByUrl(destino);
        },
        error: (e: unknown) => {
          this.enviando.set(false);
          this.error.set(mensajeDeError(e));
        },
      });
  }
}
