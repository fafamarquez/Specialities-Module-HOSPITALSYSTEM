import { Component, computed, effect, inject, signal, untracked } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { codigoDeError, ConsultasApi, ExpedienteApi } from '../../../core/api';
import { fechaCorta, fechaDe, hoyIso } from '../../../core/fechas';
import { Atencion, Consulta, Expediente, SignosIn } from '../../../core/models';
import { abrirPdf } from '../../../core/pdf';
import { recurso } from '../../../core/recurso';
import { ToastService } from '../../../core/toast.service';
import { Cargando } from '../../../shared/cargando';
import { SHARED_PIPES } from '../../../shared/pipes';
import { DxSeleccionado, SelectorCie10 } from '../../../shared/selector-cie10';

/** Escala de la gráfica de tendencia (coordenadas del viewBox). */
const GRAFICA = { x0: 30, x1: 270, y0: 20, y1: 90 };

type Campo = 'motivo' | 'nota' | 'peso' | 'talla' | 'ta' | 'principal';

@Component({
  selector: 'app-atencion',
  imports: [RouterLink, FormsModule, LucideDynamicIcon, Cargando, SelectorCie10, ...SHARED_PIPES],
  templateUrl: './atencion.html',
})
export class RegistrarAtencion {
  private readonly toast = inject(ToastService);
  private readonly consultasApi = inject(ConsultasApi);
  private readonly expedienteApi = inject(ExpedienteApi);
  protected readonly idCita = Number(inject(ActivatedRoute).snapshot.paramMap.get('id')) || 0;

  protected readonly atencion = recurso({
    cargar: () => this.consultasApi.atencion(this.idCita),
    inicial: null as Atencion | null,
    tituloError: 'No se pudo abrir la cita',
  });
  /** Historial del paciente: tendencia de signos y detalle del borrador guardado. */
  protected readonly expediente = recurso({
    params: () => this.atencion.value()?.paciente.id_paciente,
    cargar: (id) => this.expedienteApi.expediente(id),
    inicial: null as Expediente | null,
  });

  protected readonly hoy = hoyIso();
  /** Consulta guardada (borrador o firmada) y su versión para el control de concurrencia. */
  protected readonly consulta = signal<Consulta | null>(null);
  private version: number | null = null;
  private precargado = false;

  protected motivo = '';
  protected nota = '';
  protected plan = '';
  protected peso: number | null = null;
  protected talla: number | null = null;
  protected sistolica: number | null = null;
  protected diastolica: number | null = null;
  protected fc: number | null = null;
  protected temp: number | null = null;
  protected readonly diagnosticos = signal<DxSeleccionado[]>([]);

  protected readonly intento = signal<'borrador' | 'firma' | null>(null);
  protected readonly guardando = signal(false);
  protected readonly conflicto = signal(false);

  protected readonly firmada = computed(() => !!this.consulta()?.firmada_en);
  /** Motivo por el que la cita ya no admite cambios, si lo hay. */
  protected readonly bloqueo = computed(() => {
    const a = this.atencion.value();
    if (!a) return '';
    if (this.firmada()) return '';
    if (!['PROGRAMADA', 'REASIGNADA'].includes(a.cita.estado)) {
      return `La cita está ${a.cita.estado.toLowerCase().replaceAll('_', ' ')} y ya no admite registro de atención.`;
    }
    if (fechaDe(a.cita.inicio) > this.hoy) {
      return `La cita es del ${fechaCorta(a.cita.inicio)}; podrás registrar la atención ese día.`;
    }
    return '';
  });

  /** Tendencia de la tensión sistólica en las consultas previas (de la más antigua a la más reciente). */
  protected readonly tendencia = computed(() => {
    const consultas = (this.expediente.value()?.consultas ?? []).slice(0, 6).reverse();
    const puntos = consultas
      .map((c) => ({ fecha: c.fecha, valor: c.signos[0]?.presion_sistolica ?? null }))
      .filter((p): p is { fecha: string; valor: number } => p.valor !== null);
    if (puntos.length < 2) return null;
    const valores = puntos.map((p) => p.valor);
    const min = Math.floor((Math.min(...valores) - 5) / 5) * 5;
    const max = Math.ceil((Math.max(...valores) + 5) / 5) * 5;
    const paso = (GRAFICA.x1 - GRAFICA.x0) / (puntos.length - 1);
    const y = (v: number) => GRAFICA.y1 - ((v - min) / (max - min)) * (GRAFICA.y1 - GRAFICA.y0);
    const trazados = puntos.map((p, i) => ({
      x: GRAFICA.x0 + i * paso,
      y: y(p.valor),
      etiqueta: fechaCorta(p.fecha).slice(0, -5),
    }));
    return {
      puntos: trazados,
      linea: trazados.map((p) => `${p.x},${p.y}`).join(' '),
      max,
      medio: Math.round((min + max) / 2),
      min,
      descripcion: `Tensión sistólica: ${valores.join(', ')} mmHg`,
    };
  });

  constructor() {
    effect(() => {
      const atencion = this.atencion.value();
      const expediente = this.expediente.value();
      const cargando = this.expediente.isLoading();
      untracked(() => this.precargar(atencion, expediente, cargando));
    });
  }

  /** Precarga el borrador guardado (texto desde la cita; signos y diagnósticos desde el expediente). */
  private precargar(a: Atencion | null, expediente: Expediente | null, cargando: boolean) {
    if (!a || this.precargado) return;
    if (!a.consulta) {
      this.precargado = true;
      return;
    }
    const detalle = expediente?.consultas.find((c) => c.id_consulta === a.consulta!.id_consulta);
    if (!detalle && cargando) return;
    this.precargado = true;
    this.consulta.set(a.consulta);
    this.version = a.version;
    this.motivo = a.consulta.motivo;
    this.nota = a.consulta.nota_evolucion;
    this.plan = a.consulta.plan_tratamiento ?? '';
    const s = detalle?.signos[0];
    if (s) {
      this.peso = s.peso_kg;
      this.talla = s.talla_cm;
      this.sistolica = s.presion_sistolica;
      this.diastolica = s.presion_diastolica;
      this.fc = s.frecuencia_cardiaca;
      this.temp = s.temperatura_c;
    }
    this.diagnosticos.set(
      (detalle?.diagnosticos ?? []).map((d) => ({
        codigo: d.codigo_cie10,
        descripcion: d.descripcion,
        es_principal: d.es_principal,
      })),
    );
  }

  protected imc(): string {
    const talla = (this.talla ?? 0) / 100;
    return this.peso && talla ? (this.peso / (talla * talla)).toFixed(1) : '-';
  }

  private hayAlgunSigno(): boolean {
    return [this.peso, this.talla, this.sistolica, this.diastolica, this.fc, this.temp].some(
      (v) => v !== null && v !== undefined && (v as unknown) !== '',
    );
  }

  protected faltantes(firmar: boolean): Campo[] {
    const faltan: Campo[] = [];
    if (!this.motivo.trim()) faltan.push('motivo');
    if (!this.nota.trim()) faltan.push('nota');
    // Si se captura algún signo, peso y talla son obligatorios (el backend los exige juntos).
    if (firmar || this.hayAlgunSigno()) {
      if (!this.peso || this.peso < 0.5 || this.peso > 400) faltan.push('peso');
      if (!this.talla || this.talla < 30 || this.talla > 250) faltan.push('talla');
    }
    if ((this.sistolica === null) !== (this.diastolica === null)) faltan.push('ta');
    if (firmar && !this.diagnosticos().some((d) => d.es_principal)) faltan.push('principal');
    return faltan;
  }

  protected invalido(campo: Campo): boolean {
    const intento = this.intento();
    return !!intento && this.faltantes(intento === 'firma').includes(campo);
  }

  protected guardar(firmar: boolean) {
    const a = this.atencion.value();
    if (!a || this.bloqueo()) return;
    this.intento.set(firmar ? 'firma' : 'borrador');
    if (this.faltantes(firmar).length) {
      this.toast.show(
        'danger',
        'Revisa los campos marcados',
        firmar
          ? 'Para firmar captura motivo, nota, peso, talla y el diagnóstico principal.'
          : 'El motivo y la nota de evolución son obligatorios.',
      );
      return;
    }
    const signos: SignosIn | null = this.hayAlgunSigno()
      ? {
          peso_kg: this.peso!,
          talla_cm: this.talla!,
          presion_sistolica: this.sistolica,
          presion_diastolica: this.diastolica,
          frecuencia_cardiaca: this.fc,
          temperatura_c: this.temp,
        }
      : null;
    this.guardando.set(true);
    this.consultasApi
      .guardar({
        id_cita: this.idCita,
        motivo: this.motivo.trim(),
        nota_evolucion: this.nota.trim(),
        plan_tratamiento: this.plan.trim() || null,
        signos,
        diagnosticos: this.diagnosticos().map((d) => ({
          codigo_cie10: d.codigo,
          es_principal: d.es_principal,
        })),
        firmar,
        version: this.version,
      })
      .subscribe({
        next: (consulta) => {
          this.guardando.set(false);
          this.intento.set(null);
          this.consulta.set(consulta);
          this.version = consulta.version;
          if (firmar) {
            this.toast.show('ok', 'Consulta firmada', 'La nota quedó validada en el expediente.');
          } else {
            this.toast.show('info', 'Borrador guardado', consulta.mensaje);
          }
        },
        error: (e: unknown) => {
          this.guardando.set(false);
          if (codigoDeError(e) === 'ERR-26') this.conflicto.set(true);
          this.toast.error(e, firmar ? 'No se pudo firmar la consulta' : 'No se pudo guardar el borrador');
        },
      });
  }

  /** Tras un conflicto de edición (ERR-26) recarga la versión vigente de la consulta. */
  protected recargar() {
    this.conflicto.set(false);
    this.precargado = false;
    this.consulta.set(null);
    this.version = null;
    this.atencion.reload();
    this.expediente.reload();
  }

  protected reporte() {
    const c = this.consulta();
    if (c) abrirPdf(this.consultasApi.reportePdf(c.id_consulta), this.toast);
  }
}
