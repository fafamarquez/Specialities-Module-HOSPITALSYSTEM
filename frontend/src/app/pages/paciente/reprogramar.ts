import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { CitasApi, codigoDeError, mensajeDeError } from '../../core/api';
import { diaCorto, fechaDe, fechaDiaMes, horaDe } from '../../core/fechas';
import { Cita, Reprogramacion } from '../../core/models';
import { recurso } from '../../core/recurso';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

/** Días con espacio que se ofrecen del médico elegido. */
const DIAS_MOSTRADOS = 8;

/**
 * Reprogramación con el enlace de un solo uso que recibe el paciente por SMS o correo (CU-16, RN-16).
 * Es pública (el token identifica la cita) y se muestra fuera del menú principal, pensada para celular.
 */
@Component({
  selector: 'app-reprogramar',
  imports: [FormsModule, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './reprogramar.html',
  styleUrl: './reprogramar.scss',
})
export class Reprogramar {
  private readonly citasApi = inject(CitasApi);
  private readonly token = inject(ActivatedRoute).snapshot.paramMap.get('token') ?? '';

  /** Motivo por el que el enlace no sirve (ERR-11) u otro error al abrirlo. */
  protected readonly errorEnlace = signal('');
  protected readonly datos = recurso({
    cargar: () => this.citasApi.opcionesReprogramacion(this.token),
    inicial: null as Reprogramacion | null,
    alFallar: (e) => this.errorEnlace.set(mensajeDeError(e)),
  });

  protected readonly idMedico = linkedSignal(() => {
    const d = this.datos.value();
    if (!d) return 0;
    return d.opciones.some((o) => o.id_medico === d.cita.id_medico)
      ? d.cita.id_medico
      : (d.opciones[0]?.id_medico ?? 0);
  });
  protected readonly dias = computed(() => {
    const d = this.datos.value();
    const opcion = d?.opciones.find((o) => o.id_medico === this.idMedico());
    const grupos = new Map<string, string[]>();
    for (const b of opcion?.bloques ?? []) {
      if (b === d?.cita.inicio && opcion?.id_medico === d.cita.id_medico) continue;
      const fecha = fechaDe(b);
      grupos.set(fecha, [...(grupos.get(fecha) ?? []), b]);
    }
    return [...grupos.entries()].slice(0, DIAS_MOSTRADOS).map(([fecha, bloques]) => ({
      fecha,
      diaSemana: diaCorto(fecha),
      ...fechaDiaMes(fecha),
      bloques,
    }));
  });
  protected readonly dia = linkedSignal(() => this.dias()[0]?.fecha ?? '');
  protected readonly bloquesDelDia = computed(
    () => this.dias().find((d) => d.fecha === this.dia())?.bloques ?? [],
  );
  protected readonly bloque = linkedSignal<string, string | null>({
    source: this.dia,
    computation: () => null,
  });
  protected readonly horaDe = horaDe;

  protected readonly guardando = signal(false);
  protected readonly error = signal('');
  protected readonly resultado = signal<(Cita & { mensaje: string }) | null>(null);

  protected reprogramar() {
    const inicio = this.bloque();
    if (!inicio || !this.idMedico()) {
      this.error.set('Selecciona el día y la hora que prefieres.');
      return;
    }
    this.guardando.set(true);
    this.error.set('');
    this.citasApi.reprogramar(this.token, this.idMedico(), inicio).subscribe({
      next: (cita) => {
        this.guardando.set(false);
        this.resultado.set(cita);
      },
      error: (e: unknown) => {
        this.guardando.set(false);
        if (codigoDeError(e) === 'ERR-11') {
          this.errorEnlace.set(mensajeDeError(e));
        } else {
          this.error.set(mensajeDeError(e));
          this.datos.reload();
        }
      },
    });
  }
}
