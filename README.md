# Specialities-Module-HOSPITALSYSTEM

Módulo de Medicina de Especialidad para el sistema hospitalario. Gestiona citas por referencia y seguimiento médico, interconsultas con Urgencias, programación y asignación de quirófanos, prescripción de fármacos controlados (NOM-024), docencia de residentes y control de honorarios médicos para más de 20 especialidades clínicas y quirúrgicas.

| Parte | Tecnología | Carpeta |
|---|---|---|
| Backend (API REST) | Python, Flask, SQLAlchemy, PostgreSQL en Neon | [`backend/`](backend/README.md) |
| Frontend | Angular 22 | [`frontend/`](frontend/README.md) |

## Descargar

- **Todo el sistema en un ZIP:** [descargar `main`](https://github.com/fafamarquez/Specialities-Module-HOSPITALSYSTEM/archive/refs/heads/main.zip). Mientras no se fusione el PR #17, la versión completa está en la rama `frontend-especialidades`: [descargar ZIP de esa rama](https://github.com/fafamarquez/Specialities-Module-HOSPITALSYSTEM/archive/refs/heads/frontend-especialidades.zip).
- **Con Git:** `git clone https://github.com/fafamarquez/Specialities-Module-HOSPITALSYSTEM.git`

Al descomprimir el ZIP quedan las carpetas `backend` y `frontend` dentro de una carpeta con el nombre del repositorio.

## Requisitos

- **Python 3** con `pip` (probado con Python 3.13).
- **Node.js 22.22.3 o superior** (o 24.15 o superior). Revise con `node -v`; con una versión anterior, `npm start` se detiene con «The Angular CLI requires a minimum Node.js version». Descargue la versión LTS en <https://nodejs.org>.
- Conexión a internet: la base de datos está en Neon. El archivo `backend/.env` ya trae la conexión del equipo.

## Levantar el sistema paso a paso

Se necesitan **dos terminales abiertas al mismo tiempo**: una para el backend y otra para el frontend. Los comandos están para PowerShell; donde Git Bash usa otra sintaxis, aparece debajo.

### 1. Backend (terminal 1)

Todo se ejecuta **dentro de la carpeta `backend`**, no en la raíz del proyecto.

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

En Git Bash, la activación es `source .venv/Scripts/activate`. Si PowerShell no permite ejecutar `Activate.ps1`, corra antes `Set-ExecutionPolicy -Scope Process Bypass`. El prompt debe empezar con `(.venv)` antes de seguir.

Prepare la base de datos (solo la primera vez, o cuando haya migraciones nuevas):

```powershell
$env:FLASK_APP = "run.py"
flask db upgrade
flask db current
```

En Git Bash: `export FLASK_APP=run.py`. `flask db current` debe mostrar `0002 (head)`.

Cree las cuentas de administración y recepción (solo la primera vez; si ya existen, el script lo indica):

```powershell
python tools/crear_admin.py admin@complejo.mx "TuClave" recepcion@complejo.mx
```

Opcional: cargue los datos de demostración (médicos, pacientes, citas, recetas, interconsultas, cirugías, residentes y hospitalizaciones; ver [Datos de demostración](#datos-de-demostración)):

```powershell
python tools/cargar_demo.py
```

Arranque la API y deje esta terminal abierta:

```powershell
python run.py
```

La API queda en <http://localhost:5000>. Esa dirección abre Swagger, la documentación de la API; la aplicación con pantallas es el frontend del paso 2.

### 2. Frontend (terminal 2)

```powershell
cd frontend
npm install
npm start
```

`npm install` solo hace falta la primera vez. Cuando aparezca `Local: http://localhost:4200/`, el sistema está listo. El frontend reenvía las llamadas a `/api` al backend del puerto 5000, así que la terminal 1 debe seguir abierta.

### 3. Entrar

Abra <http://localhost:4200> e inicie sesión con `admin@complejo.mx` y la contraseña del paso 1, o con una de las [cuentas de demostración](#datos-de-demostración). El menú cambia según el rol de la cuenta.

### Las siguientes veces

```powershell
# terminal 1
cd backend
.venv\Scripts\Activate.ps1
python run.py

# terminal 2
cd frontend
npm start
```

## Datos de demostración

`backend/tools/cargar_demo.py` crea, a través de la propia API y con sus reglas de negocio, al menos tres ejemplos de cada función del sistema y unos veinte pacientes de relleno. Todo lo que crea usa el dominio `@demo.complejo.mx` y folios `DEMO-`, así que se puede borrar sin tocar los demás datos de la base. Con Neon tarda unos minutos.

| Comando (en `backend`, con `.venv` activo) | Qué hace |
|---|---|
| `python tools/cargar_demo.py` | Carga todo. Se detiene si ya hay datos de demostración. |
| `python tools/cargar_demo.py --citas-hoy` | Agrega tres citas por atender hoy para la Dra. Torres. Córralo el día de la presentación. |
| `python tools/cargar_demo.py --resumen` | Muestra cuentas, folios y enlaces de reprogramación. |
| `python tools/cargar_demo.py --recargar` | Borra los datos de demostración y los carga de nuevo. |
| `python tools/cargar_demo.py --borrar` | Borra solo los datos de demostración. |

Todas las cuentas de demostración usan la contraseña **`Demo1234`**:

| Rol | Cuenta |
|---|---|
| Administrador | `admin@demo.complejo.mx` |
| Recepción | `recepcion@demo.complejo.mx` |
| Especialista y docente (Cardiología) | `ana.torres@demo.complejo.mx` |
| Especialista (Cardiología) | `bruno.salgado@demo.complejo.mx`, `carla.nunez@demo.complejo.mx` |
| Especialista y docente (Cirugía General) | `hector.vargas@demo.complejo.mx` |
| Residente R3 / R4 / R1 | `luis.mendoza@demo.complejo.mx`, `sofia.castillo@demo.complejo.mx`, `mariana.ortiz@demo.complejo.mx` |
| Paciente | `maria@demo.complejo.mx`, `roberto@demo.complejo.mx`, `guadalupe@demo.complejo.mx` |

Folios útiles: pases vigentes sin usar `DEMO-REF-101` a `DEMO-REF-103`, pase ya utilizado `DEMO-REF-A00`, pase vencido `DEMO-REF-090`, interconsultas con alta pendiente de Urgencias `DEMO-URG-0007` a `DEMO-URG-0009`.

## Problemas comunes

| Síntoma | Causa y solución |
|---|---|
| `No such file or directory: 'requirements.txt'` | Se está ejecutando en la raíz. Entre primero a `backend`. |
| `No module named 'sqlalchemy'` (u otro módulo) | El `.venv` no está activo. Actívelo (paso 1) y vuelva a correr el comando. |
| `flask` no se reconoce | El `.venv` no está activo, o falta `FLASK_APP=run.py`. |
| `The Angular CLI requires a minimum Node.js version` | Actualice Node.js (ver [Requisitos](#requisitos)) y abra una terminal nueva. |
| <http://localhost:5000> abre Swagger | Es lo esperado: el sistema se usa en <http://localhost:4200>. |
| «Su sesión ha expirado» al iniciar sesión | El correo o la contraseña no coinciden con una cuenta activa. Las cuentas de `crear_admin.py` terminan en `.mx`. |
| No se puede borrar `.venv` («acceso denegado») | Otro programa, como VS Code, está usando ese Python. Ciérrelo y vuelva a intentarlo. |

Más detalle en [`backend/README.md`](backend/README.md) (arquitectura, endpoints, pruebas) y [`frontend/README.md`](frontend/README.md) (pantallas y estructura).
