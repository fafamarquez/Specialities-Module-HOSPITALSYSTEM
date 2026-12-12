import { Component, computed, inject } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { map } from 'rxjs';
import { CitasApi, HospitalizacionApi, InterconsultasApi, QuirofanoApi } from '../../../core/api';
import { diasEntre, fechaDe, hoyIso, saludo } from '../../../core/fechas';
import { CitaAgenda, CirugiaPropia, EstanciaHonorarios, Interconsulta } from '../../../core/models';
import { recurso } from '../../../core/recurso';
import { SessionService } from '../../../core/sesion/session.service';
import { Cargando } from '../../../shared/cargando';
import { SHARED_PIPES } from '../../../shared/pipes';

/** Estados con los que la cita todavía puede atenderse. */
const POR_ATENDER = ['PROGRAMADA', 'REASIGNADA'];

@Component({
  selector: 'app-panel-especialista',
  imports: [RouterLink, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './panel.html',
})
export class PanelEspecialista {
  protected readonly router = inject(Router);
  private readonly citasApi = inject(CitasApi);
  private readonly interconsultasApi = inject(InterconsultasApi);
  private readonly quirofanoApi = inject(QuirofanoApi);
  private readonly hospitalizacionApi = inject(HospitalizacionApi);
  private readonly sesion = inject(SessionService).sesion;

  protected readonly hoy = hoyIso();
  protected readonly titulo = `${saludo()}, ${this.sesion()?.nombre ?? ''}`;

  protected readonly agenda = recurso({
    cargar: () => this.citasApi.miAgenda(),
    inicial: [] as CitaAgenda[],
    tituloError: 'No se pudo cargar tu agenda',
  });
  protected readonly interconsultas = recurso({
    cargar: () => this.interconsultasApi.bandeja(),
    inicial: [] as Interconsulta[],
  });
  protected readonly cirugias = recurso({
    cargar: () => this.quirofanoApi.misCirugias('futuras'),
    inicial: [] as CirugiaPropia[],
  });
  /** Estancias abiertas: las que siguen en curso dentro del periodo por omisión (mes actual). */
  protected readonly internados = recurso({
    cargar: () =>
      this.hospitalizacionApi.honorarios().pipe(map((h) => h.estancias.filter((e) => e.en_curso))),
    inicial: [] as EstanciaHonorarios[],
  });

  /** Día que se muestra: hoy, o el siguiente día con citas activas. */
  protected readonly diaAgenda = computed(() => {
    const activas = this.agenda.value().filter((c) => c.estado !== 'CANCELADA');
    if (activas.some((c) => fechaDe(c.inicio) === this.hoy)) return this.hoy;
    return activas[0] ? fechaDe(activas[0].inicio) : this.hoy;
  });
  protected readonly esHoy = computed(() => this.diaAgenda() === this.hoy);
  protected readonly citas = computed(() =>
    this.agenda
      .value()
      .filter((c) => fechaDe(c.inicio) === this.diaAgenda() && c.estado !== 'CANCELADA'),
  );
  protected readonly atendidas = computed(
    () => this.citas().filter((c) => c.estado === 'ATENDIDA').length,
  );
  protected readonly primeraVez = computed(
    () => this.citas().filter((c) => c.tipo === 'PRIMERA_VEZ').length,
  );
  protected readonly porAtender = computed(
    () => this.citas().filter((c) => POR_ATENDER.includes(c.estado)).length,
  );
  protected readonly nuevas = computed(
    () => this.interconsultas.value().filter((i) => i.estado === 'NUEVA').length,
  );
  protected readonly programadas = computed(() =>
    this.cirugias
      .value()
      .filter((c) => c.programacion)
      .sort((a, b) => a.programacion!.inicio.localeCompare(b.programacion!.inicio)),
  );
  protected readonly conSolicitudes = computed(() =>
    this.cirugias.value().filter((c) => c.residentes_pendientes > 0),
  );

  protected atendible(c: CitaAgenda): boolean {
    return POR_ATENDER.includes(c.estado) && fechaDe(c.inicio) <= this.hoy;
  }

  protected diasEstancia(e: EstanciaHonorarios): number {
    return Math.max(1, diasEntre(e.ingreso, this.hoy));
  }
}
