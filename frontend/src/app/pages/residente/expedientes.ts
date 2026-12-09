import { Component } from '@angular/core';
import { Pacientes } from '../especialista/pacientes/pacientes';

/** RF-5: el residente reutiliza el listado de pacientes en modo de solo lectura. */
@Component({
  selector: 'app-expedientes-residente',
  imports: [Pacientes],
  template: '<app-pacientes [soloLectura]="true" />',
})
export class ExpedientesResidente {}
