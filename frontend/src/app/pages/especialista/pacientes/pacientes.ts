import { Component, computed, inject, input, linkedSignal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { of } from 'rxjs';
import { CitasApi, ExpedienteApi } from '../../../core/api';
import { CitaAgenda, PacienteResumen } from '../../../core/models';
import { recurso } from '../../../core/recurso';
import { Cargando } from '../../../shared/cargando';
import { SHARED_PIPES } from '../../../shared/pipes';

const ACTIVAS = ['PROGRAMADA', 'REASIGNADA', 'REPROGRAMADA'];

@Component({
  selector: 'app-pacientes',
  imports: [RouterLink, FormsModule, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './pacientes.html',
})
export class Pacientes {
  /** Vista del residente: expedientes de las consultas vinculadas, en solo lectura (CU-13). */
  readonly soloLectura = input(false);

  private readonly router = inject(Router);
  private readonly expedienteApi = inject(ExpedienteApi);
  private readonly citasApi = inject(CitasApi);
  private readonly consulta = toSignal(inject(ActivatedRoute).queryParamMap);

  protected readonly pacientes = recurso({
    params: () => ({ soloLectura: this.soloLectura() }),
    cargar: ({ soloLectura }) =>
      soloLectura ? this.expedienteApi.pacientesResidente() : this.expedienteApi.misPacientes(),
    inicial: [] as PacienteResumen[],
    tituloError: 'No se pudo cargar la lista de pacientes',
  });
  /** Próxima cita de cada paciente (solo el especialista tiene agenda). */
  protected readonly agenda = recurso({
    params: () => ({ soloLectura: this.soloLectura() }),
    cargar: ({ soloLectura }) => (soloLectura ? of([]) : this.citasApi.miAgenda()),
    inicial: [] as CitaAgenda[],
  });
  protected readonly proximaCita = computed(() => {
    const mapa = new Map<number, CitaAgenda>();
    for (const c of this.agenda.value()) {
      if (ACTIVAS.includes(c.estado) && !mapa.has(c.id_paciente)) mapa.set(c.id_paciente, c);
    }
    return mapa;
  });

  /** Texto de búsqueda; también llega desde la búsqueda de la barra superior (?q=). */
  protected readonly q = linkedSignal(() => this.consulta()?.get('q') ?? '');

  protected readonly lista = computed(() => {
    const q = this.q().trim().toLowerCase();
    return this.pacientes
      .value()
      .filter((p) => !q || p.nombre.toLowerCase().includes(q) || p.curp.toLowerCase().includes(q));
  });

  protected abrir(id: number) {
    this.router.navigate([
      this.soloLectura() ? '/residente/expediente' : '/especialista/expediente',
      id,
    ]);
  }
}
