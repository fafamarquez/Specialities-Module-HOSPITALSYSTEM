# -*- coding: utf-8 -*-
"""Carga datos de demostración del módulo de Medicina de Especialidad.

Crea, a través de la propia API (con sus reglas de negocio), al menos tres ejemplos de cada función del sistema
y unos veinte pacientes de relleno. Todo lo que crea se identifica por el dominio @demo.complejo.mx y los folios
DEMO-, de modo que se puede borrar sin tocar los datos del resto del equipo.

Uso (desde la carpeta backend, con el entorno virtual activo):
    python tools/cargar_demo.py              carga todo (se detiene si ya hay datos de demostración)
    python tools/cargar_demo.py --citas-hoy  agrega citas por atender HOY para la Dra. Torres (correr el día de la grabación)
    python tools/cargar_demo.py --borrar     borra únicamente los datos de demostración
    python tools/cargar_demo.py --recargar   borra y vuelve a cargar

Todas las cuentas de demostración usan la contraseña Demo1234.
"""
import argparse
import datetime as dt
import pathlib
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from sqlalchemy import text                                        # noqa: E402
from app import create_app                                         # noqa: E402
from app.db import db                                              # noqa: E402

CLAVE = "Demo1234"
DOM = "demo.complejo.mx"
ADMIN = f"admin@{DOM}"
RECEP = f"recepcion@{DOM}"


# ====================================================================== datos
# (clave, nombres, primer apellido, segundo apellido, especialidad, jornada, docente)
MEDICOS = [
    ("ana", "Ana", "Torres", "Ruiz", "Cardiología", "MATUTINA", True),
    ("bruno", "Bruno", "Salgado", "Méndez", "Cardiología", "MATUTINA", False),
    ("carla", "Carla", "Núñez", "Ibarra", "Cardiología", "VESPERTINA", False),
    ("hector", "Héctor", "Vargas", "Pineda", "Cirugía General", "MATUTINA", True),
    ("irene", "Irene", "Campos", "Delgado", "Neurología", "VESPERTINA", False),
    ("jorge", "Jorge", "Ríos", "Molina", "Pediatría", "MATUTINA", False),
    ("karla", "Karla", "Fuentes", "Rojas", "Traumatología y Ortopedia", "VESPERTINA", False),
    ("monica", "Mónica", "Herrera", "Silva", "Ginecología y Obstetricia", "MATUTINA", False),
    ("nicolas", "Nicolás", "Prieto", "Lara", "Dermatología", "MATUTINA", False),
    ("olga", "Olga", "Medina", "Cruz", "Endocrinología", "VESPERTINA", False),
    ("pablo", "Pablo", "Ibáñez", "Soto", "Urología", "MATUTINA", False),        # se da de baja (ejemplo de baja)
]

# pacientes principales: (clave, nombres, ap1, ap2, nacimiento, sexo, con cuenta)
PRINCIPALES = [
    ("maria", "María Fernanda", "López", "García", "1968-04-12", "M", True),
    ("roberto", "Roberto", "Hernández", "Díaz", "1957-09-30", "H", True),
    ("guadalupe", "Guadalupe", "Ramírez", "Soto", "1975-01-22", "M", True),
    ("ernesto", "Ernesto", "Castro", "Vega", "1961-06-05", "H", False),     # cirugías
    ("patricia", "Patricia", "Morales", "Luna", "1970-11-18", "M", False),
    ("alfonso", "Alfonso", "Reyes", "Paredes", "1949-03-08", "H", False),
    ("lucia", "Lucía", "Navarro", "Ortega", "1980-07-27", "M", False),     # hospitalización
    ("ramon", "Ramón", "Guzmán", "Flores", "1955-12-02", "H", False),
    ("teresa", "Teresa", "Aguirre", "Santos", "1963-05-14", "M", False),
    ("felipe", "Felipe", "Domínguez", "Cano", "1972-08-21", "H", False),
    ("silvia", "Silvia", "Espinoza", "Rivas", "1966-02-09", "M", False),
    ("andres", "Andrés", "Cortés", "Valdez", "1959-10-16", "H", False),
    ("gloria", "Gloria", "Pacheco", "Ríos", "1978-04-03", "M", False),
    ("victor", "Víctor", "Salazar", "Trejo", "1952-01-25", "H", False),
    ("rosa", "Rosa", "Mejía", "Carrillo", "1969-09-11", "M", False),
    ("julio", "Julio", "Ibarra", "Nava", "1964-06-28", "H", False),
    ("elena", "Elena", "Rangel", "Barrera", "1973-03-19", "M", False),
    ("mario", "Mario", "Cervantes", "Lozano", "1958-07-07", "H", False),
]

NOMBRES_H = ["Alejandro", "Daniel", "Eduardo", "Fernando", "Gerardo", "Iván", "Javier", "Manuel", "Omar", "Sergio"]
NOMBRES_M = ["Adriana", "Beatriz", "Claudia", "Diana", "Fabiola", "Gabriela", "Laura", "Norma", "Raquel", "Verónica"]
APELLIDOS = ["Acosta", "Benítez", "Cabrera", "Durán", "Estrada", "Galindo", "Juárez", "Lara", "Maldonado", "Olvera",
             "Quintero", "Robles", "Sandoval", "Tapia", "Urbina", "Villegas", "Zamora", "Bautista", "Chávez", "Escobar"]

RESIDENTES = [  # (clave, docente, nombres, ap1, ap2, grado, matrícula)
    ("luis", "ana", "Luis", "Mendoza", "Arias", "R3", "DEMO-R301"),
    ("mariana", "ana", "Mariana", "Ortiz", "Peña", "R1", "DEMO-R101"),
    ("sofia", "ana", "Sofía", "Castillo", "Reyna", "R4", "DEMO-R401"),
    ("daniel", "hector", "Daniel", "Aguilar", "Bravo", "R3", "DEMO-R302"),
    ("paola", "hector", "Paola", "Serrano", "Gil", "R2", "DEMO-R201"),
]

SIGNOS = [
    {"peso_kg": 68, "talla_cm": 160, "presion_sistolica": 138, "presion_diastolica": 88, "frecuencia_cardiaca": 76, "temperatura_c": 36.5},
    {"peso_kg": 82, "talla_cm": 172, "presion_sistolica": 150, "presion_diastolica": 95, "frecuencia_cardiaca": 82, "temperatura_c": 36.7},
    {"peso_kg": 74, "talla_cm": 158, "presion_sistolica": 126, "presion_diastolica": 80, "frecuencia_cardiaca": 70, "temperatura_c": 36.4},
]
DX_ESP = {  # diagnóstico típico por especialidad (catálogo CIE-10 cargado en la migración)
    "Cardiología": "I10", "Cirugía General": "K80.2", "Neurología": "G40.9", "Pediatría": "J45.9",
    "Traumatología y Ortopedia": "M17.1", "Ginecología y Obstetricia": "C50.9", "Dermatología": "C50.9",
    "Endocrinología": "E11.9", "Urología": "N40",
}
MOTIVO_ESP = {
    "Cardiología": "Hipertensión de difícil control", "Cirugía General": "Dolor en hipocondrio derecho",
    "Neurología": "Crisis convulsivas", "Pediatría": "Sibilancias recurrentes", "Traumatología y Ortopedia": "Dolor de rodilla",
    "Ginecología y Obstetricia": "Nódulo mamario", "Dermatología": "Lesión pigmentada", "Endocrinología": "Glucosa elevada",
    "Urología": "Síntomas urinarios",
}


# ====================================================================== utilidades
def ascii_mayus(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").upper().replace("Ñ", "X")


def curp(nombres, ap1, ap2, nac, sexo, idx):
    """CURP con formato válido y única dentro del juego de demostración (no corresponde a una persona real)."""
    a1, a2, n = ascii_mayus(ap1), ascii_mayus(ap2), ascii_mayus(nombres.split()[0])
    vocal = next((c for c in a1[1:] if c in "AEIOU"), "X")
    cons = lambda s: next((c for c in s[1:] if c.isalpha() and c not in "AEIOU"), "X")  # noqa: E731
    letras = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    return f"{a1[0]}{vocal}{a2[0]}{n[0]}{nac[2:4]}{nac[5:7]}{nac[8:10]}{sexo}DF{cons(a1)}{cons(a2)}{cons(n)}{letras[idx % 24]}{(idx // 24) % 10}"


def telefono(i):
    return f"55{(30000000 + i * 7919) % 100000000:08d}"


class Fallo(Exception):
    pass


class Api:
    """Cliente sobre la propia aplicación Flask: cada llamada pasa por las mismas validaciones que el frontend."""

    def __init__(self, app):
        self.c = app.test_client()
        self.tokens, self.claves = {}, {}
        # Claves propias de este proceso para simular a los módulos hermanos; no cambian el .env ni el servidor.
        import secrets
        from app.config import Configuracion
        claves = Configuracion.get_instancia().api_keys
        self._llaves = {}
        for mod in ("URGENCIAS", "HOSPITALIZACION", "FARMACIA", "MEDICINA_GENERAL"):
            k = "demo-" + secrets.token_urlsafe(16)
            claves[k] = mod
            self._llaves[mod] = k
        self.llave = self._llaves.__getitem__

    def login(self, quien, correo, clave=CLAVE):
        self.claves[quien] = (correo, clave)
        self._entrar(quien)

    def _entrar(self, quien):
        correo, clave = self.claves[quien]
        r = self.c.post("/api/auth/login", json={"correo": correo, "contrasena": clave})
        if r.status_code != 200:
            raise Fallo(f"No se pudo iniciar sesión como {correo}: {r.get_json()}")
        self.tokens[quien] = r.get_json()["token"]

    def __call__(self, metodo, url, quien=None, modulo=None, json=None, esperado=(200, 201, 202)):
        for intento in (1, 2):
            h = {}
            if quien:
                h["Authorization"] = f"Bearer {self.tokens[quien]}"
            if modulo:
                h["X-API-Key"] = self.llave(modulo)
            r = self.c.open(url, method=metodo, json=json, headers=h)
            cuerpo = r.get_json(silent=True) or {}
            if r.status_code == 401 and quien and intento == 1:     # el JWT dura 15 min: se renueva y se reintenta
                self._entrar(quien)
                continue
            if r.status_code not in esperado:
                raise Fallo(f"{metodo} {url} → {r.status_code} {cuerpo}")
            return cuerpo


def T():
    from app.models import tablas as m
    return m


def estado(tabla, nombre):
    from app.models.dominio import id_estado
    return id_estado(tabla, nombre)


def dias_habiles(desde, n, incluir=False):
    """Siguientes n días de consulta (configuración DIAS_CONSULTA y días festivos) a partir de una fecha."""
    from app.config import Configuracion
    dias = Configuracion.get_instancia().dias_consulta
    fest = {r[0] for r in db.session.execute(text("SELECT fecha FROM dia_festivo"))}
    out, d = [], desde if incluir else desde + dt.timedelta(days=1)
    while len(out) < n:
        if d.weekday() in dias and d not in fest:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def habiles_atras(hasta, n):
    from app.config import Configuracion
    dias = Configuracion.get_instancia().dias_consulta
    fest = {r[0] for r in db.session.execute(text("SELECT fecha FROM dia_festivo"))}
    out, d = [], hasta - dt.timedelta(days=1)
    while len(out) < n:
        if d.weekday() in dias and d not in fest:
            out.append(d)
        d -= dt.timedelta(days=1)
    return out


def en(fecha, hh, mm=0):
    return dt.datetime.combine(fecha, dt.time(hh, mm))


def iso(x):
    return x.isoformat(timespec="seconds")


# ====================================================================== borrado
def _fks(tabla):
    """Llaves foráneas que apuntan a la tabla: (tabla hija, columna hija, columna padre)."""
    q = text("""
        SELECT cl.relname, a.attname, pa.attname
        FROM pg_constraint c
        JOIN pg_class cl ON cl.oid = c.conrelid
        JOIN pg_class pc ON pc.oid = c.confrelid
        JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
        JOIN pg_attribute pa ON pa.attrelid = c.confrelid AND pa.attnum = c.confkey[1]
        WHERE c.contype = 'f' AND pc.relname = :t AND pc.relnamespace = 'public'::regnamespace""")
    return db.session.execute(q, {"t": tabla}).all()


def _borrar(tabla, where, nivel=0):
    if nivel > 10:
        raise Fallo("Dependencias demasiado profundas al borrar")
    for hija, col, pcol in _fks(tabla):
        if hija == tabla:
            continue
        _borrar(hija, f"{col} IN (SELECT {pcol} FROM {tabla} WHERE {where})", nivel + 1)
    db.session.execute(text(f"DELETE FROM {tabla} WHERE {where}"))


def borrar_demo():
    usuarios = f"correo LIKE '%@{DOM}'"
    raices = [
        ("interconsulta", "folio_urgencias LIKE 'DEMO-%'"),
        ("paciente", f"correo LIKE '%@{DOM}' OR id_usuario IN (SELECT id_usuario FROM usuario WHERE {usuarios})"),
        ("referencia", "folio LIKE 'DEMO-%'"),
        ("residente", f"id_usuario IN (SELECT id_usuario FROM usuario WHERE {usuarios})"),
        ("medico", f"id_usuario IN (SELECT id_usuario FROM usuario WHERE {usuarios})"),
        ("usuario", usuarios),
    ]
    for tabla, where in raices:
        _borrar(tabla, where)
    db.session.commit()
    print("Datos de demostración borrados.")


def hay_demo():
    return db.session.execute(text(f"SELECT count(*) FROM usuario WHERE correo LIKE '%@{DOM}'")).scalar() > 0


# ====================================================================== carga
class Carga:
    def __init__(self, app):
        self.api = Api(app)
        from app.util import hoy, ahora
        self.hoy, self.ahora = hoy(), ahora()
        self.esp = {e.nombre: e.id_especialidad for e in T().Especialidad.query.all()}
        self.jor = {j.nombre: j.id_jornada for j in T().Jornada.query.all()}
        self.med, self.pac, self.res, self.consultas = {}, {}, {}, {}
        self.n_pac = 0
        self.futuros = dias_habiles(self.hoy, 25)
        self.pasados = habiles_atras(self.hoy, 80)

    # ---------------------------------------------------------------- cuentas base
    def cuentas_base(self):
        from app.security import hash_contrasena
        roles = {r.nombre: r.id_rol for r in T().Rol.query.all()}
        for correo, rol in ((ADMIN, "ADMINISTRADOR"), (RECEP, "RECEPCION")):
            db.session.add(T().Usuario(correo=correo, hash_contrasena=hash_contrasena(CLAVE), id_rol=roles[rol]))
        db.session.commit()
        self.api.login("admin", ADMIN)
        self.api.login("recep", RECEP)
        self.recep_id = T().Usuario.query.filter_by(correo=RECEP).one().id_usuario

    # ---------------------------------------------------------------- CU-18 catálogos
    def catalogos(self):
        mes = (self.hoy.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
        M = T()
        for nombre, monto in (("Cardiología", 1900), ("Neurología", 1800), ("Pediatría", 1300)):
            if not M.TarifaConsulta.query.filter_by(id_especialidad=self.esp[nombre], vigente_desde=mes).first():
                self.api("POST", f"/api/especialidades/{self.esp[nombre]}/tarifas", "admin", json={"monto": monto, "vigente_desde": str(mes)})
        procs = {p.nombre: p.id_procedimiento for p in M.Procedimiento.query.all()}
        for nombre, monto in (("Apendicectomía laparoscópica", 19500), ("Colecistectomía laparoscópica", 23500), ("Revascularización coronaria", 158000)):
            if not M.TarifaProcedimiento.query.filter_by(id_procedimiento=procs[nombre], vigente_desde=mes).first():
                self.api("POST", f"/api/procedimientos/{procs[nombre]}/tarifas", "admin", json={"monto": monto, "vigente_desde": str(mes)})
        self.procs = procs
        print("  · 3 tarifas de consulta y 3 de procedimiento programadas para", mes)

    # ---------------------------------------------------------------- CU-19 médicos
    def medicos(self):
        for i, (k, nom, a1, a2, esp, jor, doc) in enumerate(MEDICOS):
            r = self.api("POST", "/api/medicos", "admin", json={
                "correo": f"{k}.{ascii_mayus(a1).lower()}@{DOM}", "contrasena": CLAVE, "cedula_profesional": f"9{i:02d}{4711 + i * 37:06d}",
                "nombres": nom, "primer_apellido": a1, "segundo_apellido": a2, "id_especialidad": self.esp[esp],
                "id_jornada": self.jor[jor], "institucion_egreso": "Instituto Politécnico Nacional (ESM)",
                "domicilio": f"Consultorio {301 + i}, Torre de Especialidades, Av. Salud 1200, CDMX", "telefono": telefono(900 + i),
                "es_docente": doc, "fecha_contratacion": "2023-02-01"})
            self.med[k] = {"id": r["id_medico"], "esp": esp, "correo": f"{k}.{ascii_mayus(a1).lower()}@{DOM}", "nombre": f"{nom} {a1} {a2}"}
            self.api.login(k, self.med[k]["correo"])
        print(f"  · {len(MEDICOS)} médicos")

    # ---------------------------------------------------------------- pacientes
    def paciente_dict(self, nom, a1, a2, nac, sexo):
        self.n_pac += 1
        correo = f"{ascii_mayus(nom.split()[0]).lower()}.{ascii_mayus(a1).lower()}{self.n_pac}@{DOM}"
        return {"curp": curp(nom, a1, a2, nac, sexo, self.n_pac), "nombres": nom, "primer_apellido": a1, "segundo_apellido": a2,
                "fecha_nacimiento": nac, "sexo": sexo, "telefono": telefono(self.n_pac), "correo": correo}

    def registrar_paciente(self, clave, datos):
        r = self.api("POST", "/api/pacientes", "recep", json=datos)
        self.pac[clave] = {"id": r["id_paciente"], **datos}
        return r["id_paciente"]

    def pacientes(self):
        for k, nom, a1, a2, nac, sexo, _ in PRINCIPALES:
            self.registrar_paciente(k, self.paciente_dict(nom, a1, a2, nac, sexo))
        for i in range(20):
            sexo = "M" if i % 2 else "H"
            nom = (NOMBRES_M if sexo == "M" else NOMBRES_H)[i // 2]
            a1, a2 = APELLIDOS[i], APELLIDOS[(i * 7 + 3) % 20]
            anio = 2014 + i % 5 if i in (0, 5, 13) else 1950 + (i * 3) % 50        # pacientes de Pediatría
            nac = f"{anio}-{1 + i % 12:02d}-{1 + (i * 5) % 28:02d}"
            self.registrar_paciente(f"r{i}", self.paciente_dict(nom, a1, a2, nac, sexo))
        print(f"  · {len(self.pac)} pacientes ({len(PRINCIPALES)} principales y 20 de relleno)")

    # ---------------------------------------------------------------- historia clínica (citas pasadas firmadas)
    def cita_directa(self, kmed, kpac, inicio, folio=None, emision=None, estado_cita="PROGRAMADA"):
        """Cita insertada directamente (solo para fechas pasadas o el día de hoy, que la API no permite agendar)."""
        M = T()
        c = M.Cita(id_paciente=self.pac[kpac]["id"], id_medico=self.med[kmed]["id"], inicio=inicio,
                   id_estado_cita=estado("estado_cita", estado_cita), registrada_por=self.recep_id,
                   registrada_en=min(inicio - dt.timedelta(days=3), self.ahora))
        db.session.add(c)
        db.session.flush()
        if folio:
            ref = M.Referencia(folio=folio, id_paciente=self.pac[kpac]["id"], id_especialidad=self.esp[self.med[kmed]["esp"]],
                               medico_general="Dr. Medicina General (consultorio 4)", motivo=MOTIVO_ESP[self.med[kmed]["esp"]],
                               fecha_emision=(emision or c.registrada_en.date()))
            db.session.add(ref)
            db.session.flush()
            db.session.add(M.CitaPrimeraVez(id_cita=c.id_cita, id_referencia=ref.id_referencia))
        db.session.commit()
        return c.id_cita

    def consulta_pasada(self, kmed, kpac, inicio, nota, plan, signos, dx="I10", folio=None):
        id_cita = self.cita_directa(kmed, kpac, inicio, folio=folio)
        r = self.api("POST", "/api/consultas", kmed, json={
            "id_cita": id_cita, "motivo": MOTIVO_ESP[self.med[kmed]["esp"]], "nota_evolucion": nota, "plan_tratamiento": plan,
            "signos": signos, "diagnosticos": [{"codigo_cie10": dx, "es_principal": True}], "firmar": False})
        firmada = inicio + dt.timedelta(minutes=25)
        db.session.execute(text("UPDATE consulta SET firmada_en = :f, version = version + 1 WHERE id_consulta = :c"),
                           {"f": firmada, "c": r["id_consulta"]})
        db.session.execute(text("UPDATE cita SET id_estado_cita = :e WHERE id_cita = :c"), {"e": estado("estado_cita", "ATENDIDA"), "c": id_cita})
        db.session.commit()
        self.consultas.setdefault(kpac, []).append(r["id_consulta"])
        return r["id_consulta"]

    def historia(self):
        P = self.pasados
        notas_maria = [
            ("Primera valoración. Hipertensión de 5 años de evolución con apego irregular al tratamiento.",
             "Iniciar losartán 50 mg cada 24 h. Dieta baja en sodio. Control en 4 semanas."),
            ("Mejoría parcial de cifras tensionales. Refiere insomnio y ansiedad.",
             "Continuar losartán. Clonazepam 2 mg por la noche por 15 días. Control en 4 semanas."),
            ("Cifras tensionales en meta. Sin efectos adversos.", "Continuar tratamiento. Seguimiento en consulta externa."),
        ]
        for (nota, plan), d, h in zip(notas_maria, (P[45], P[25], P[8]), (9, 10, 11)):
            self.consulta_pasada("ana", "maria", en(d, h), nota, plan, SIGNOS[0], folio="DEMO-REF-M01" if d == P[45] else None)
        self.consulta_pasada("ana", "roberto", en(P[30], 9, 30), "Hipertensión con daño a órgano blanco. Diabetes tipo 2 asociada.",
                             "Losartán y metformina. Laboratorios de control.", SIGNOS[1], folio="DEMO-REF-R01")
        self.consulta_pasada("ana", "roberto", en(P[12], 10, 30), "Glucosa en ayuno 132 mg/dL. Presión 140/90.",
                             "Ajuste de metformina. Control en 4 semanas.", SIGNOS[1], dx="E11.9")
        self.consulta_pasada("ana", "guadalupe", en(P[15], 12), "Palpitaciones y cefalea ocasional.", "Holter de 24 h y control.",
                             SIGNOS[2], folio="DEMO-REF-G01")
        # pacientes de Ana que después se hospitalizan u operan (necesitan atención previa con ella)
        for i, k in enumerate(("ernesto", "patricia", "alfonso", "lucia", "ramon", "teresa", "felipe", "silvia", "andres")):
            self.consulta_pasada("ana", k, en(P[20 + i * 2], 9 + i % 4), "Cardiopatía isquémica en estudio.",
                                 "Valorar manejo quirúrgico u hospitalario.", SIGNOS[i % 3], dx="I25.1", folio=f"DEMO-REF-H{i:02d}")
        # relleno con historia en otras especialidades
        for i, (k, kp) in enumerate((("jorge", "r0"), ("karla", "r2"), ("monica", "r1"), ("olga", "r3"), ("irene", "r4"))):
            esp = self.med[k]["esp"]
            hora = 15 + i % 3 if MEDICOS[[m[0] for m in MEDICOS].index(k)][5] == "VESPERTINA" else 9 + i % 3
            signos = {"peso_kg": 24, "talla_cm": 122, "frecuencia_cardiaca": 96, "temperatura_c": 36.8} if esp == "Pediatría" else SIGNOS[i % 3]
            self.consulta_pasada(k, kp, en(P[5 + i * 3], hora), f"{MOTIVO_ESP[esp]}. Exploración dirigida.",
                                 "Tratamiento sintomático y control.", signos, dx=DX_ESP[esp], folio=f"DEMO-REF-X{i:02d}")
        n = sum(len(v) for v in self.consultas.values())
        print(f"  · {n} consultas pasadas firmadas (expedientes con historia)")

    # ---------------------------------------------------------------- CU-06 recetas
    def recetas(self):
        meds = {m.clave_farmacia: m.id_medicamento for m in T().Medicamento.query.all()}

        def item(clave, dosis, frec, dias, cant, via="Oral"):
            return {"id_medicamento": meds[clave], "dosis": dosis, "via_administracion": via, "frecuencia": frec, "duracion_dias": dias, "cantidad": cant}
        m = self.consultas
        lotes = [
            (m["maria"][0], [item("LOS-50", "1 tableta", "Cada 24 h", 30, 1)]),
            (m["roberto"][0], [item("LOS-50", "1 tableta", "Cada 24 h", 30, 1), item("MET-850", "1 tableta", "Cada 12 h con alimentos", 30, 2)]),
            (m["guadalupe"][0], [item("PAR-500", "1 tableta", "Cada 8 h si hay dolor", 5, 1)]),
            (m["maria"][1], [item("CLZ-2", "1 tableta", "Por la noche", 15, 1)]),                              # controlada
            (m["roberto"][1], [item("MET-850", "1 tableta", "Cada 12 h", 30, 2), item("CLZ-2", "1/2 tableta", "Por la noche", 10, 1)]),
            (m["ernesto"][0], [item("MOR-10", "5 mg", "Cada 6 h en caso de dolor intenso", 2, 1, via="Intravenosa")]),
        ]
        self.folios_receta = []
        for idc, items in lotes:
            r = self.api("POST", "/api/recetas", "ana", json={"id_consulta": idc, "medicamentos": items,
                                                               "indicaciones": "Acudir a urgencias si presenta dolor torácico."})
            self.folios_receta.append((r["folio"], r["controlada"]))
        print("  · 6 recetas (3 normales y 3 con medicamento controlado)")

    # ---------------------------------------------------------------- CU-17 pases y citas de primera vez
    def libre(self, kmed, dia, preferidas):
        """Primer bloque libre del médico ese día entre las horas preferidas."""
        b = self.api("GET", f"/api/medicos/{self.med[kmed]['id']}/disponibilidad?desde={dia}&dias=1", "recep")["bloques"]
        for hora in preferidas:
            s = f"{dia}T{hora}:00"
            if s in b:
                return s
        if not b:
            raise Fallo(f"El médico {kmed} no tiene bloques libres el {dia}")
        return b[0]

    def referencia(self, folio, kpac, esp, emision, por_api=False):
        body = {"folio": folio, "id_paciente": self.pac[kpac]["id"], "id_especialidad": self.esp[esp],
                "medico_general": "Dra. Medicina General (consultorio 2)", "motivo": MOTIVO_ESP[esp], "fecha_emision": str(emision)}
        if por_api:
            return self.api("POST", "/api/integracion/medicina-general/referencias", modulo="MEDICINA_GENERAL", json=body)
        return self.api("POST", "/api/referencias", "recep", json=body)

    def primera_vez(self, folio, kmed, inicio):
        return self.api("POST", "/api/citas/primera-vez", "recep", json={"folio_referencia": folio, "id_medico": self.med[kmed]["id"], "inicio": inicio})

    def citas_futuras(self):
        F = self.futuros
        self.dia_ausencia = F[4]
        # pases vigentes SIN usar, para capturar la cita en vivo (Cardiología)
        for i, k in enumerate(("r17", "r18", "r19")):
            self.referencia(f"DEMO-REF-10{i + 1}", k, "Cardiología", self.hoy, por_api=(i == 0))
        # pase vencido (más de 15 días)
        self.referencia("DEMO-REF-090", "r16", "Cardiología", self.hoy - dt.timedelta(days=20))
        # escenario de ausencia: Bruno con 3 citas; Ana ocupada a las 10:00 → 2 se reasignan y 1 queda pendiente
        agenda_aus = [("bruno", "r6", "09:00"), ("bruno", "r7", "09:30"), ("bruno", "r8", "10:00"), ("ana", "r9", "10:00")]
        for j, (km, kp, hora) in enumerate(agenda_aus):
            self.referencia(f"DEMO-REF-A0{j}", kp, "Cardiología", self.hoy, por_api=(j < 2))
            self.primera_vez(f"DEMO-REF-A0{j}", km, f"{self.dia_ausencia}T{hora}:00")
        # relleno: citas de primera vez con los demás médicos en los próximos días
        relleno = [("carla", "r10"), ("carla", "r11"), ("irene", "r12"), ("jorge", "r13"), ("karla", "r14"), ("monica", "r15"),
                   ("nicolas", "r0"), ("olga", "r1"), ("hector", "r2"), ("hector", "r3"), ("irene", "r4"), ("jorge", "r5")]
        for j, (km, kp) in enumerate(relleno):
            esp = self.med[km]["esp"]
            folio = f"DEMO-REF-F{j:02d}"
            self.referencia(folio, kp, esp, self.hoy - dt.timedelta(days=j % 4))
            dia = F[(j % 8) + 1]
            self.primera_vez(folio, km, self.libre(km, dia, ["09:00", "10:30", "12:00", "15:30", "16:30", "18:00"]))
        # CU-03 seguimiento: tres citas que agenda la propia Dra. Torres
        for kp, dia, hora in (("maria", F[2], "11:00"), ("roberto", F[3], "09:30"), ("guadalupe", F[5], "12:30")):
            self.api("POST", "/api/citas/seguimiento", "ana", json={"id_paciente": self.pac[kp]["id"], "inicio": self.libre("ana", dia, [hora, "11:30", "12:00", "13:00"])})
        print(f"  · pases: 3 vigentes sin usar (DEMO-REF-101/102/103), 1 vencido (DEMO-REF-090), {4 + len(relleno)} usados en citas futuras")
        print(f"  · {4 + len(relleno)} citas de primera vez y 3 de seguimiento; escenario de ausencia el {self.dia_ausencia:%d/%m/%Y}")

    # ---------------------------------------------------------------- CU-20 ausencias ya registradas
    def ausencias(self):
        F = self.futuros
        for km, tipo, ini, fin, motivo in (
            ("carla", "VACACIONES", en(F[14], 13), en(F[15], 22), "Vacaciones programadas"),
            ("irene", "INCAPACIDAD", en(F[10], 13), en(F[10], 22), "Incapacidad por enfermedad general"),
            ("jorge", "DESCANSO", en(F[12], 6), en(F[12], 17), "Descanso por guardia"),
        ):
            tid = T().TipoAusencia.query.filter_by(nombre=tipo).one().id_tipo_ausencia
            self.api("POST", f"/api/medicos/{self.med[km]['id']}/ausencias", "admin",
                     json={"id_tipo_ausencia": tid, "inicio": iso(ini), "fin": iso(fin), "motivo": motivo})
        self.api("DELETE", f"/api/medicos/{self.med['pablo']['id']}", "admin")
        print("  · 3 ausencias registradas y 1 médico dado de baja")

    # ---------------------------------------------------------------- CU-04/05 interconsultas
    def interconsultas(self):
        motivos = ["Dolor torácico opresivo de 2 h de evolución", "Crisis hipertensiva 190/110", "Palpitaciones y síncope",
                   "Disnea súbita", "Edema de miembros inferiores", "Bradicardia sintomática", "Dolor precordial atípico",
                   "Fibrilación auricular de reciente inicio", "Hipertensión descontrolada con cefalea", "Taquicardia sostenida",
                   "Lipotimia en vía pública", "Dolor torácico postesfuerzo"]
        nacimientos = ["1960-03-01", "1955-07-12", "1972-10-05", "1948-01-30", "1966-08-19", "1958-04-27",
                       "1981-12-09", "1953-05-15", "1969-02-22", "1977-06-03", "1962-11-11", "1950-09-08"]
        self.inter = []
        for i in range(12):
            sexo = "H" if i % 2 == 0 else "M"
            nom = (NOMBRES_H if sexo == "H" else NOMBRES_M)[(i + 3) % 10]
            datos = self.paciente_dict(nom, APELLIDOS[(i + 5) % 20], APELLIDOS[(i + 11) % 20], nacimientos[i], sexo)
            r = self.api("POST", "/api/integracion/urgencias/interconsultas", modulo="URGENCIAS", json={
                "folio_urgencias": f"DEMO-URG-{i + 1:04d}", "paciente": datos, "id_especialidad": self.esp["Cardiología"],
                "medico_urgencias": "Dr. Urgencias (turno matutino)", "motivo": motivos[i]})
            self.inter.append((r["id_interconsulta"], f"DEMO-URG-{i + 1:04d}", r["id_paciente"]))
        meds = {m.clave_farmacia: m.id_medicamento for m in T().Medicamento.query.all()}
        for n, (idi, folio, _) in enumerate(self.inter[3:]):           # 0–2 quedan NUEVAS
            self.api("PATCH", f"/api/interconsultas/{idi}/asignar", "ana")
            v = self.api("POST", f"/api/interconsultas/{idi}/valoraciones", "ana", json={
                "valoracion": "Electrocardiograma sin elevación del ST. Troponinas negativas.", "plan": "Vigilancia y control ambulatorio.",
                "signos": SIGNOS[n % 3], "diagnosticos": [{"codigo_cie10": "I10", "es_principal": True}]})
            if n == 0:   # receta desde una valoración
                self.api("POST", "/api/recetas", "ana", json={"id_valoracion": v["valoracion"]["id_valoracion"], "medicamentos": [
                    {"id_medicamento": meds["LOS-50"], "dosis": "1 tableta", "via_administracion": "Oral", "frecuencia": "Cada 24 h", "duracion_dias": 30, "cantidad": 1}]})
            if n >= 3:                                                # 6–11: firma del especialista
                self.api("POST", f"/api/interconsultas/{idi}/firmas", "ana", json={"contrasena": CLAVE, "indicaciones": "Control en consulta externa de Cardiología"})
            if n >= 6:                                                # 9–11: firma de Urgencias → CERRADA
                self.api("POST", f"/api/integracion/urgencias/interconsultas/{folio}/firma", modulo="URGENCIAS", json={"firmante": "Dr. Urgencias"})
        print("  · 12 interconsultas: 3 nuevas, 3 valoradas, 3 con alta pendiente de Urgencias y 3 cerradas")

    # ---------------------------------------------------------------- CU-07/08 quirófano y CU-14 participación
    def solicitud(self, kmed, kpac, proc, dia, residentes=True, sangre=False):
        return self.api("POST", "/api/solicitudes-quirofano", kmed, json={
            "id_paciente": self.pac[kpac]["id"], "id_procedimiento": self.procs[proc], "requiere_sangre": sangre,
            "anestesiologo": "Dr. Raúl Anaya (anestesiología)", "medico_asistente": "Dra. Paula Rendón", "num_enfermeros": 3,
            "permite_residentes": residentes, "fecha_preferida": str(dia), "justificacion": "Indicación quirúrgica documentada en el expediente.",
            "insumos": [{"descripcion": "Paquete quirúrgico estándar", "cantidad": 1}, {"descripcion": "Sutura absorbible 2-0", "cantidad": 4}]})

    def quirofano(self):
        F = self.futuros
        # cirugías futuras de la Dra. Torres (docente)
        self.cx_ana = [self.solicitud("ana", k, "Revascularización coronaria", F[i * 2 + 6], sangre=True)["id_solicitud"]
                       for i, k in enumerate(("ernesto", "patricia", "alfonso"))]
        # historial: tres cirugías realizadas en el pasado
        hist = [self.solicitud("ana", k, "Revascularización coronaria", F[i + 15], sangre=True)["id_solicitud"]
                for i, k in enumerate(("teresa", "felipe", "silvia"))]
        for i, ids in enumerate(hist):
            ini = en(self.pasados[3 + i * 4], 7)
            db.session.execute(text("UPDATE programacion_quirofano SET inicio = :i, fin = :f WHERE id_solicitud = :s AND vigente"),
                               {"i": ini, "f": ini + dt.timedelta(hours=5), "s": ids})
            db.session.execute(text("UPDATE solicitud_quirofano SET id_estado_cirugia = :e, fecha_preferida = :d WHERE id_solicitud = :s"),
                               {"e": estado("estado_cirugia", "REALIZADA"), "d": ini.date(), "s": ids})
        db.session.commit()
        # cirugías del Dr. Vargas (Cirugía General, docente): sus pacientes primero se atienden con él
        self.cons_hector = self.consulta_pasada("hector", "andres", en(self.pasados[9], 9), "Colelitiasis sintomática.", "Colecistectomía programada.",
                             SIGNOS[1], dx="K80.2", folio="DEMO-REF-CG1")
        cx_hector = [self.solicitud("hector", "andres", "Colecistectomía laparoscópica", F[3])["id_solicitud"],
                     self.solicitud("hector", "r2", "Apendicectomía laparoscópica", F[5])["id_solicitud"],
                     self.solicitud("hector", "r3", "Hernioplastia inguinal", F[7])["id_solicitud"]]
        self.cx_hector = cx_hector
        print("  · 9 cirugías: 3 futuras y 3 realizadas de la Dra. Torres, 3 futuras del Dr. Vargas")

    # ---------------------------------------------------------------- CU-11/12/13/15 residentes
    def residentes(self):
        for k, doc, nom, a1, a2, grado, mat in RESIDENTES:
            correo = f"{k}.{ascii_mayus(a1).lower()}@{DOM}"
            r = self.api("POST", "/api/residentes", doc, json={
                "correo": correo, "contrasena": CLAVE, "matricula": mat, "nombres": nom, "primer_apellido": a1, "segundo_apellido": a2,
                "grado": grado, "id_especialidad": self.esp[self.med[doc]["esp"]], "fecha_ingreso": f"{self.hoy.year - int(grado[1])}-03-01",
                "actividad": f"Rotación en {self.med[doc]['esp']}"})
            self.res[k] = {"id": r["id_residente"], "correo": correo, "grado": grado, "doc": doc}
            self.api.login(k, correo)
        # CU-13: consultas vinculadas (expediente en solo lectura)
        c = self.consultas
        for k, ids in (("luis", c["maria"] + c["roberto"][:1]), ("sofia", c["guadalupe"] + c["roberto"][1:]), ("mariana", c["ernesto"])):
            self.api("POST", f"/api/residentes/{self.res[k]['id']}/consultas", "ana", json={"ids_consulta": ids})
        self.api("POST", f"/api/residentes/{self.res['daniel']['id']}/consultas", "hector", json={"ids_consulta": [self.cons_hector]})
        # CU-12/15: evaluaciones
        for k, doc, cal, com in (
            ("luis", "ana", 9.5, "Excelente integración del caso clínico y trato con el paciente."),
            ("luis", "ana", 8.7, "Buen razonamiento diagnóstico; reforzar interpretación de electrocardiograma."),
            ("luis", "ana", 9.0, "Presentación de caso clara y bien documentada."),
            ("sofia", "ana", 9.8, "Desempeño sobresaliente en quirófano como primer ayudante."),
            ("sofia", "ana", 9.2, "Buen manejo del paciente hospitalizado."),
            ("mariana", "ana", 8.0, "Adecuada historia clínica; mejorar exploración cardiovascular."),
            ("daniel", "hector", 8.9, "Técnica quirúrgica básica adecuada."),
            ("paola", "hector", 8.4, "Cumple con las guardias y notas de evolución."),
        ):
            self.api("POST", "/api/evaluaciones", doc, json={"id_residente": self.res[k]["id"], "calificacion": cal, "comentarios": com})
        print("  · 5 residentes (R1, R2, R3, R3, R4), 8 evaluaciones y consultas vinculadas")

    def participaciones(self):
        # Dra. Torres: cirugía 1 con solicitud pendiente de Luis (R3); cirugía 2 con Sofía (R4) aceptada; cirugía 3 libre para la demo
        self.api("POST", "/api/participaciones", "luis", json={"id_solicitud": self.cx_ana[0], "rol": "OBSERVADOR"})
        p = self.api("POST", "/api/participaciones", "sofia", json={"id_solicitud": self.cx_ana[1], "rol": "AUXILIAR"})
        self.api("PATCH", f"/api/participaciones/{p['id_participacion']}", "ana", json={"decision": "ACEPTADA", "comentario": "Primer ayudante"})
        # Dr. Vargas: aceptada, rechazada y pendiente
        p = self.api("POST", "/api/participaciones", "daniel", json={"id_solicitud": self.cx_hector[0], "rol": "AUXILIAR"})
        self.api("PATCH", f"/api/participaciones/{p['id_participacion']}", "hector", json={"decision": "ACEPTADA", "comentario": "Segundo ayudante"})
        p = self.api("POST", "/api/participaciones", "daniel", json={"id_solicitud": self.cx_hector[1], "rol": "OBSERVADOR"})
        self.api("PATCH", f"/api/participaciones/{p['id_participacion']}", "hector", json={"decision": "RECHAZADA", "comentario": "Cupo completo"})
        self.api("POST", "/api/participaciones", "luis", json={"id_solicitud": self.cx_hector[2], "rol": "OBSERVADOR"})
        print("  · 5 solicitudes de residentes: 2 aceptadas, 1 rechazada y 2 pendientes")

    # ---------------------------------------------------------------- CU-09/10 hospitalización y honorarios
    def hospitalizacion(self):
        def orden(kp, motivo):
            return self.api("POST", "/api/ordenes-hospitalizacion", "ana", json={
                "id_paciente": self.pac[kp]["id"], "codigo_cie10": "I25.1", "motivo": motivo,
                "indicaciones": "Monitoreo cardiaco continuo, dieta hiposódica, enoxaparina profiláctica."})["folio"]

        def respuesta(folio, ingreso, cama):
            self.api("POST", f"/api/integracion/hospitalizacion/ordenes/{folio}/respuesta", modulo="HOSPITALIZACION",
                     json={"aceptada": True, "ingreso": iso(ingreso), "cama": cama})
        # cerradas: 7, 5 y 2 días (3, 2 y 1 ciclos de honorarios)
        base = self.hoy - dt.timedelta(days=1)
        for kp, dias, cama in (("lucia", 7, "P2-05"), ("ramon", 5, "P2-07"), ("silvia", 2, "P3-01")):
            folio = orden(kp, "Angina inestable en estudio")
            ingreso = en(base - dt.timedelta(days=dias), 8)
            respuesta(folio, ingreso, cama)
            self.api("POST", f"/api/ordenes-hospitalizacion/{folio}/alta", "ana",
                     json={"contrasena": CLAVE, "indicaciones": "Dieta hiposódica; control en consulta externa en 7 días."})
            self.api("POST", f"/api/integracion/hospitalizacion/ordenes/{folio}/egreso", modulo="HOSPITALIZACION",
                     json={"egreso": iso(ingreso + dt.timedelta(days=dias))})
        # en curso: 6, 3 y 1 días
        for kp, dias, cama in (("teresa", 6, "P2-09"), ("felipe", 3, "P2-11"), ("ernesto", 1, "P3-04")):
            respuesta(orden(kp, "Insuficiencia cardiaca descompensada"), en(self.hoy - dt.timedelta(days=dias), 9), cama)
        # emitidas, pendientes de respuesta de Hospitalización
        for kp in ("patricia", "alfonso", "andres"):
            orden(kp, "Preparación preoperatoria")
        print("  · 9 órdenes de hospitalización: 3 estancias cerradas (7, 5 y 2 días), 3 en curso y 3 pendientes")

    # ---------------------------------------------------------------- CU-16 cuentas de paciente
    def cuentas_paciente(self):
        from app.security import hash_contrasena
        rol = T().Rol.query.filter_by(nombre="PACIENTE").one().id_rol
        self.cuentas = []
        for k, *_, cuenta in PRINCIPALES:
            if not cuenta:
                continue
            correo = f"{k}@{DOM}"
            u = T().Usuario(correo=correo, hash_contrasena=hash_contrasena(CLAVE), id_rol=rol)
            db.session.add(u)
            db.session.flush()
            db.session.get(T().Paciente, self.pac[k]["id"]).id_usuario = u.id_usuario
            self.cuentas.append(correo)
        db.session.commit()
        print("  · 3 cuentas de paciente")

    def todo(self):
        pasos = [("Cuentas de administración y recepción", self.cuentas_base), ("Catálogos y tarifas", self.catalogos),
                 ("Médicos", self.medicos), ("Pacientes", self.pacientes), ("Historia clínica", self.historia),
                 ("Recetas", self.recetas), ("Pases y citas", self.citas_futuras), ("Interconsultas", self.interconsultas),
                 ("Quirófano", self.quirofano), ("Residentes", self.residentes), ("Participaciones", self.participaciones),
                 ("Hospitalización", self.hospitalizacion), ("Ausencias", self.ausencias), ("Cuentas de paciente", self.cuentas_paciente)]
        for nombre, f in pasos:
            print(f"- {nombre}")
            f()
        citas_hoy(self.hoy)
        resumen()


# ====================================================================== citas de hoy y resumen
def citas_hoy(dia=None):
    """Tres citas por atender hoy con la Dra. Torres (María, Roberto y Guadalupe)."""
    from app.util import hoy
    M = T()
    dia = dia or hoy()
    ana = M.Medico.query.join(M.Usuario, M.Usuario.id_usuario == M.Medico.id_usuario).filter(M.Usuario.correo == f"ana.torres@{DOM}").first()
    if ana is None:
        raise Fallo("Primero carga los datos de demostración.")
    recep = M.Usuario.query.filter_by(correo=RECEP).one()
    activos = [estado("estado_cita", n) for n in ("PROGRAMADA", "REASIGNADA", "REPROGRAMADA")]
    jornada = db.session.get(M.Jornada, ana.id_jornada)
    ocupados = {c.inicio for c in M.Cita.query.filter(M.Cita.id_medico == ana.id_medico, db.func.date(M.Cita.inicio) == dia).all()}
    huecos = []
    for ini, fin in jornada.intervalos_consulta(dia):
        t = ini
        while t + dt.timedelta(minutes=30) <= fin:
            if t not in ocupados:
                huecos.append(t)
            t += dt.timedelta(minutes=30)
    creadas = 0
    for correo in (f"maria@{DOM}", f"roberto@{DOM}", f"guadalupe@{DOM}"):
        p = M.Paciente.query.join(M.Usuario, M.Usuario.id_usuario == M.Paciente.id_usuario).filter(M.Usuario.correo == correo).first()
        ya = M.Cita.query.filter(M.Cita.id_paciente == p.id_paciente, M.Cita.id_medico == ana.id_medico,
                                 db.func.date(M.Cita.inicio) == dia, M.Cita.id_estado_cita.in_(activos)).first()
        if ya or not huecos:
            continue
        db.session.add(M.Cita(id_paciente=p.id_paciente, id_medico=ana.id_medico, inicio=huecos.pop(0), id_estado_cita=activos[0],
                              registrada_por=recep.id_usuario, registrada_en=dt.datetime.combine(dia, dt.time(7, 0)) - dt.timedelta(days=2)))
        creadas += 1
    db.session.commit()
    print(f"- Citas por atender el {dia:%d/%m/%Y} con la Dra. Torres: {creadas} nuevas")


def resumen():
    from app.config import Configuracion
    M = T()
    url = Configuracion.get_instancia().url_front
    activos = [estado("estado_cita", n) for n in ("PROGRAMADA", "REASIGNADA", "REPROGRAMADA")]
    print("\n================ CUENTAS (contraseña de todas: Demo1234) ================")
    for u, rol in db.session.query(M.Usuario, M.Rol).join(M.Rol, M.Rol.id_rol == M.Usuario.id_rol).filter(M.Usuario.correo.like(f"%@{DOM}")).order_by(M.Rol.nombre, M.Usuario.correo):
        print(f"  {rol.nombre:<14} {u.correo}")
    print("\n================ PARA EL GUION ================")
    print("  Pases vigentes sin usar (Cardiología): DEMO-REF-101, DEMO-REF-102, DEMO-REF-103")
    print("  Pase ya utilizado (ERR-07): DEMO-REF-A00     Pase vencido (ERR-06): DEMO-REF-090")
    print("  Ausencia en vivo: Dr. Bruno Salgado (Cardiología) — tiene 3 citas el mismo día; 2 se reasignan y 1 queda pendiente")
    print("  Interconsulta con firma de Urgencias pendiente: DEMO-URG-0007 a DEMO-URG-0009")
    print("  Honorarios: Dra. Torres, estancia cerrada de 7 días (3 ciclos = $3,000; cama $1,400)")
    print("  Residente R1 sin acceso a quirófano: mariana.ortiz@demo.complejo.mx")
    print("\n  Enlaces de reprogramación (un solo uso):")
    for correo in (f"maria@{DOM}", f"roberto@{DOM}", f"guadalupe@{DOM}"):
        p = M.Paciente.query.join(M.Usuario, M.Usuario.id_usuario == M.Paciente.id_usuario).filter(M.Usuario.correo == correo).first()
        from app.util import ahora
        n = db.session.query(M.Notificacion).join(M.Cita, M.Cita.id_cita == M.Notificacion.id_cita).filter(
            M.Cita.id_paciente == p.id_paciente, M.Cita.inicio > ahora(), M.Cita.id_estado_cita.in_(activos),
            M.Notificacion.token_enlace.isnot(None), M.Notificacion.token_usado.is_(False)).order_by(M.Notificacion.id_notificacion.desc()).first()
        if n:
            print(f"    {correo:<28} {url}/reprogramar/{n.token_enlace}")


# ====================================================================== main
def main():
    ap = argparse.ArgumentParser(description="Datos de demostración del módulo de Especialidades")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--citas-hoy", action="store_true", help="agrega 3 citas por atender hoy para la Dra. Torres")
    g.add_argument("--borrar", action="store_true", help="borra solo los datos de demostración")
    g.add_argument("--recargar", action="store_true", help="borra y vuelve a cargar los datos de demostración")
    g.add_argument("--resumen", action="store_true", help="muestra cuentas, folios y enlaces")
    a = ap.parse_args()
    app = create_app()
    with app.app_context():
        try:
            if a.citas_hoy:
                citas_hoy()
            elif a.resumen:
                resumen()
            elif a.borrar:
                borrar_demo()
            else:
                if hay_demo():
                    if not a.recargar:
                        print("Ya hay datos de demostración. Usa --recargar para borrarlos y cargarlos de nuevo, o --borrar.")
                        return 1
                    borrar_demo()
                print("Cargando datos de demostración (puede tardar varios minutos con Neon)...")
                Carga(app).todo()
        except Fallo as e:
            db.session.rollback()
            print(f"\nERROR: {e}")
            print("Lo que ya se guardó se puede quitar con:  python tools/cargar_demo.py --borrar")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
