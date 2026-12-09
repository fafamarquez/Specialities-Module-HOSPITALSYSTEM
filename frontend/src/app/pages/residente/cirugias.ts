import { Component, computed, inject, signal } from '@angular/core';
import { LucideDynamicIcon } from '@lucide/angular';
import { AcademicoApi } from '../../core/api';
import { Cirugia, ParticipacionConCirugia, RolParticipacion } from '../../core/models';
import { recurso } from '../../core/recurso';
import { GRADOS_CON_CIRUGIA } from '../../core/reglas';
import { SessionService } from '../../core/sesion/session.service';
import { ToastService } from '../../core/toast.service';
import { Cargando } from '../../shared/cargando';
import { SHARED_PIPES } from '../../shared/pipes';

/** Cirugías abiertas a residentes y solicitud de participación (CU-14, RN-12: solo R3 y R4). */
@Component({
  selector: 'app-cirugias-residente',
  imports: [LucideDynamicIcon, Cargando, ...SHARED_PIPES],
  templateUrl: './cirugias.html',
  host: { '(document:keydown.escape)': 'cerrar()' },
})
export class CirugiasResidente {
  private readonly toast = inject(ToastService);
  private readonly api = inject(AcademicoApi);

  protected readonly gradosConCirugia = GRADOS_CON_CIRUGIA.join(' y ');
  protected readonly grado = inject(SessionService).sesion()?.grado ?? null;
  protected readonly puedeSolicitar = !!this.grado && GRADOS_CON_CIRUGIA.includes(this.grado);

  /** El backend responde ERR-19 a R1 y R2, así que solo se consulta con un grado autorizado. */
  protected readonly cirugias = recurso({
    params: () => (this.puedeSolicitar ? true : undefined),
    cargar: () => this.api.cirugiasDisponibles(),
    inicial: [] as Cirugia[],
    tituloError: 'No se pudieron cargar las cirugías',
  });
  protected readonly participaciones = recurso({
    cargar: () => this.api.misParticipaciones(),
    inicial: [] as ParticipacionConCirugia[],
  });
  protected readonly participacionPorCirugia = computed(
    () => new Map(this.participaciones.value().map((p) => [p.id_solicitud, p])),
  );

  // ---------- diálogo de solicitud ----------
  protected readonly dialogo = signal<Cirugia | null>(null);
  protected readonly rol = signal<RolParticipacion>('OBSERVADOR');
  protected readonly enviando = signal(false);

  protected abrir(cirugia: Cirugia) {
    this.rol.set('OBSERVADOR');
    this.dialogo.set(cirugia);
  }

  protected cerrar() {
    if (!this.enviando()) this.dialogo.set(null);
  }

  protected enviar() {
    const cirugia = this.dialogo();
    if (!cirugia) return;
    this.enviando.set(true);
    this.api.solicitarParticipacion(cirugia.id_solicitud, this.rol()).subscribe({
      next: (r) => {
        this.enviando.set(false);
        this.dialogo.set(null);
        this.toast.show('ok', 'Solicitud enviada', r.mensaje);
        this.participaciones.reload();
      },
      error: (e: unknown) => {
        this.enviando.set(false);
        this.toast.error(e, 'No se pudo enviar la solicitud');
      },
    });
  }
}
