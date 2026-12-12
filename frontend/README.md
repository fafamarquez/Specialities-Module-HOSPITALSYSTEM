# Frontend · Módulo de Medicina de Especialidad

Aplicación web del Módulo de Medicina de Especialidad, uno de los submódulos del sistema hospitalario. Cubre la atención del médico especialista, la agenda de consulta externa, las interconsultas con Urgencias, el quirófano, la receta electrónica, la docencia de residentes y los catálogos administrativos del módulo.

Consume la API REST del backend del módulo (`../backend`, Flask). Todos los datos vienen de esa API; el frontend no tiene datos propios.

## Requisitos

- **Node.js 24.15 o superior** (o 22.22.3 o superior en la rama 22). Angular CLI 22 no arranca con versiones anteriores. Con nvm: `nvm install` (lee el archivo `.nvmrc`).
- npm 10.
- El backend del módulo en ejecución (ver [Desarrollo local](#desarrollo-local)).

## Comandos

```bash
npm install          # dependencias
npm start            # servidor de desarrollo en http://localhost:4200 (con proxy de /api)
npm run build        # build de producción en dist/medesp/browser
npx prettier --write "src/**/*.{ts,html,scss}"   # formato
```

## Desarrollo local

1. Levanta el backend siguiendo `../backend/README.md`: entorno virtual, `.env` con `DATABASE_URL` y `JWT_SECRET`, `flask db upgrade` y `python run.py`. Queda en `http://localhost:5000`; `GET http://localhost:5000/api/salud` debe responder `{"estado": "ok"}`.
2. En esta carpeta, `npm start`.

El frontend llama siempre a `/api` en su propio origen. En desarrollo, `ng serve` reenvía `/api` a `http://localhost:5000` con `proxy.conf.json`, así que no hace falta configurar CORS. Si el backend corre en otro puerto, cambia `target` en ese archivo.

Para desarrollar conviene usar una base PostgreSQL local, no la base compartida del equipo.

### Cuentas

El backend no trae cuentas de prueba. Se crean así:

| Cuenta                    | Cómo se crea                                                                                                   |
| ------------------------- | -------------------------------------------------------------------------------------------------------------- |
| Administrador y recepción | `python tools/crear_admin.py admin@complejo.mx "UnaClaveSegura" recepcion@complejo.mx` (en `../backend`)       |
| Médico especialista       | El administrador, en `/admin/medicos`. Con la casilla "Médico docente" también puede tener residentes a cargo. |
| Residente                 | Un médico docente, en `/docente/residentes`.                                                                   |
| Paciente                  | Todavía no hay endpoint para crear la cuenta de un paciente.                                                   |

Otros datos de prueba que llegan de módulos externos se pueden simular con las rutas `/api/integracion/*` del backend, usando la cabecera `X-API-Key` con una de las claves de `API_KEYS`. Así entran pases de referencia de Medicina General, interconsultas y firmas de Urgencias, y respuestas y egresos de Hospitalización. Recepción también puede capturar un pase físico desde `/recepcion/primera-vez`.

## Despliegue

`npm run build` deja un sitio estático en `dist/medesp/browser`. El servidor que lo publique debe hacer dos cosas:

- **Reescribir las rutas desconocidas a `index.html`.** La aplicación usa rutas sin `#`, y el backend envía al paciente por SMS o correo el enlace `{URL_FRONT}/reprogramar/{token}`, que tiene que abrir la aplicación. `URL_FRONT`, en el `.env` del backend, es la URL pública del frontend.
- **Publicar el backend bajo `/api` en el mismo dominio**, por ejemplo con un proxy inverso hacia gunicorn.

Ejemplo con nginx:

```nginx
location /api/ { proxy_pass http://127.0.0.1:5000; }
location /     { root /srv/medesp/browser; try_files $uri $uri/ /index.html; }
```

## Stack

- Angular 22 con componentes standalone, signals, control de flujo `@if/@for/@switch` y detección de cambios sin zone.js.
- TypeScript 6 en modo `strict` con `strictTemplates`.
- `HttpClient` y RxJS 7 para las llamadas a la API, expuestas a las vistas como recursos (`rxResource`).
- Iconos de `@lucide/angular`, registrados en `src/app/shared/icons.ts`.

## Estructura

```
src/app/
  app.config.ts         proveedores globales (router, HttpClient con el interceptor, iconos)
  app.routes.ts         rutas por rol, con carga diferida y guards
  core/
    models.ts           DTO de la API: mismos campos y nombres que devuelve el backend
    reglas.ts           reglas de negocio que el front valida antes de enviar (vigencias, rangos, ventanas)
    fechas.ts           utilidades de fechas en ISO local
    recurso.ts          envoltura de rxResource que avisa al usuario si una consulta falla
    pdf.ts              descarga de PDF con el token y apertura en otra pestaña
    toast.service.ts    avisos en pantalla
    api/                un servicio por controlador del backend (CitasApi, RecetasApi, AdminApi…)
      http.ts           prefijo /api
      api-error.ts      ApiError con el código ERR-xx y el mensaje del backend
    sesion/             sesión con JWT, interceptor, guards y roles
  layout/               estructura principal y menú por rol
  shared/               pipes, iconos, selector CIE-10 e indicador de carga
  pages/                pantallas agrupadas por rol
```

Convenciones:

- Las pantallas solo usan los servicios de `core/api`. Los modelos de `core/models.ts` siguen los esquemas del backend; si cambia el contrato, se ajusta ahí y TypeScript señala las pantallas afectadas.
- Ningún dato de negocio se escribe en las plantillas: todo llega de la API o de `core/reglas.ts`.
- Los errores del backend (`{codigo: "ERR-xx", mensaje}`) llegan como `ApiError`, y su mensaje se muestra tal cual. Las confirmaciones (`MSG-xx`) se muestran en los avisos.
- Los formularios validan en línea y la API vuelve a validar.
- Sesión: el JWT se guarda en `sessionStorage`. El interceptor lo agrega a cada petición, se renueva con `POST /api/auth/refresh` mientras haya actividad y la sesión se cierra tras 15 minutos de inactividad o cuando el backend responde `ERR-01`.

## Pantallas y requerimientos

| Requerimiento                               | Rol           | Ruta                                                      |
| ------------------------------------------- | ------------- | --------------------------------------------------------- |
| RF-1 Listado de pacientes                   | Especialista  | `/especialista/pacientes`, `/especialista/expediente/:id` |
| RF-2 Cita de primera vez                    | Recepción     | `/recepcion/primera-vez`                                  |
| RF-3 Citas de seguimiento                   | Especialista  | `/especialista/agenda`                                    |
| RF-4 Interconsulta                          | Especialista  | `/especialista/interconsultas`                            |
| RF-5 Expedientes en solo lectura            | Residente     | `/residente/expedientes`, `/residente/expediente/:id`     |
| RF-6 Reprogramación por el paciente         | Paciente      | `/reprogramar/:token` (enlace público, sin sesión)        |
| RF-7 Catálogo de especialidades             | Administrador | `/admin/especialidades`                                   |
| RF-8 Tarifas de consulta                    | Administrador | `/admin/especialidades`                                   |
| RF-9 Visualización de cirugías              | Especialista  | `/especialista/cirugias`                                  |
| RF-10 Diagnóstico, notas y signos vitales   | Especialista  | `/especialista/atencion/:id`                              |
| RF-11 Receta de medicamentos controlados    | Especialista  | `/especialista/receta`                                    |
| RF-12 Gestión de médicos                    | Administrador | `/admin/medicos`                                          |
| RF-13 Solicitud de quirófano                | Especialista  | `/especialista/quirofano`                                 |
| RF-14 Disponibilidad médica                 | Administrador | `/admin/disponibilidad`                                   |
| RF-15 Gestión de residentes                 | Docente       | `/docente/residentes`                                     |
| RF-16 Solicitud de participación en cirugía | Residente     | `/residente/cirugias`                                     |
| RF-17 Resolución de participación           | Especialista  | `/especialista/cirugias`                                  |
| RF-18 Consulta de evaluación                | Residente     | `/residente/evaluacion`                                   |
| RF-19 Alta médica conjunta                  | Especialista  | `/especialista/interconsultas`                            |
| RF-20 Orden de hospitalización              | Especialista  | `/especialista/hospitalizacion`                           |
| RF-21 Vinculación académica                 | Docente       | `/docente/residentes`                                     |
| RF-22 Evaluación de residentes              | Docente       | `/docente/evaluar`                                        |
| RF-23 Honorarios por hospitalización        | Especialista  | `/especialista/hospitalizacion` (pestaña de honorarios)   |
| RF-24 Tarifa quirúrgica por procedimiento   | Administrador | `/admin/tarifas-quirurgicas`                              |
| RF-25 Consulta de citas por el paciente     | Paciente      | `/paciente/citas`                                         |

## Integración con otros submódulos

Estas funciones las proveen otros submódulos del sistema hospitalario. El frontend solo habla con el backend de este módulo, que se comunica con los demás mediante `/api/integracion/*` y las URL de su `.env`:

| Submódulo                | Qué espera este módulo                                                  |
| ------------------------ | ----------------------------------------------------------------------- |
| Autenticación y usuarios | Por ahora el backend del módulo autentica con sus propias cuentas       |
| Registro de pacientes    | Datos generales del paciente y su expediente base                       |
| Medicina General         | Emisión de los pases de referencia que valida recepción                 |
| Urgencias                | Solicitud de interconsultas y su firma del alta conjunta                |
| Hospitalización          | Asignación de cama al recibir la orden de internamiento                 |
| Farmacia                 | Surtimiento de recetas dentro de la vigencia y el horario permitidos    |
| Notificaciones           | Envío de SMS y correo (citas, reasignaciones, enlaces para reprogramar) |
| Finanzas                 | Liquidación de honorarios de consulta, hospitalización y cirugía        |
| Calendario institucional | Días festivos oficiales usados en el cálculo de horas hábiles           |
