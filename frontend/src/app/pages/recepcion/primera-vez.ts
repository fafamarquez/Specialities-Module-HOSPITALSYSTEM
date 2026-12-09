import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { LucideDynamicIcon } from '@lucide/angular';
import { of } from 'rxjs';
import { AdminApi, CitasApi, codigoDeError, mensajeDeError } from '../../core/api';
import { capitalizar, diasEntre, fechaDe, fechaLarga, horaDe, hoyIso } from '../../core/fechas';
import {
  Cita,
  DatosPaciente,
  Disponibilidad,
  Especialidad,
  Medico,
  Paciente,
  ReferenciaConPaciente,
  Sexo,
} from '../../core/models';
import { recurso } from '../../core/recurso';
import { DIAS_VIGENCIA_REFERENCIA, nombreCompleto, PATRONES } from '../../core/reglas';
import { ToastService } from '../../core/toast.service';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

/** Días con espacio que se muestran del médico elegido (de los 14 que consulta el backend). */
const DIAS_MOSTRADOS = 5;

type CampoCaptura =
  | 'folio'
  | 'especialidad'
  | 'medicoGeneral'
  | 'motivo'
  | 'emision'
  | 'curp'
  | 'nombres'
  | 'apellido'
  | 'nacimiento'
  | 'telefono'
  | 'correo';

/** Cita de primera vez (CU-17): valida el pase de referencia (RN-01) y agenda en un bloque libre (RN-15). */
@Component({
  selector: 'app-primera-vez',
  imports: [FormsModule, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './primera-vez.html',
  styleUrl: './primera-vez.scss',
})
export class PrimeraVez {
  private readonly toast = inject(ToastService);
  private readonly citasApi = inject(CitasApi);
  private readonly adminApi = inject(AdminApi);

  protected readonly hoy = hoyIso();
  protected readonly vigenciaDias = DIAS_VIGENCIA_REFERENCIA;
  protected readonly nombreCompleto = nombreCompleto;

  protected readonly especialidades = recurso({
    cargar: () => this.adminApi.especialidades(),
    inicial: [] as Especialidad[],
  });
  protected readonly activas = computed(() => this.especialidades.value().filter((e) => e.activa));

  // ---------- paso 1: pase de referencia ----------
  protected folio = '';
  protected readonly buscando = signal(false);
  protected readonly referencia = signal<ReferenciaConPaciente | null>(null);
  protected readonly noEncontrado = signal(false);
  protected readonly paso = signal(1);

  protected readonly especialidad = computed(() => {
    const r = this.referencia();
    return r ? this.especialidades.value().find((e) => e.id_especialidad === r.id_especialidad) : undefined;
  });
  protected readonly transcurridos = computed(() => {
    const r = this.referencia();
    return r ? Math.max(0, diasEntre(r.fecha_emision, this.hoy)) : 0;
  });
  protected readonly porcentajeVigencia = computed(() => {
    const r = this.referencia();
    if (!r) return 0;
    const total = Math.max(1, diasEntre(r.fecha_emision, r.vence_el));
    return Math.min(100, (this.transcurridos() / total) * 100);
  });

  protected verificar() {
    const folio = this.folio.trim();
    if (!folio) {
      this.toast.show('danger', 'Escribe el folio', 'Captura el folio del pase de referencia.');
      return;
    }
    this.buscando.set(true);
    this.reiniciar();
    this.citasApi.referencia(folio).subscribe({
      next: (r) => {
        this.buscando.set(false);
        this.referencia.set(r);
      },
      error: (e: unknown) => {
        this.buscando.set(false);
        if (codigoDeError(e) === 'ERR-05') {
          this.noEncontrado.set(true);
        } else {
          this.toast.error(e, 'No se pudo verificar el pase');
        }
      },
    });
  }

  // ---------- captura del pase físico (CU-17 A1) ----------
  protected readonly capturando = signal(false);
  protected readonly guardandoCaptura = signal(false);
  protected readonly intentoCaptura = signal(false);
  protected cap = {
    idEspecialidad: 0,
    medicoGeneral: '',
    motivo: '',
    emision: hoyIso(),
  };
  protected curp = '';
  protected readonly buscandoPaciente = signal(false);
  /** Paciente ya registrado con esa CURP; si no existe se capturan sus datos. */
  protected readonly pacienteExistente = signal<Paciente | null>(null);
  protected readonly curpConsultada = signal('');
  protected pac: Omit<DatosPaciente, 'curp'> & { sexo: Sexo } = this.pacienteVacio();

  private pacienteVacio() {
    return {
      nombres: '',
      primer_apellido: '',
      segundo_apellido: '',
      fecha_nacimiento: '',
      sexo: 'M' as Sexo,
      telefono: '',
      correo: '',
    };
  }

  protected abrirCaptura() {
    this.capturando.set(true);
    this.intentoCaptura.set(false);
    this.cap = { idEspecialidad: 0, medicoGeneral: '', motivo: '', emision: this.hoy };
    this.curp = '';
    this.curpConsultada.set('');
    this.pacienteExistente.set(null);
    this.pac = this.pacienteVacio();
  }

  protected buscarPaciente() {
    const curp = this.curp.trim().toUpperCase();
    this.curp = curp;
    if (!PATRONES.curp.test(curp)) {
      this.intentoCaptura.set(true);
      return;
    }
    this.buscandoPaciente.set(true);
    this.citasApi.buscarPacientes(curp).subscribe({
      next: (lista) => {
        this.buscandoPaciente.set(false);
        this.pacienteExistente.set(lista.find((p) => p.curp === curp) ?? null);
        this.curpConsultada.set(curp);
      },
      error: (e: unknown) => {
        this.buscandoPaciente.set(false);
        this.toast.error(e, 'No se pudo buscar al paciente');
      },
    });
  }

  protected invalidoCaptura(campo: CampoCaptura): boolean {
    if (!this.intentoCaptura()) return false;
    const nuevo = !this.pacienteExistente();
    switch (campo) {
      case 'folio':
        return !this.folio.trim() || this.folio.trim().length > 20;
      case 'especialidad':
        return !this.cap.idEspecialidad;
      case 'medicoGeneral':
        return !this.cap.medicoGeneral.trim();
      case 'motivo':
        return !this.cap.motivo.trim();
      case 'emision':
        return !this.cap.emision || this.cap.emision > this.hoy;
      case 'curp':
        return !PATRONES.curp.test(this.curp) || this.curpConsultada() !== this.curp;
      case 'nombres':
        return nuevo && !this.pac.nombres.trim();
      case 'apellido':
        return nuevo && !this.pac.primer_apellido.trim();
      case 'nacimiento':
        return nuevo && (!this.pac.fecha_nacimiento || this.pac.fecha_nacimiento > this.hoy);
      case 'telefono':
        return nuevo && !PATRONES.telefono.test(this.pac.telefono);
      case 'correo':
        return nuevo && !!this.pac.correo?.trim() && !PATRONES.correo.test(this.pac.correo.trim());
    }
  }

  protected guardarCaptura() {
    this.intentoCaptura.set(true);
    const campos: CampoCaptura[] = [
      'folio',
      'especialidad',
      'medicoGeneral',
      'motivo',
      'emision',
      'curp',
      'nombres',
      'apellido',
      'nacimiento',
      'telefono',
      'correo',
    ];
    if (campos.some((c) => this.invalidoCaptura(c))) {
      this.toast.show(
        'danger',
        'Revisa los campos marcados',
        this.curpConsultada() !== this.curp
          ? 'Busca primero la CURP del paciente.'
          : 'Completa los datos del pase y del paciente.',
      );
      return;
    }
    const existente = this.pacienteExistente();
    const folio = this.folio.trim();
    this.guardandoCaptura.set(true);
    this.citasApi
      .capturarReferencia({
        folio,
        id_especialidad: this.cap.idEspecialidad,
        medico_general: this.cap.medicoGeneral.trim(),
        motivo: this.cap.motivo.trim(),
        fecha_emision: this.cap.emision,
        id_paciente: existente?.id_paciente ?? null,
        paciente: existente
          ? null
          : {
              curp: this.curp,
              nombres: this.pac.nombres.trim(),
              primer_apellido: this.pac.primer_apellido.trim(),
              segundo_apellido: this.pac.segundo_apellido?.trim() || null,
              fecha_nacimiento: this.pac.fecha_nacimiento,
              sexo: this.pac.sexo,
              telefono: this.pac.telefono.trim(),
              correo: this.pac.correo?.trim() || null,
            },
      })
      .subscribe({
        next: () => {
          this.guardandoCaptura.set(false);
          this.capturando.set(false);
          this.toast.show('ok', 'Pase de referencia registrado', `Folio ${folio}.`);
          this.verificar();
        },
        error: (e: unknown) => {
          this.guardandoCaptura.set(false);
          this.toast.error(e, 'No se pudo registrar el pase');
        },
      });
  }

  // ---------- paso 2: médico y horario ----------
  protected readonly medicos = recurso({
    params: () => (this.paso() >= 2 ? this.referencia()?.id_especialidad : undefined),
    cargar: (id) => this.adminApi.medicos({ id_especialidad: id }),
    inicial: [] as Medico[],
    tituloError: 'No se pudieron cargar los médicos',
  });
  protected readonly idMedico = linkedSignal(() => this.medicos.value()[0]?.id_medico ?? 0);
  protected readonly disponibilidad = recurso({
    params: () => this.idMedico() || undefined,
    cargar: (id) => (id ? this.adminApi.disponibilidad(id, this.hoy, 14) : of(null)),
    inicial: null as Disponibilidad | null,
    tituloError: 'No se pudieron consultar los horarios',
  });
  /** Bloques libres agrupados por día (solo los primeros días con espacio). */
  protected readonly dias = computed(() => {
    const grupos = new Map<string, string[]>();
    for (const b of this.disponibilidad.value()?.bloques ?? []) {
      const fecha = fechaDe(b);
      grupos.set(fecha, [...(grupos.get(fecha) ?? []), b]);
    }
    return [...grupos.entries()]
      .slice(0, DIAS_MOSTRADOS)
      .map(([fecha, bloques]) => ({ fecha, etiqueta: capitalizar(fechaLarga(fecha)), bloques }));
  });
  protected readonly bloque = linkedSignal<number, string | null>({
    source: this.idMedico,
    computation: () => null,
  });
  protected readonly horaDe = horaDe;

  // ---------- paso 3: confirmación ----------
  protected readonly confirmando = signal(false);
  protected readonly cita = signal<(Cita & { mensaje: string }) | null>(null);

  protected confirmar() {
    const r = this.referencia();
    const inicio = this.bloque();
    if (!r || !inicio || !this.idMedico()) {
      this.toast.show('danger', 'Selecciona un horario', 'Elige un espacio disponible para la primera cita.');
      return;
    }
    this.confirmando.set(true);
    this.citasApi.agendarPrimeraVez(r.folio, this.idMedico(), inicio).subscribe({
      next: (cita) => {
        this.confirmando.set(false);
        this.cita.set(cita);
        this.paso.set(3);
        this.toast.show('ok', 'Cita de primera vez agendada', cita.mensaje);
      },
      error: (e: unknown) => {
        this.confirmando.set(false);
        this.toast.show('danger', 'No se pudo agendar la cita', mensajeDeError(e));
        this.disponibilidad.reload();
      },
    });
  }

  protected nuevaCita() {
    this.folio = '';
    this.reiniciar();
  }

  private reiniciar() {
    this.referencia.set(null);
    this.noEncontrado.set(false);
    this.capturando.set(false);
    this.paso.set(1);
    this.cita.set(null);
  }
}
