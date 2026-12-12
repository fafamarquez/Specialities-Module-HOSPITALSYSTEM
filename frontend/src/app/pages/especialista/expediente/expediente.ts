import { Component, computed, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { map, of } from 'rxjs';
import { CitasApi, ConsultasApi, ExpedienteApi, RecetasApi } from '../../../core/api';
import { fechaDe, hoyIso } from '../../../core/fechas';
import {
  CitaAgenda,
  ConsultaExpediente,
  Expediente as ExpedienteClinico,
  RecetaResumen,
  SignosVitales,
} from '../../../core/models';
import { abrirPdf } from '../../../core/pdf';
import { recurso } from '../../../core/recurso';
import { SessionService } from '../../../core/sesion/session.service';
import { ToastService } from '../../../core/toast.service';
import { Cargando } from '../../../shared/cargando';
import { SHARED_PIPES } from '../../../shared/pipes';

type Pestana = 'resumen' | 'consultas' | 'recetas' | 'interconsultas' | 'cirugias';

interface RecetaOrigen extends RecetaResumen {
  origen: string;
}

@Component({
  selector: 'app-expediente',
  imports: [RouterLink, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './expediente.html',
  styleUrl: './expediente.scss',
})
export class Expediente {
  private readonly route = inject(ActivatedRoute);
  private readonly toast = inject(ToastService);
  private readonly expedienteApi = inject(ExpedienteApi);
  private readonly citasApi = inject(CitasApi);
  private readonly consultasApi = inject(ConsultasApi);
  private readonly recetasApi = inject(RecetasApi);
  private readonly nombreUsuario = inject(SessionService).sesion()?.nombre ?? '';

  /** El residente consulta el mismo expediente en modo de solo lectura (CU-13, RN-12). */
  protected readonly soloLectura = !!this.route.snapshot.data['soloLectura'];
  protected readonly pacienteId = toSignal(
    this.route.paramMap.pipe(map((p) => Number(p.get('id')) || 0)),
    { initialValue: 0 },
  );

  protected readonly expediente = recurso({
    params: () => this.pacienteId() || undefined,
    cargar: (id) => this.expedienteApi.expediente(id),
    inicial: null as ExpedienteClinico | null,
    tituloError: 'No se pudo abrir el expediente',
  });
  /** Cita del paciente que puede atenderse hoy (solo especialistas). */
  private readonly agenda = recurso({
    cargar: () => (this.soloLectura ? of([]) : this.citasApi.miAgenda()),
    inicial: [] as CitaAgenda[],
  });
  protected readonly citaHoy = computed(() =>
    this.agenda
      .value()
      .find(
        (c) =>
          c.id_paciente === this.pacienteId() &&
          fechaDe(c.inicio) === hoyIso() &&
          (c.estado === 'PROGRAMADA' || c.estado === 'REASIGNADA'),
      ),
  );
  protected readonly proximaCita = computed(() =>
    this.agenda
      .value()
      .find(
        (c) =>
          c.id_paciente === this.pacienteId() &&
          ['PROGRAMADA', 'REASIGNADA', 'REPROGRAMADA'].includes(c.estado),
      ),
  );

  protected readonly tab = signal<Pestana>('resumen');

  /** Signos vitales más recientes, de consultas o valoraciones. */
  protected readonly ultimosSignos = computed<SignosVitales | null>(() => {
    const exp = this.expediente.value();
    if (!exp) return null;
    const todos = [
      ...exp.consultas.flatMap((c) => c.signos),
      ...exp.interconsultas.flatMap((i) => i.valoraciones.flatMap((v) => v.signos)),
    ];
    return todos.sort((a, b) => b.registrado_en.localeCompare(a.registrado_en))[0] ?? null;
  });
  /** Diagnóstico principal de la consulta firmada más reciente. */
  protected readonly diagnosticoPrincipal = computed(() => {
    const consultas = this.expediente.value()?.consultas ?? [];
    for (const c of consultas) {
      const dx = c.diagnosticos.find((d) => d.es_principal);
      if (dx) return dx;
    }
    return null;
  });
  protected readonly recetas = computed<RecetaOrigen[]>(() => {
    const exp = this.expediente.value();
    if (!exp) return [];
    return [
      ...exp.consultas.flatMap((c) =>
        c.recetas.map((r) => ({ ...r, origen: `Consulta del ${c.fecha.slice(0, 10)}` })),
      ),
      ...exp.interconsultas.flatMap((i) =>
        i.valoraciones.flatMap((v) =>
          v.recetas.map((r) => ({ ...r, origen: `Interconsulta ${i.folio_urgencias}` })),
        ),
      ),
    ].sort((a, b) => b.emitida_en.localeCompare(a.emitida_en));
  });

  /** Las acciones sobre una consulta solo están disponibles para el médico que la registró. */
  protected esMia(c: ConsultaExpediente): boolean {
    return !this.soloLectura && c.medico === this.nombreUsuario;
  }

  protected imc(s: SignosVitales): string {
    const talla = s.talla_cm / 100;
    return talla ? (s.peso_kg / (talla * talla)).toFixed(1) : '-';
  }

  protected reporte(c: ConsultaExpediente) {
    abrirPdf(this.consultasApi.reportePdf(c.id_consulta), this.toast);
  }

  protected pdfReceta(folio: string) {
    abrirPdf(this.recetasApi.pdf(folio), this.toast);
  }
}
