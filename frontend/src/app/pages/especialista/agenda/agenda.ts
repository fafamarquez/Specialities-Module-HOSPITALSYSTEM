import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { of } from 'rxjs';
import { AdminApi, CitasApi, ExpedienteApi } from '../../../core/api';
import {
  capitalizar,
  diaCorto,
  fechaLarga,
  hhmm,
  horaDe,
  hoyIso,
  lunesDeSemana,
  minutos,
  parseFecha,
  sumarDias,
  sumarDiasHabiles,
} from '../../../core/fechas';
import { Catalogos, CitaAgenda, Disponibilidad, Expediente, PacienteResumen } from '../../../core/models';
import { recurso } from '../../../core/recurso';
import { HORARIOS_CONSULTA, MINUTOS_BLOQUE, primerNombre } from '../../../core/reglas';
import { SessionService } from '../../../core/sesion/session.service';
import { ToastService } from '../../../core/toast.service';
import { Cargando } from '../../../shared/cargando';
import { SHARED_PIPES } from '../../../shared/pipes';

type TipoCelda = 'libre' | 'SEGUIMIENTO' | 'PRIMERA_VEZ' | 'no-disponible';

interface Celda {
  inicio: string;
  tipo: TipoCelda;
  texto?: string;
}

const DIAS_SEMANA = 5;

@Component({
  selector: 'app-agenda',
  imports: [FormsModule, RouterLink, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './agenda.html',
  styleUrl: './agenda.scss',
})
export class Agenda {
  private readonly toast = inject(ToastService);
  private readonly citasApi = inject(CitasApi);
  private readonly adminApi = inject(AdminApi);
  private readonly expedienteApi = inject(ExpedienteApi);
  private readonly idMedico = inject(SessionService).sesion()?.id_medico ?? 0;
  private readonly pacienteSolicitado =
    Number(inject(ActivatedRoute).snapshot.queryParamMap.get('paciente')) || 0;

  /** Semana inicial: la del día de hoy, o la siguiente si hoy es fin de semana. */
  private readonly lunesBase = lunesDeSemana(sumarDiasHabiles(hoyIso(), 0));
  protected readonly semana = signal(0);
  private readonly lunes = computed(() => sumarDias(this.lunesBase, this.semana() * 7));

  protected readonly catalogos = recurso({
    cargar: () => this.adminApi.catalogos(),
    inicial: null as Catalogos | null,
  });
  protected readonly agenda = recurso({
    cargar: () => this.citasApi.miAgenda(),
    inicial: [] as CitaAgenda[],
    tituloError: 'No se pudo cargar tu agenda',
  });
  protected readonly disponibilidad = recurso({
    params: () => this.lunes(),
    cargar: (desde) => this.adminApi.disponibilidad(this.idMedico, desde, 7),
    inicial: null as Disponibilidad | null,
  });
  protected readonly pacientes = recurso({
    cargar: () => this.expedienteApi.misPacientes(),
    inicial: [] as PacienteResumen[],
  });

  protected readonly dias = computed(() =>
    Array.from({ length: DIAS_SEMANA }, (_, i) => {
      const iso = sumarDias(this.lunes(), i);
      return { iso, corto: diaCorto(iso), num: parseFecha(iso).getDate() };
    }),
  );
  /** Bloques de 30 min del horario de consulta dentro de la jornada del médico (RN-15). */
  protected readonly horas = computed(() => {
    const nombre = this.disponibilidad.value()?.jornada;
    const jornada = this.catalogos.value()?.jornadas.find((j) => j.nombre === nombre);
    if (!jornada) return [];
    const entrada = minutos(jornada.hora_entrada);
    const salida = minutos(jornada.hora_salida);
    const horas: string[] = [];
    for (const h of HORARIOS_CONSULTA) {
      const desde = Math.max(minutos(h.inicio), entrada);
      const hasta = Math.min(minutos(h.fin), salida);
      for (let t = desde; t + MINUTOS_BLOQUE <= hasta; t += MINUTOS_BLOQUE) horas.push(hhmm(t));
    }
    return horas;
  });
  protected readonly rango = computed(() => {
    const dias = this.dias();
    return capitalizar(`${fechaLarga(dias[0].iso)} al ${fechaLarga(dias[dias.length - 1].iso)}`);
  });
  protected readonly cargando = computed(
    () =>
      this.catalogos.isLoading() || this.agenda.isLoading() || this.disponibilidad.isLoading(),
  );
  private readonly libres = computed(() => new Set(this.disponibilidad.value()?.bloques ?? []));
  private readonly ocupadas = computed(() => {
    const mapa = new Map<string, CitaAgenda>();
    for (const c of this.agenda.value()) {
      if (c.estado !== 'CANCELADA') mapa.set(c.inicio.slice(0, 16), c);
    }
    return mapa;
  });

  protected readonly seleccion = signal<string | null>(null);
  protected readonly pacienteId = linkedSignal(() =>
    this.pacientes.value().some((p) => p.id_paciente === this.pacienteSolicitado)
      ? this.pacienteSolicitado
      : 0,
  );
  protected readonly paciente = computed(() =>
    this.pacientes.value().find((p) => p.id_paciente === this.pacienteId()),
  );
  /** Última consulta del paciente elegido (MU-03). */
  protected readonly expediente = recurso({
    params: () => this.pacienteId() || undefined,
    cargar: (id) => (id ? this.expedienteApi.expediente(id) : of(null)),
    inicial: null as Expediente | null,
  });
  protected readonly ultimaConsulta = computed(() => this.expediente.value()?.consultas[0] ?? null);
  protected readonly intento = signal(false);
  protected readonly guardando = signal(false);

  protected celda(fecha: string, hora: string): Celda {
    const inicio = `${fecha}T${hora}:00`;
    const cita = this.ocupadas().get(inicio.slice(0, 16));
    if (cita) {
      const partes = cita.paciente.split(' ');
      return { inicio, tipo: cita.tipo, texto: `${primerNombre(cita.paciente)} ${partes[partes.length - 2] ?? ''}`.trim() };
    }
    return { inicio, tipo: this.libres().has(inicio) ? 'libre' : 'no-disponible' };
  }

  protected elegir(c: Celda) {
    if (c.tipo === 'libre') this.seleccion.set(c.inicio);
  }

  protected textoSeleccion(): string {
    const s = this.seleccion();
    return s
      ? capitalizar(`${fechaLarga(s)}, ${horaDe(s)} h`)
      : 'Selecciona un bloque libre en la agenda';
  }

  protected agendar() {
    this.intento.set(true);
    const inicio = this.seleccion();
    if (!inicio || !this.pacienteId()) {
      this.toast.show('danger', 'Revisa los datos de la cita', 'Elige un bloque libre y el paciente.');
      return;
    }
    this.guardando.set(true);
    this.citasApi.agendarSeguimiento(this.pacienteId(), inicio).subscribe({
      next: (cita) => {
        this.guardando.set(false);
        this.intento.set(false);
        this.toast.show('ok', 'Cita de seguimiento agendada', cita.mensaje);
        this.seleccion.set(null);
        this.agenda.reload();
        this.disponibilidad.reload();
      },
      error: (e: unknown) => {
        this.guardando.set(false);
        this.toast.error(e, 'No se pudo agendar la cita');
        this.disponibilidad.reload();
      },
    });
  }
}
