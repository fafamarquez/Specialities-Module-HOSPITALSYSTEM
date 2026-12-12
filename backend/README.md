# Módulo de Medicina de Especialidad — Backend (Flask)

API REST del área de Especialidades del sistema hospitalario (Análisis y Diseño de Sistemas, ESCOM). Implementa los 20 casos de uso del Capítulo 4 sobre el esquema PostgreSQL del Capítulo 5.

## Arquitectura (como en el diagrama de clases)

| Capa / patrón | Dónde está |
|---|---|
| **Modelo** (MVC) | `app/models/tablas.py` (generado del diccionario de datos) + `app/models/dominio.py` (reglas de negocio de cada entidad) |
| **Controlador** (MVC) | `app/controllers/*.py`: un Blueprint de Flask por controlador (`CitaController` → `citas.py`, etc.) |
| **Vista** (MVC) | La aplicación Angular del equipo; aquí solo se expone JSON |
| **Singleton** | `ConexionBD` (`app/db.py`) y `Configuracion` (`app/config.py`) |
| **Factory Method** | `NotificadorFactory` → `FabricaSMS`/`FabricaCorreo` (`app/services/notificaciones.py`) e `IntegracionFactory` → `FarmaciaFactory`/`HospitalizacionFactory`/`UrgenciasFactory` (`app/services/integracion.py`) |
| Servicios | `MotorQuirofano`, `ReasignadorCitas`, `CalendarioHabil`, disponibilidad, bitácora y PDF en `app/services/` |

Los errores de negocio responden con el ID del documento: `{"codigo": "ERR-06", "mensaje": "El pase de referencia venció el …"}`. Las confirmaciones devuelven `MSG-xx`.

## Instalación

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (Git Bash: source .venv/Scripts/activate)
pip install -r requirements.txt
cp .env.example .env            # y llene DATABASE_URL y JWT_SECRET
```

### Base de datos en Neon (migraciones, RT-7)

1. Cree el proyecto en Neon y copie la cadena de conexión.
2. En `.env`, pegue esa cadena tal cual en `DATABASE_URL` (o use `neon init`, que la escribe por usted).
3. Aplique las migraciones (crea las 45 tablas, disparadores, vistas y datos semilla):
   ```bash
   set FLASK_APP=run.py            # Windows cmd   (Git Bash: export FLASK_APP=run.py)
   flask db upgrade
   flask db current                # debe mostrar: 0002 (head)
   ```
4. Cree el primer administrador y la cuenta de recepción:
   ```bash
   python tools/crear_admin.py admin@complejo.mx "UnaClaveSegura" recepcion@complejo.mx
   ```
5. (Opcional) Cargue los datos de demostración, descritos en la sección siguiente.

### Datos de demostración

`tools/cargar_demo.py` crea, a través de la propia API y con sus reglas de negocio, al menos tres ejemplos de cada función del sistema y unos veinte pacientes de relleno: 11 médicos (2 docentes y 1 dado de baja), 38 pacientes con 20 consultas pasadas firmadas, pases vigentes, usados y vencidos, citas de primera vez y de seguimiento, 7 recetas (3 con medicamento controlado), 12 interconsultas en sus cuatro estados, 9 cirugías con solicitudes de residentes, 5 residentes con evaluaciones, 9 órdenes de hospitalización con honorarios y 3 ausencias.

Todo lo que crea usa el dominio `@demo.complejo.mx` y folios `DEMO-`, de modo que `--borrar` lo quita sin tocar los datos del resto del equipo. Para simular a los módulos hermanos usa claves de `API_KEYS` propias del proceso; no modifica el `.env`. Con Neon tarda unos minutos.

```bash
python tools/cargar_demo.py              # carga todo (se detiene si ya hay datos de demostración)
python tools/cargar_demo.py --citas-hoy  # tres citas por atender hoy para la Dra. Torres (correr el día de la presentación)
python tools/cargar_demo.py --resumen    # cuentas, folios y enlaces de reprogramación
python tools/cargar_demo.py --recargar   # borra los datos de demostración y los vuelve a cargar
python tools/cargar_demo.py --borrar     # borra solo los datos de demostración
```

Todas las cuentas de demostración usan la contraseña `Demo1234`; la cuenta principal es `ana.torres@demo.complejo.mx` (Cardiología, docente). La lista completa está en el [README principal](../README.md#datos-de-demostración).

**Cambios posteriores a la base:** edite el modelo o escriba el cambio y genere una nueva revisión; nunca edite una revisión ya aplicada (`0001`, `0002`).

> **Si su base ya estaba en `0001`**, basta con `flask db upgrade`: la revisión `0002` quita `dias_ciclo`, agrega `tarifa_cama` ($200/día) y `alta_hospitalizacion`, y rehace la vista de honorarios (RN-13, RN-11).

```bash
flask db revision -m "agrega campo X"     # cambios con SQL propio (disparadores, vistas, CHECK)
flask db migrate -m "agrega campo X"      # cambios de columnas detectados desde los modelos
flask db upgrade
```

`flask db downgrade base` deshace todo el esquema. `sql/especialidades_schema.sql` queda como referencia del Capítulo 5; la fuente que se aplica es `migrations/`.

### Ejecutar

```bash
python run.py                   # http://localhost:5000
```

- Documentación OpenAPI (RT-4): `http://localhost:5000/` redirige a `/docs/swagger`; la especificación está en `/docs/openapi.json`.
- Salud: `GET /api/salud` responde `{"estado": "ok"}` cuando la conexión a la base funciona.

### Probar la API en Swagger

1. Abra `http://localhost:5000/`.
2. En `POST /api/auth/login` pulse **Try it out** y envíe `{"correo": "admin@complejo.mx", "contrasena": "<la contraseña del administrador>"}`.
3. Copie el valor de `token` de la respuesta.
4. Pulse **Authorize**, pegue el token en `bearerAuth` y confirme. Desde ahí los demás endpoints responden con ese usuario (el token dura 15 minutos; renuévelo con `POST /api/auth/refresh`).
5. Para probar los endpoints `/api/integracion/*`, use en **Authorize** la opción `apiKey` con una de las claves de `API_KEYS` del `.env`.

> Nota: Swagger muestra un candado también en `POST /api/auth/login` y en `/api/citas/reprogramar/{token}`. Es solo visual: esos endpoints no piden token y funcionan sin autorizar.

En producción (Linux): `gunicorn -w 2 "run:app"`. En Windows, `python run.py` es suficiente para la demostración.

## Autenticación

- `POST /api/auth/login` con `{"correo", "contrasena"}` devuelve un JWT que dura 15 minutos (RNF-3); `POST /api/auth/refresh` lo renueva.
- Enviar `Authorization: Bearer <token>`.
- Roles: `ADMINISTRADOR`, `RECEPCION`, `ESPECIALISTA` (con `es_docente` actúa también como Médico Docente), `RESIDENTE`, `PACIENTE`.
- Los módulos hermanos llaman a `/api/integracion/*` con la cabecera `X-API-Key` (claves en `API_KEYS`).

## Endpoints principales

| CU | Método y ruta | Rol |
|---|---|---|
| CU-01 | `GET /api/especialistas/me/pacientes`, `GET /api/pacientes/{id}/expediente` | Especialista |
| CU-02 | `GET /api/citas/{id}/atencion`, `POST /api/consultas`, `GET /api/cie10`, `GET /api/consultas/{id}/reporte.pdf` | Especialista |
| CU-03 | `POST /api/citas/seguimiento`, `GET /api/especialistas/me/agenda` | Especialista |
| CU-04 | `GET /api/interconsultas`, `PATCH /api/interconsultas/{id}/asignar`, `POST /api/interconsultas/{id}/valoraciones` | Especialista |
| CU-05 | `POST /api/interconsultas/{id}/firmas` · Urgencias: `POST /api/integracion/urgencias/interconsultas/{folio}/firma` · alta en piso: `POST /api/ordenes-hospitalizacion/{folio}/alta` | Especialista / Urgencias |
| CU-06 | `GET /api/recetas/borrador`, `POST /api/recetas`, `GET /api/recetas/{folio}/pdf` · Farmacia: `GET /api/integracion/farmacia/recetas/{folio}` | Especialista / Farmacia |
| CU-07 | `POST /api/solicitudes-quirofano` (sala y horario automáticos, sin elección manual: RN-09) | Especialista |
| CU-08 | `GET /api/especialistas/me/cirugias?periodo=historial\|activas\|futuras`, `PATCH /api/participaciones/{id}` | Especialista |
| CU-09 | `POST /api/ordenes-hospitalizacion` · Hospitalización: `POST /api/integracion/hospitalizacion/ordenes/{folio}/respuesta` y `/egreso` (requiere el alta del especialista, ERR-31) | Especialista / Hospitalización |
| CU-10 | `GET /api/especialistas/me/honorarios-hospitalizacion` | Especialista |
| CU-11 | `POST /api/residentes`, `PUT/DELETE /api/residentes/{id}`, `POST /api/residentes/{id}/consultas` | Docente |
| CU-12 | `POST /api/evaluaciones` | Docente |
| CU-13 | `GET /api/residentes/me/pacientes`, `GET /api/pacientes/{id}/expediente` (solo lectura) | Residente |
| CU-14 | `GET /api/cirugias/disponibles-residentes`, `POST /api/participaciones` | Residente R3/R4 |
| CU-15 | `GET /api/residentes/me/evaluaciones` | Residente |
| CU-16 | `GET /api/pacientes/me/citas`, `GET/PUT /api/citas/reprogramar/{token}` (enlace público del SMS) | Paciente |
| CU-17 | `POST /api/referencias`, `GET /api/referencias/{folio}`, `POST /api/citas/primera-vez` · Medicina General: `POST /api/integracion/medicina-general/referencias` | Recepción |
| CU-18 | `GET/POST /api/especialidades`, `PUT/DELETE /api/especialidades/{id}`, `POST /api/especialidades/{id}/tarifas`, `POST /api/especialidades/{id}/tarifa-hospitalizacion`, `GET/POST /api/tarifas-cama`, `POST /api/procedimientos`, `POST /api/procedimientos/{id}/tarifas` | Administrador |
| CU-19 | `GET/POST /api/medicos`, `GET/PUT/DELETE /api/medicos/{id}` | Administrador |
| CU-20 | `POST /api/medicos/{id}/ausencias` (reasigna automáticamente), `GET /api/medicos/{id}/disponibilidad` | Administrador |

La lista completa con sus esquemas está en Swagger.

## Pruebas

20 pruebas de integración (la base se construye con las migraciones) recorren los casos de uso y las reglas de negocio contra un PostgreSQL real (crean y borran la base `especialidades_test`):

```bash
# con PostgreSQL local
set TEST_ADMIN_URL=postgresql://postgres:CLAVE@localhost:5432/postgres     # Windows cmd
pytest -q
```

## Supuestos (confirmar con el equipo)

- La consulta de especialidad es de lunes a viernes y no se agenda en días festivos (`DIAS_CONSULTA`).
- Los bloques de cita son de 30 minutos (`MINUTOS_BLOQUE`).
- Si la URL de un módulo hermano o del proveedor de SMS/correo está vacía, el envío se simula y queda en el log; un fallo real se registra en bitácora (ERR-25), pero todavía no hay una cola persistente de reintentos.
- El paciente solo necesita cuenta para `GET /api/pacientes/me/citas`; la reprogramación funciona con el enlace del SMS.

## Regenerar los modelos

Si cambia el diccionario de datos (`tools/db.py`): `python tools/gen_models.py app/models/tablas.py`.
