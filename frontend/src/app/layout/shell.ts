import { Component, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { catchError, filter, forkJoin, map, of } from 'rxjs';
import { InterconsultasApi, QuirofanoApi } from '../core/api';
import { MINUTOS_INACTIVIDAD_SESION } from '../core/reglas';
import { SessionService } from '../core/sesion/session.service';
import { ToastService } from '../core/toast.service';
import { InicialesPipe } from '../shared/pipes';
import { Contadores, NAVEGACION } from './navegacion';

const SIN_PENDIENTES: Contadores = { interconsultas: 0, residentesPendientes: 0 };

function temaOscuroInicial(): boolean {
  const tema = document.documentElement.getAttribute('data-theme');
  if (tema) return tema === 'dark';
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ?? false;
}

@Component({
  selector: 'app-shell',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, FormsModule, LucideDynamicIcon, InicialesPipe],
  templateUrl: './shell.html',
  styleUrl: './shell.scss',
})
export class Shell {
  protected readonly session = inject(SessionService);
  protected readonly toast = inject(ToastService);
  private readonly router = inject(Router);
  private readonly interconsultasApi = inject(InterconsultasApi);
  private readonly quirofanoApi = inject(QuirofanoApi);

  protected readonly minutosSesion = MINUTOS_INACTIVIDAD_SESION;
  protected readonly menuAbierto = signal(false);
  protected readonly oscuro = signal(temaOscuroInicial());
  protected readonly contadores = signal<Contadores>(SIN_PENDIENTES);
  protected busqueda = '';

  protected readonly navegacion = computed(() =>
    this.session.roles().flatMap((rol) => NAVEGACION[rol]),
  );
  /** La búsqueda de pacientes solo aplica al personal médico con acceso a expedientes. */
  protected readonly rutaBusqueda = computed(() =>
    this.session.tieneRol('especialista')
      ? '/especialista/pacientes'
      : this.session.tieneRol('residente')
        ? '/residente/expedientes'
        : null,
  );

  constructor() {
    this.router.events
      .pipe(
        filter((e) => e instanceof NavigationEnd),
        takeUntilDestroyed(),
      )
      .subscribe(() => {
        this.menuAbierto.set(false);
        this.actualizarContadores();
      });
  }

  protected buscar() {
    const ruta = this.rutaBusqueda();
    const q = this.busqueda.trim();
    if (!ruta) return;
    this.router.navigate([ruta], { queryParams: q ? { q } : {} });
    this.busqueda = '';
  }

  protected alternarTema() {
    this.oscuro.update((v) => !v);
    document.documentElement.setAttribute('data-theme', this.oscuro() ? 'dark' : 'light');
  }

  /** Interconsultas abiertas y solicitudes de residentes por resolver (solo especialistas). */
  private actualizarContadores() {
    if (!this.session.tieneRol('especialista')) return;
    forkJoin({
      interconsultas: this.interconsultasApi.bandeja().pipe(map((l) => l.length)),
      residentesPendientes: this.quirofanoApi
        .misCirugias('futuras')
        .pipe(map((l) => l.reduce((total, c) => total + c.residentes_pendientes, 0))),
    })
      .pipe(catchError(() => of(SIN_PENDIENTES)))
      .subscribe((c) => this.contadores.set(c));
  }
}
