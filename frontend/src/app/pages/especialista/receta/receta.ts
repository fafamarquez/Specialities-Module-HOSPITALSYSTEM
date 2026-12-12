import { Component, computed, DestroyRef, inject, linkedSignal, signal } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { debounceTime, distinctUntilChanged, map, of, Subject, switchMap } from 'rxjs';
import { ExpedienteApi, OrigenReceta, RecetasApi } from '../../../core/api';
import {
  BorradorReceta,
  Expediente,
  Medicamento,
  MedicamentoRecetaIn,
  PacienteResumen,
  RecetaEmitida,
} from '../../../core/models';
import { abrirPdf } from '../../../core/pdf';
import { recurso } from '../../../core/recurso';
import { HORAS_VIGENCIA_CONTROLADA } from '../../../core/reglas';
import { SessionService } from '../../../core/sesion/session.service';
import { ToastService } from '../../../core/toast.service';
import { Cargando } from '../../../shared/cargando';
import { SHARED_PIPES } from '../../../shared/pipes';

const VIAS = ['Oral', 'Intravenosa', 'Intramuscular', 'Subcutánea', 'Sublingual', 'Tópica', 'Inhalada'];

interface Partida extends MedicamentoRecetaIn {
  medicamento: Medicamento;
}

interface OpcionOrigen {
  origen: OrigenReceta;
  titulo: string;
  detalle: string;
  fecha: string;
}

@Component({
  selector: 'app-receta',
  imports: [FormsModule, RouterLink, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './receta.html',
  styleUrl: './receta.scss',
})
export class Receta {
  private readonly toast = inject(ToastService);
  private readonly router = inject(Router);
  private readonly recetasApi = inject(RecetasApi);
  private readonly expedienteApi = inject(ExpedienteApi);
  private readonly sesion = inject(SessionService).sesion;

  protected readonly vias = VIAS;
  protected readonly horasVigencia = HORAS_VIGENCIA_CONTROLADA;

  /** Origen de la receta tomado de la URL: ?consulta=ID o ?valoracion=ID (RN-07). */
  protected readonly origen = toSignal(
    inject(ActivatedRoute).queryParamMap.pipe(
      map((q): OrigenReceta | null => {
        const consulta = Number(q.get('consulta'));
        const valoracion = Number(q.get('valoracion'));
        if (consulta) return { id_consulta: consulta };
        if (valoracion) return { id_valoracion: valoracion };
        return null;
      }),
    ),
    { initialValue: null },
  );

  // ---------- elección del origen ----------
  protected readonly pacientes = recurso({
    params: () => (this.origen() ? undefined : true),
    cargar: () => this.expedienteApi.misPacientes(),
    inicial: [] as PacienteResumen[],
  });
  protected readonly pacienteId = signal(0);
  protected readonly expediente = recurso({
    params: () => this.pacienteId() || undefined,
    cargar: (id) => (id ? this.expedienteApi.expediente(id) : of(null)),
    inicial: null as Expediente | null,
  });
  /** Consultas firmadas y valoraciones del médico, de la más reciente a la más antigua. */
  protected readonly opciones = computed<OpcionOrigen[]>(() => {
    const exp = this.expediente.value();
    const sesion = this.sesion();
    if (!exp || !sesion) return [];
    const consultas = exp.consultas
      .filter((c) => c.firmada_en && c.medico === sesion.nombre)
      .map((c) => ({
        origen: { id_consulta: c.id_consulta },
        titulo: `Consulta: ${c.motivo}`,
        detalle: c.diagnosticos.find((d) => d.es_principal)?.descripcion ?? c.especialidad,
        fecha: c.fecha,
      }));
    const valoraciones = exp.interconsultas
      .filter((i) => i.id_medico === sesion.id_medico)
      .flatMap((i) =>
        i.valoraciones.map((v) => ({
          origen: { id_valoracion: v.id_valoracion },
          titulo: `Valoración de la interconsulta ${i.folio_urgencias}`,
          detalle: v.valoracion,
          fecha: v.registrada_en,
        })),
      );
    return [...consultas, ...valoraciones].sort((a, b) => b.fecha.localeCompare(a.fecha));
  });

  protected elegirOrigen(o: OrigenReceta) {
    this.router.navigate([], {
      queryParams: 'id_consulta' in o ? { consulta: o.id_consulta } : { valoracion: o.id_valoracion },
    });
  }

  protected cambiarOrigen() {
    this.nuevaReceta();
    this.router.navigate([], { queryParams: {} });
  }

  // ---------- receta ----------
  protected readonly borrador = recurso({
    params: () => this.origen() ?? undefined,
    cargar: (origen) => this.recetasApi.borrador(origen),
    inicial: null as BorradorReceta | null,
    tituloError: 'No se pudieron cargar los datos de la receta',
  });

  protected busqueda = '';
  private readonly textoBusqueda = new Subject<string>();
  protected readonly resultados = signal<Medicamento[]>([]);
  protected readonly buscando = signal(false);
  protected readonly medicamento = signal<Medicamento | null>(null);
  protected dosis = '';
  protected via = VIAS[0];
  protected frecuencia = '';
  protected duracion: number | null = null;
  protected cantidad: number | null = 1;
  protected indicaciones = '';
  protected readonly partidas = linkedSignal<OrigenReceta | null, Partida[]>({
    source: this.origen,
    computation: () => [],
  });
  protected readonly controlada = computed(() =>
    this.partidas().some((p) => p.medicamento.es_controlado),
  );
  protected readonly intentoPartida = signal(false);
  protected readonly emitiendo = signal(false);
  protected readonly emitida = linkedSignal<OrigenReceta | null, RecetaEmitida | null>({
    source: this.origen,
    computation: () => null,
  });

  constructor() {
    this.textoBusqueda
      .pipe(
        debounceTime(300),
        distinctUntilChanged(),
        switchMap((q) => {
          if (q.length < 2) return of([] as Medicamento[]);
          this.buscando.set(true);
          return this.recetasApi.medicamentos(q);
        }),
        takeUntilDestroyed(inject(DestroyRef)),
      )
      .subscribe({
        next: (lista) => {
          this.buscando.set(false);
          this.resultados.set(lista);
        },
        error: (e: unknown) => {
          this.buscando.set(false);
          this.toast.error(e, 'No se pudo consultar el catálogo de medicamentos');
        },
      });
  }

  protected buscar(texto: string) {
    this.busqueda = texto;
    this.textoBusqueda.next(texto.trim());
  }

  protected elegirMedicamento(m: Medicamento) {
    this.medicamento.set(m);
    this.busqueda = '';
    this.resultados.set([]);
  }

  protected partidaInvalida(campo: 'medicamento' | 'dosis' | 'frecuencia' | 'duracion' | 'cantidad'): boolean {
    if (!this.intentoPartida()) return false;
    switch (campo) {
      case 'medicamento':
        return !this.medicamento();
      case 'dosis':
        return !this.dosis.trim();
      case 'frecuencia':
        return !this.frecuencia.trim();
      case 'duracion':
        return !Number.isInteger(this.duracion) || this.duracion! < 1;
      case 'cantidad':
        return !Number.isInteger(this.cantidad) || this.cantidad! < 1;
    }
  }

  protected agregar() {
    this.intentoPartida.set(true);
    const m = this.medicamento();
    const invalida = (['medicamento', 'dosis', 'frecuencia', 'duracion', 'cantidad'] as const).some(
      (c) => this.partidaInvalida(c),
    );
    if (!m || invalida) {
      this.toast.show(
        'danger',
        'Completa los datos del medicamento',
        'Medicamento, dosis, frecuencia, días de tratamiento y cantidad son obligatorios.',
      );
      return;
    }
    if (this.partidas().some((p) => p.id_medicamento === m.id_medicamento)) {
      this.toast.show('warn', 'Medicamento repetido', `${m.nombre} ya está en la receta.`);
      return;
    }
    this.partidas.update((lista) => [
      ...lista,
      {
        medicamento: m,
        id_medicamento: m.id_medicamento,
        dosis: this.dosis.trim(),
        via_administracion: this.via,
        frecuencia: this.frecuencia.trim(),
        duracion_dias: this.duracion!,
        cantidad: this.cantidad!,
      },
    ]);
    this.intentoPartida.set(false);
    this.medicamento.set(null);
    this.dosis = '';
    this.frecuencia = '';
    this.duracion = null;
    this.cantidad = 1;
  }

  protected quitar(i: number) {
    this.partidas.update((p) => p.filter((_, idx) => idx !== i));
  }

  protected emitir() {
    const origen = this.origen();
    if (!origen) return;
    if (!this.partidas().length) {
      this.toast.show('danger', 'La receta está vacía', 'Agrega al menos un medicamento antes de emitirla.');
      return;
    }
    this.emitiendo.set(true);
    this.recetasApi
      .emitir({
        ...origen,
        medicamentos: this.partidas().map(({ medicamento: _, ...p }) => p),
        indicaciones: this.indicaciones.trim() || null,
      })
      .subscribe({
        next: (receta) => {
          this.emitiendo.set(false);
          this.emitida.set(receta);
          this.toast.show('ok', `Receta ${receta.folio} emitida`, receta.mensaje);
          if (!receta.integracion.enviado) {
            this.toast.show(
              'warn',
              'Farmacia no recibió la receta',
              'La receta quedó emitida; el envío se reintentará.',
            );
          }
        },
        error: (e: unknown) => {
          this.emitiendo.set(false);
          this.toast.error(e, 'No se pudo emitir la receta');
        },
      });
  }

  protected pdf() {
    const r = this.emitida();
    if (r) abrirPdf(this.recetasApi.pdf(r.folio), this.toast);
  }

  protected nuevaReceta() {
    this.emitida.set(null);
    this.partidas.set([]);
    this.indicaciones = '';
  }
}
