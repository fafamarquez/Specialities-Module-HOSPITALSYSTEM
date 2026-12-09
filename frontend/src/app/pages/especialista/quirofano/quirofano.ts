import { Component, computed, inject, linkedSignal, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { LucideDynamicIcon } from '@lucide/angular';
import { AdminApi, codigoDeError, ExpedienteApi, InterconsultasApi, QuirofanoApi } from '../../../core/api';
import { hoyIso } from '../../../core/fechas';
import { Cirugia, InsumoIn, Interconsulta, PacienteResumen, Procedimiento } from '../../../core/models';
import { recurso } from '../../../core/recurso';
import { SessionService } from '../../../core/sesion/session.service';
import { ToastService } from '../../../core/toast.service';
import { Cargando } from '../../../shared/cargando';
import { SHARED_PIPES } from '../../../shared/pipes';

type Campo = 'paciente' | 'procedimiento' | 'fecha' | 'anestesiologo' | 'enfermeros' | 'interconsulta' | 'justificacion';

/**
 * Solicitud de quirófano (CU-07). El especialista describe la cirugía y el sistema asigna sala y horario
 * dentro de su ventana quirúrgica (RN-09): la pantalla nunca envía sala ni hora (ERR-17).
 */
@Component({
  selector: 'app-quirofano',
  imports: [FormsModule, RouterLink, LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './quirofano.html',
  styleUrl: './quirofano.scss',
})
export class Quirofano {
  private readonly toast = inject(ToastService);
  private readonly quirofanoApi = inject(QuirofanoApi);
  private readonly adminApi = inject(AdminApi);
  private readonly expedienteApi = inject(ExpedienteApi);
  private readonly interconsultasApi = inject(InterconsultasApi);
  private readonly sesion = inject(SessionService).sesion;
  private readonly consulta = inject(ActivatedRoute).snapshot.queryParamMap;

  protected readonly hoy = hoyIso();

  protected readonly pacientes = recurso({
    cargar: () => this.expedienteApi.misPacientes(),
    inicial: [] as PacienteResumen[],
    tituloError: 'No se pudieron cargar tus pacientes',
  });
  private readonly catalogo = recurso({
    cargar: () => this.adminApi.procedimientos(),
    inicial: [] as Procedimiento[],
    tituloError: 'No se pudo cargar el catálogo de procedimientos',
  });
  /** Interconsultas de Urgencias asignadas al médico: origen obligatorio de una emergencia (RN-10). */
  private readonly bandeja = recurso({
    cargar: () => this.interconsultasApi.bandeja(),
    inicial: [] as Interconsulta[],
  });
  protected readonly interconsultas = computed(() =>
    this.bandeja.value().filter((i) => i.id_medico === this.sesion()?.id_medico),
  );
  protected readonly procedimientos = computed(() =>
    this.catalogo.value().filter((p) => p.id_especialidad === this.sesion()?.id_especialidad),
  );

  // ---------- formulario ----------
  protected readonly esEmergencia = signal(!!Number(this.consulta.get('interconsulta')));
  protected readonly idInterconsulta = signal(Number(this.consulta.get('interconsulta')) || 0);
  protected readonly idPaciente = linkedSignal(() => {
    const ic = this.interconsultas().find((i) => i.id_interconsulta === this.idInterconsulta());
    return ic?.id_paciente ?? (Number(this.consulta.get('paciente')) || 0);
  });
  protected readonly idProcedimiento = signal(0);
  protected readonly procedimiento = computed(() =>
    this.procedimientos().find((p) => p.id_procedimiento === this.idProcedimiento()),
  );
  protected fechaPreferida = hoyIso();
  protected anestesiologo = '';
  protected medicoAsistente = '';
  protected numEnfermeros: number | null = 2;
  protected requiereSangre = false;
  protected permiteResidentes = false;
  protected justificacion = '';
  protected readonly insumos = signal<InsumoIn[]>([]);
  protected insumoDescripcion = '';
  protected insumoCantidad: number | null = 1;

  protected readonly intento = signal(false);
  protected readonly enviando = signal(false);
  protected readonly resultado = signal<(Cirugia & { mensaje: string }) | null>(null);
  /** ERR-18: no hay quirófano libre en los 14 días siguientes a la fecha preferida. */
  protected readonly sinEspacio = signal('');

  protected invalido(campo: Campo): boolean {
    if (!this.intento()) return false;
    switch (campo) {
      case 'paciente':
        return !this.idPaciente();
      case 'procedimiento':
        return !this.idProcedimiento();
      case 'fecha':
        return !this.fechaPreferida || this.fechaPreferida < this.hoy;
      case 'anestesiologo':
        return !this.anestesiologo.trim();
      case 'enfermeros':
        return !Number.isInteger(this.numEnfermeros) || this.numEnfermeros! < 1;
      case 'interconsulta':
        return this.esEmergencia() && !this.idInterconsulta();
      case 'justificacion':
        return !this.justificacion.trim();
    }
  }

  protected cambiarEmergencia(valor: boolean) {
    this.esEmergencia.set(valor);
    if (!valor) this.idInterconsulta.set(0);
  }

  protected agregarInsumo() {
    const descripcion = this.insumoDescripcion.trim();
    const cantidad = this.insumoCantidad;
    if (!descripcion || !Number.isInteger(cantidad) || cantidad! < 1) {
      this.toast.show('danger', 'Revisa el insumo', 'Indica la descripción y una cantidad entera mayor que cero.');
      return;
    }
    this.insumos.update((lista) => [...lista, { descripcion, cantidad: cantidad! }]);
    this.insumoDescripcion = '';
    this.insumoCantidad = 1;
  }

  protected quitarInsumo(i: number) {
    this.insumos.update((lista) => lista.filter((_, idx) => idx !== i));
  }

  protected solicitar() {
    this.intento.set(true);
    const campos: Campo[] = ['paciente', 'procedimiento', 'fecha', 'anestesiologo', 'enfermeros', 'interconsulta', 'justificacion'];
    if (campos.some((c) => this.invalido(c))) {
      this.toast.show('danger', 'Revisa los datos de la cirugía', 'Completa los campos marcados.');
      return;
    }
    this.enviando.set(true);
    this.sinEspacio.set('');
    this.quirofanoApi
      .solicitar({
        id_paciente: this.idPaciente(),
        id_procedimiento: this.idProcedimiento(),
        requiere_sangre: this.requiereSangre,
        anestesiologo: this.anestesiologo.trim(),
        medico_asistente: this.medicoAsistente.trim() || null,
        num_enfermeros: this.numEnfermeros!,
        permite_residentes: this.permiteResidentes,
        es_emergencia: this.esEmergencia(),
        id_interconsulta: this.esEmergencia() ? this.idInterconsulta() : null,
        fecha_preferida: this.fechaPreferida,
        justificacion: this.justificacion.trim(),
        insumos: this.insumos(),
      })
      .subscribe({
        next: (cirugia) => {
          this.enviando.set(false);
          this.resultado.set(cirugia);
          this.toast.show('ok', 'Quirófano asignado', cirugia.mensaje);
        },
        error: (e: unknown) => {
          this.enviando.set(false);
          if (codigoDeError(e) === 'ERR-18') {
            this.sinEspacio.set((e as Error).message);
          } else {
            this.toast.error(e, 'No se pudo solicitar el quirófano');
          }
        },
      });
  }

  protected nuevaSolicitud() {
    this.resultado.set(null);
    this.intento.set(false);
    this.idProcedimiento.set(0);
    this.justificacion = '';
    this.insumos.set([]);
    this.requiereSangre = false;
    this.permiteResidentes = false;
    this.cambiarEmergencia(false);
  }
}
