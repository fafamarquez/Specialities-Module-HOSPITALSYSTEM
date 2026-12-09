import { inject } from '@angular/core';
import {
  ActivatedRouteSnapshot,
  CanActivateFn,
  Router,
  RouterStateSnapshot,
} from '@angular/router';
import { Rol } from '../models';
import { SessionService } from './session.service';

/** Exige sesión iniciada; si no la hay, envía al inicio de sesión y recuerda la ruta pedida. */
export function autenticadoGuard(_ruta: ActivatedRouteSnapshot, estado: RouterStateSnapshot) {
  const sesion = inject(SessionService);
  return (
    sesion.autenticado() ||
    inject(Router).createUrlTree(['/login'], { queryParams: { volver: estado.url } })
  );
}

/** Control de acceso basado en roles (RNF-1). Sin el rol, regresa a la pantalla de inicio del usuario. */
export function rolGuard(rol: Rol): CanActivateFn {
  return () => {
    const sesion = inject(SessionService);
    return sesion.tieneRol(rol) || inject(Router).parseUrl(sesion.inicio());
  };
}

/** Impide abrir el inicio de sesión cuando ya hay una sesión activa. */
export const invitadoGuard: CanActivateFn = () => {
  const sesion = inject(SessionService);
  return !sesion.autenticado() || inject(Router).parseUrl(sesion.inicio());
};
