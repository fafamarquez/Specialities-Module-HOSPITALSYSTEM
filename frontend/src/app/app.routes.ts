import { inject } from '@angular/core';
import { Routes } from '@angular/router';
import { autenticadoGuard, invitadoGuard, rolGuard } from './core/sesion/guards';
import { SessionService } from './core/sesion/session.service';
import { Shell } from './layout/shell';
import { Login } from './pages/login/login';

export const routes: Routes = [
  { path: 'login', component: Login, canActivate: [invitadoGuard], title: 'Iniciar sesión' },
  {
    // Enlace público de un solo uso que recibe el paciente por SMS o correo (CU-16, RN-16).
    path: 'reprogramar/:token',
    title: 'Reprogramar cita',
    loadComponent: () => import('./pages/paciente/reprogramar').then((m) => m.Reprogramar),
  },
  {
    path: '',
    component: Shell,
    canActivate: [autenticadoGuard],
    canActivateChild: [autenticadoGuard],
    children: [
      { path: '', pathMatch: 'full', redirectTo: () => inject(SessionService).inicio() },
      {
        path: 'especialista',
        canActivate: [rolGuard('especialista')],
        children: [
          {
            path: 'panel',
            title: 'Panel del especialista',
            loadComponent: () =>
              import('./pages/especialista/panel/panel').then((m) => m.PanelEspecialista),
          },
          {
            path: 'pacientes',
            title: 'Mis pacientes',
            loadComponent: () =>
              import('./pages/especialista/pacientes/pacientes').then((m) => m.Pacientes),
          },
          {
            path: 'expediente/:id',
            title: 'Expediente clínico',
            loadComponent: () =>
              import('./pages/especialista/expediente/expediente').then((m) => m.Expediente),
          },
          {
            path: 'atencion/:id',
            title: 'Registrar atención',
            loadComponent: () =>
              import('./pages/especialista/atencion/atencion').then((m) => m.RegistrarAtencion),
          },
          {
            path: 'agenda',
            title: 'Agenda y citas',
            loadComponent: () => import('./pages/especialista/agenda/agenda').then((m) => m.Agenda),
          },
          {
            path: 'interconsultas',
            title: 'Interconsultas',
            loadComponent: () =>
              import('./pages/especialista/interconsultas/interconsultas').then(
                (m) => m.Interconsultas,
              ),
          },
          {
            path: 'receta',
            title: 'Receta electrónica',
            loadComponent: () => import('./pages/especialista/receta/receta').then((m) => m.Receta),
          },
          {
            path: 'quirofano',
            title: 'Solicitud de quirófano',
            loadComponent: () =>
              import('./pages/especialista/quirofano/quirofano').then((m) => m.Quirofano),
          },
          {
            path: 'cirugias',
            title: 'Mis cirugías',
            loadComponent: () =>
              import('./pages/especialista/cirugias/cirugias').then((m) => m.Cirugias),
          },
          {
            path: 'hospitalizacion',
            title: 'Hospitalización',
            loadComponent: () =>
              import('./pages/especialista/hospitalizacion/hospitalizacion').then(
                (m) => m.Hospitalizacion,
              ),
          },
        ],
      },
      {
        path: 'recepcion',
        canActivate: [rolGuard('recepcion')],
        children: [
          {
            path: 'primera-vez',
            title: 'Cita de primera vez',
            loadComponent: () => import('./pages/recepcion/primera-vez').then((m) => m.PrimeraVez),
          },
        ],
      },
      {
        path: 'paciente',
        canActivate: [rolGuard('paciente')],
        children: [
          {
            path: 'citas',
            title: 'Mis citas',
            loadComponent: () => import('./pages/paciente/mis-citas').then((m) => m.MisCitas),
          },
        ],
      },
      {
        path: 'residente',
        canActivate: [rolGuard('residente')],
        children: [
          {
            path: 'expedientes',
            title: 'Expedientes autorizados',
            loadComponent: () =>
              import('./pages/residente/expedientes').then((m) => m.ExpedientesResidente),
          },
          {
            path: 'expediente/:id',
            title: 'Expediente (solo lectura)',
            data: { soloLectura: true },
            loadComponent: () =>
              import('./pages/especialista/expediente/expediente').then((m) => m.Expediente),
          },
          {
            path: 'cirugias',
            title: 'Cirugías programadas',
            loadComponent: () =>
              import('./pages/residente/cirugias').then((m) => m.CirugiasResidente),
          },
          {
            path: 'evaluacion',
            title: 'Mis evaluaciones',
            loadComponent: () =>
              import('./pages/residente/evaluacion').then((m) => m.EvaluacionResidente),
          },
        ],
      },
      {
        path: 'docente',
        canActivate: [rolGuard('docente')],
        children: [
          {
            path: 'residentes',
            title: 'Residentes',
            loadComponent: () =>
              import('./pages/docente/residentes').then((m) => m.ResidentesDocente),
          },
          {
            path: 'evaluar',
            title: 'Evaluar residente',
            loadComponent: () => import('./pages/docente/evaluar').then((m) => m.EvaluarResidente),
          },
        ],
      },
      {
        path: 'admin',
        canActivate: [rolGuard('admin')],
        children: [
          {
            path: 'especialidades',
            title: 'Especialidades y tarifas',
            loadComponent: () =>
              import('./pages/admin/especialidades').then((m) => m.EspecialidadesAdmin),
          },
          {
            path: 'tarifas-quirurgicas',
            title: 'Procedimientos y tarifas',
            loadComponent: () => import('./pages/admin/tarifas-qx').then((m) => m.TarifasQx),
          },
          {
            path: 'medicos',
            title: 'Médicos',
            loadComponent: () => import('./pages/admin/medicos').then((m) => m.MedicosAdmin),
          },
          {
            path: 'disponibilidad',
            title: 'Disponibilidad médica',
            loadComponent: () =>
              import('./pages/admin/disponibilidad').then((m) => m.Disponibilidad),
          },
        ],
      },
    ],
  },
  { path: '**', redirectTo: '' },
];
