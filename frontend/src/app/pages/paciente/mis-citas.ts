import { Component, computed, inject, signal } from '@angular/core';
import { LucideDynamicIcon } from '@lucide/angular';
import { CitasApi } from '../../core/api';
import { fechaDiaMes, isoLocal } from '../../core/fechas';
import { Cita, EstadoCita } from '../../core/models';
import { recurso } from '../../core/recurso';
import { primerNombre } from '../../core/reglas';
import { SessionService } from '../../core/sesion/session.service';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

/** Estados de una cita que sigue en pie. */
const ESTADOS_ACTIVOS: readonly EstadoCita[] = ['PROGRAMADA', 'REASIGNADA', 'REPROGRAMADA'];

type FiltroHistorial = 'TODAS' | 'ATENDIDA' | 'NO_ASISTIO' | 'CANCELADA';

/** Citas del paciente (CU-16). La reprogramación se hace con el enlace que recibe por SMS o correo (RN-16). */
@Component({
  selector: 'app-mis-citas',
  imports: [LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './mis-citas.html',
})
export class MisCitas {
  private readonly citasApi = inject(CitasApi);
  private readonly sesion = inject(SessionService).sesion;

  private readonly ahora = isoLocal(new Date());
  protected readonly nombre = computed(() => primerNombre(this.sesion()?.nombre ?? ''));
  protected readonly detalle = computed(() => this.sesion()?.detalle ?? '');

  protected readonly citas = recurso({
    cargar: () => this.citasApi.misCitas(),
    inicial: [] as Cita[],
    tituloError: 'No se pudieron cargar tus citas',
  });

  private esProxima(c: Cita): boolean {
    return c.inicio >= this.ahora && ESTADOS_ACTIVOS.includes(c.estado);
  }

  protected readonly proximas = computed(() =>
    this.citas
      .value()
      .filter((c) => this.esProxima(c))
      .sort((a, b) => a.inicio.localeCompare(b.inicio))
      .map((c) => ({ ...c, ...fechaDiaMes(c.inicio) })),
  );
  protected readonly reasignadas = computed(() =>
    this.proximas().filter((c) => c.estado === 'REASIGNADA'),
  );

  protected readonly filtros: { valor: FiltroHistorial; etiqueta: string }[] = [
    { valor: 'TODAS', etiqueta: 'Todas' },
    { valor: 'ATENDIDA', etiqueta: 'Atendidas' },
    { valor: 'NO_ASISTIO', etiqueta: 'No asistí' },
    { valor: 'CANCELADA', etiqueta: 'Canceladas' },
  ];
  protected readonly filtro = signal<FiltroHistorial>('TODAS');
  protected readonly historial = computed(() =>
    this.citas
      .value()
      .filter((c) => !this.esProxima(c))
      .filter((c) => this.filtro() === 'TODAS' || c.estado === this.filtro()),
  );
}
