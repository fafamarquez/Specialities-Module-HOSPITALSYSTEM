# -*- coding: utf-8 -*-
"""Pruebas de integración de los casos de uso y reglas de negocio (se ejecutan en orden y comparten estado)."""
import datetime as dt
import pytest
from sqlalchemy import text

S = {}          # estado compartido entre pruebas


def dia(offset):
    """Fecha futura que no sea día festivo."""
    from app.db import db
    from app.util import hoy
    fest = {r[0] for r in db.session.execute(text("SELECT fecha FROM dia_festivo"))}
    d = hoy() + dt.timedelta(days=offset)
    while d in fest:
        d += dt.timedelta(days=1)
    return d


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


def login(client, correo, clave="Secreta123"):
    r = client.post("/api/auth/login", json={"correo": correo, "contrasena": clave})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["token"]


def cod(r):
    return r.get_json().get("codigo")


@pytest.fixture(autouse=True)
def ctx(app):
    with app.app_context():
        yield


# ---------------------------------------------------------------- autenticación y administración
def test_01_login(client):
    r = client.post("/api/auth/login", json={"correo": "admin@complejo.mx", "contrasena": "mala"})
    assert r.status_code == 401 and cod(r) == "ERR-01"
    S["admin"] = login(client, "admin@complejo.mx")
    S["recep"] = login(client, "recepcion@complejo.mx")
    assert client.get("/api/especialidades").status_code == 401


def test_02_especialidades_y_tarifas(client):
    r = client.post("/api/especialidades", headers=h(S["admin"]), json={"nombre": "Geriatría", "tipo": "CLINICA", "tarifa": 1000})
    assert r.status_code == 422 and cod(r) == "ERR-22"                   # RN-04: mínimo $1,200
    r = client.post("/api/especialidades", headers=h(S["admin"]), json={"nombre": "Geriatría", "tipo": "CLINICA", "tarifa": 1500})
    assert r.status_code == 201
    r = client.post("/api/especialidades", headers=h(S["admin"]), json={"nombre": "Geriatría", "tipo": "CLINICA"})
    assert r.status_code == 409 and cod(r) == "ERR-23"
    esp = {e["nombre"]: e for e in client.get("/api/especialidades", headers=h(S["admin"])).get_json()["especialidades"]}
    assert esp["Cardiología"]["tarifa_vigente"] == 1800
    S["cardio"], S["cirugia"] = esp["Cardiología"]["id_especialidad"], esp["Cirugía General"]["id_especialidad"]
    r = client.post(f"/api/especialidades/{S['cardio']}/tarifas", headers=h(S["admin"]), json={"monto": 2100, "vigente_desde": "2027-01-01"})
    assert cod(r) == "ERR-22"


def _medico(client, correo, cedula, nombre, esp, jornada, docente=False):
    r = client.post("/api/medicos", headers=h(S["admin"]), json={
        "correo": correo, "contrasena": "Secreta123", "cedula_profesional": cedula, "nombres": nombre, "primer_apellido": "Prueba",
        "id_especialidad": esp, "id_jornada": jornada, "institucion_egreso": "IPN", "domicilio": "Av. Hospital 100",
        "telefono": "5512345678", "es_docente": docente, "fecha_contratacion": "2024-01-15"})
    assert r.status_code == 201, r.get_json()
    return r.get_json()["id_medico"]


def test_03_medicos(client):
    S["A"] = _medico(client, "ana@complejo.mx", "1234567", "Ana", S["cardio"], 1, docente=True)    # matutina, docente
    S["B"] = _medico(client, "beto@complejo.mx", "2345678", "Beto", S["cardio"], 1)
    S["C"] = _medico(client, "caro@complejo.mx", "3456789", "Caro", S["cirugia"], 2)               # vespertina
    r = client.post("/api/medicos", headers=h(S["admin"]), json={"correo": "otro@complejo.mx", "contrasena": "Secreta123", "cedula_profesional": "1234567",
                    "nombres": "X", "primer_apellido": "Y", "id_especialidad": S["cardio"], "id_jornada": 1, "institucion_egreso": "IPN",
                    "domicilio": "x", "telefono": "5512345678", "fecha_contratacion": "2024-01-01"})
    assert cod(r) == "ERR-23"
    for k, c in (("tA", "ana@complejo.mx"), ("tB", "beto@complejo.mx"), ("tC", "caro@complejo.mx")):
        S[k] = login(client, c)
    assert client.get("/api/medicos", headers=h(S["tA"])).status_code == 200
    assert cod(client.post("/api/especialidades", headers=h(S["tA"]), json={"nombre": "X", "tipo": "CLINICA"})) == "ERR-02"


# ---------------------------------------------------------------- citas de primera vez (CU-17, RN-01, RN-15)
PAC = {"curp": "PELJ720101HDFRPN09", "nombres": "Juan", "primer_apellido": "Pérez", "segundo_apellido": "López",
       "fecha_nacimiento": "1972-01-01", "sexo": "H", "telefono": "5511111111", "correo": "juan@correo.mx"}


def test_04_primera_vez(client):
    from app.util import hoy
    r = client.post("/api/referencias", headers=h(S["recep"]), json={"folio": "REF-VIEJA", "paciente": PAC, "id_especialidad": S["cardio"],
                    "medico_general": "MG-01", "motivo": "Dolor torácico", "fecha_emision": str(hoy() - dt.timedelta(days=20))})
    assert r.status_code == 201 and r.get_json()["vigente"] is False
    r = client.post("/api/referencias", headers=h(S["recep"]), json={"folio": "REF-001", "paciente": PAC, "id_especialidad": S["cardio"],
                    "medico_general": "MG-01", "motivo": "Dolor torácico", "fecha_emision": str(hoy())})
    S["pac"] = r.get_json()["id_paciente"]
    d1 = dia(1)
    S["d1"] = d1
    bloques = client.get(f"/api/medicos/{S['A']}/disponibilidad?desde={d1}&dias=1", headers=h(S["recep"])).get_json()["bloques"]
    assert f"{d1}T09:00:00" in bloques and f"{d1}T14:00:00" not in bloques and f"{d1}T16:30:00" in bloques   # RN-15 ∩ jornada 6–17
    base = {"id_medico": S["A"], "inicio": f"{d1}T10:00:00"}
    assert cod(client.post("/api/citas/primera-vez", headers=h(S["recep"]), json={**base, "folio_referencia": "NO-EXISTE"})) == "ERR-05"
    assert cod(client.post("/api/citas/primera-vez", headers=h(S["recep"]), json={**base, "folio_referencia": "REF-VIEJA"})) == "ERR-06"
    r = client.post("/api/citas/primera-vez", headers=h(S["recep"]), json={**base, "folio_referencia": "REF-001", "inicio": f"{d1}T14:30:00"})
    assert cod(r) == "ERR-08"
    r = client.post("/api/citas/primera-vez", headers=h(S["recep"]), json={**base, "folio_referencia": "REF-001"})
    assert r.status_code == 201, r.get_json()
    assert r.get_json()["codigo"] == "MSG-02" and r.get_json()["tipo"] == "PRIMERA_VEZ"
    S["cita1"] = r.get_json()["id_cita"]
    assert cod(client.post("/api/citas/primera-vez", headers=h(S["recep"]), json={**base, "folio_referencia": "REF-001"})) == "ERR-07"
    client.post("/api/referencias", headers=h(S["recep"]), json={"folio": "REF-002", "id_paciente": S["pac"], "id_especialidad": S["cardio"],
                "medico_general": "MG-01", "motivo": "Control", "fecha_emision": str(hoy())})
    assert cod(client.post("/api/citas/primera-vez", headers=h(S["recep"]), json={**base, "folio_referencia": "REF-002"})) == "ERR-09"
    r = client.post("/api/citas/primera-vez", headers=h(S["recep"]), json={"id_medico": S["C"], "inicio": f"{d1}T15:00:00", "folio_referencia": "REF-002"})
    assert cod(r) == "ERR-07"                                                  # otra especialidad


# ---------------------------------------------------------------- atención (CU-02), seguimiento (CU-03), expediente (CU-01)
def _cita_hoy(id_medico, id_paciente, hora=8):
    """Cita de hoy (ya pasada) insertada directamente para poder atenderla."""
    from app.db import db
    from app.models import tablas as T
    from app.util import hoy
    c = T.Cita(id_paciente=id_paciente, id_medico=id_medico, inicio=dt.datetime.combine(hoy(), dt.time(hora, 0)) - dt.timedelta(days=1),
               id_estado_cita=1, registrada_por=1)
    db.session.add(c)
    db.session.commit()
    return c.id_cita


def test_05_consulta(client):
    S["cita_hoy"] = _cita_hoy(S["A"], S["pac"])
    base = {"id_cita": S["cita_hoy"], "motivo": "Dolor torácico", "nota_evolucion": "Paciente estable.", "plan_tratamiento": "Control en 2 semanas"}
    r = client.post("/api/consultas", headers=h(S["tA"]), json={**base, "firmar": True})
    assert cod(r) == "ERR-03"                                                   # falta diagnóstico principal
    r = client.post("/api/consultas", headers=h(S["tB"]), json=base)
    assert cod(r) == "ERR-02"
    r = client.post("/api/consultas", headers=h(S["tA"]), json={**base, "firmar": True,
                    "signos": {"peso_kg": 82, "talla_cm": 172, "presion_sistolica": 150, "presion_diastolica": 95, "frecuencia_cardiaca": 80},
                    "diagnosticos": [{"codigo_cie10": "I10", "es_principal": True}]})
    assert r.status_code == 201, r.get_json()
    S["consulta"] = r.get_json()["id_consulta"]
    assert r.get_json()["firmada_en"] is not None
    r = client.post("/api/consultas", headers=h(S["tA"]), json={**base, "version": 1})
    assert cod(r) in ("ERR-04", "ERR-26")                                       # cita ya ATENDIDA / consulta firmada (RNF-4)
    pdf = client.get(f"/api/consultas/{S['consulta']}/reporte.pdf", headers=h(S["tA"]))
    assert pdf.status_code == 200 and pdf.data[:4] == b"%PDF"


def test_06_seguimiento_y_expediente(client):
    d2 = dia(2)
    assert cod(client.post("/api/citas/seguimiento", headers=h(S["tB"]), json={"id_paciente": S["pac"], "inicio": f"{d2}T09:00:00"})) == "ERR-10"
    r = client.post("/api/citas/seguimiento", headers=h(S["tA"]), json={"id_paciente": S["pac"], "inicio": f"{d2}T09:00:00"})
    assert r.status_code == 201 and r.get_json()["tipo"] == "SEGUIMIENTO"
    r = client.get(f"/api/pacientes/{S['pac']}/expediente", headers=h(S["tA"]))
    assert r.status_code == 200 and r.get_json()["consultas"][0]["diagnosticos"][0]["codigo_cie10"] == "I10"
    assert cod(client.get(f"/api/pacientes/{S['pac']}/expediente", headers=h(S["tC"]))) == "ERR-02"
    assert any(p["id_paciente"] == S["pac"] for p in client.get("/api/especialistas/me/pacientes?q=juan", headers=h(S["tA"])).get_json()["pacientes"])


# ---------------------------------------------------------------- recetas (CU-06, RN-07..15)
def test_07_receta(client):
    from app.models import tablas as T
    meds = {m.clave_farmacia: m.id_medicamento for m in T.Medicamento.query.all()}
    b = client.get(f"/api/recetas/borrador?id_consulta={S['consulta']}", headers=h(S["tA"])).get_json()
    assert b["faltantes"] == [] and b["paciente"]["edad"] >= 54
    item = {"dosis": "1 tableta", "via_administracion": "Oral", "frecuencia": "Cada 24 h", "duracion_dias": 30, "cantidad": 1}
    r = client.post("/api/recetas", headers=h(S["recep"]), json={"id_consulta": S["consulta"], "medicamentos": [{"id_medicamento": meds["CLZ-2"], **item}]})
    assert cod(r) == "ERR-02"
    r = client.post("/api/recetas", headers=h(S["tA"]), json={"id_consulta": S["consulta"],
                    "medicamentos": [{"id_medicamento": meds["LOS-50"], **item}, {"id_medicamento": meds["CLZ-2"], **item}]})
    assert r.status_code == 201, r.get_json()
    j = r.get_json()
    assert j["controlada"] and j["paciente"]["peso_kg"] == 82 and j["medico"]["cedula"] == "1234567" and j["diagnostico"].startswith("I10")
    from app.db import db
    esperado = db.session.execute(text("SELECT sumar_horas_habiles(:d, 72)"), {"d": dt.datetime.fromisoformat(j["emitida_en"])}).scalar()
    assert dt.datetime.fromisoformat(j["vigencia_hasta"]) == esperado            # Python y SQL calculan igual (RN-07)
    S["folio"] = j["folio"]
    r = client.get(f"/api/integracion/farmacia/recetas/{S['folio']}", headers={"X-API-Key": "k-far"})
    assert r.status_code == 200 and "surtible_ahora" in r.get_json()
    assert client.get(f"/api/integracion/farmacia/recetas/{S['folio']}", headers={"X-API-Key": "mala"}).status_code == 403
    assert client.get(f"/api/recetas/{S['folio']}/pdf", headers=h(S["tA"])).data[:4] == b"%PDF"


# ---------------------------------------------------------------- ausencias y reprogramación (CU-20, CU-16, RN-03, RN-16)
def test_08_ausencia_reasigna(client):
    from app.models import tablas as T
    d1 = S["d1"]
    r = client.post(f"/api/medicos/{S['A']}/ausencias", headers=h(S["admin"]),
                    json={"id_tipo_ausencia": 4, "inicio": f"{d1}T06:00:00", "fin": f"{d1}T17:00:00", "motivo": "Incidente"})
    assert r.status_code == 201, r.get_json()
    assert r.get_json()["resumen"]["reasignadas"][0]["id_medico_nuevo"] == S["B"]
    from app.db import db
    c = db.session.get(T.Cita, S["cita1"])
    db.session.refresh(c)
    assert c.id_medico == S["B"] and T.HistorialCita.query.filter_by(id_cita=S["cita1"]).count() == 1
    r = client.post(f"/api/medicos/{S['B']}/ausencias", headers=h(S["admin"]),
                    json={"id_tipo_ausencia": 4, "inicio": f"{d1}T06:00:00", "fin": f"{d1}T17:00:00"})
    assert r.get_json()["resumen"]["pendientes"][0]["codigo"] == "ERR-12"       # nadie de Cardiología libre


def test_09_paciente_reprograma(client):
    from app.models import tablas as T
    n = T.Notificacion.query.filter(T.Notificacion.id_cita == S["cita1"], T.Notificacion.token_enlace.isnot(None)) \
        .order_by(T.Notificacion.id_notificacion.desc()).first()
    r = client.get(f"/api/citas/reprogramar/{n.token_enlace}")
    assert r.status_code == 200 and r.get_json()["opciones"]
    d3 = dia(3)
    r = client.put(f"/api/citas/reprogramar/{n.token_enlace}", json={"id_medico": S["A"], "inicio": f"{d3}T11:30:00"})
    assert r.status_code == 200, r.get_json()
    assert r.get_json()["estado"] == "PROGRAMADA"
    assert cod(client.put(f"/api/citas/reprogramar/{n.token_enlace}", json={"id_medico": S["A"], "inicio": f"{d3}T12:00:00"})) == "ERR-11"


# ---------------------------------------------------------------- interconsulta y alta conjunta (CU-04, CU-05, RN-11)
INTER = {"folio_urgencias": "URG-0001", "paciente": PAC, "id_especialidad": None, "medico_urgencias": "MU-01", "motivo": "Dolor torácico agudo"}


def test_10_interconsulta(client):
    body = {**INTER, "id_especialidad": S["cardio"]}
    assert client.post("/api/integracion/urgencias/interconsultas", json=body).status_code == 403
    r = client.post("/api/integracion/urgencias/interconsultas", json=body, headers={"X-API-Key": "k-urg"})
    assert r.status_code == 201
    S["inter"] = r.get_json()["id_interconsulta"]
    assert any(i["id_interconsulta"] == S["inter"] for i in client.get("/api/interconsultas", headers=h(S["tB"])).get_json()["interconsultas"])
    assert client.patch(f"/api/interconsultas/{S['inter']}/asignar", headers=h(S["tA"])).status_code == 200
    assert cod(client.patch(f"/api/interconsultas/{S['inter']}/asignar", headers=h(S["tB"]))) == "ERR-13"
    r = client.post(f"/api/interconsultas/{S['inter']}/valoraciones", headers=h(S["tA"]), json={
        "valoracion": "Sin datos de síndrome coronario.", "signos": {"peso_kg": 82, "talla_cm": 172},
        "diagnosticos": [{"codigo_cie10": "I10", "es_principal": True}]})
    assert r.status_code == 201 and r.get_json()["interconsulta"]["estado"] == "VALORADA"
    S["valoracion"] = r.get_json()["valoracion"]["id_valoracion"]


def test_11_alta_conjunta(client):
    url = f"/api/interconsultas/{S['inter']}/firmas"
    assert cod(client.post(url, headers=h(S["tA"]), json={"contrasena": "mala"})) == "ERR-04"
    r = client.post(url, headers=h(S["tA"]), json={"contrasena": "Secreta123", "indicaciones": "Control en consulta externa"})
    assert r.status_code == 202 and r.get_json()["estado"] == "ALTA_PENDIENTE" and r.get_json()["aviso"]["codigo"] == "ERR-14"
    assert cod(client.post(url, headers=h(S["tA"]), json={"contrasena": "Secreta123"})) == "ERR-23"     # una firma por rol
    r = client.post("/api/integracion/urgencias/interconsultas/URG-0001/firma", headers={"X-API-Key": "k-urg"}, json={"firmante": "MU-01"})
    assert r.status_code == 200 and r.get_json()["estado"] == "CERRADA" and r.get_json()["codigo"] == "MSG-06"
    assert cod(client.post(f"/api/interconsultas/{S['inter']}/valoraciones", headers=h(S["tA"]), json={"valoracion": "x"})) == "ERR-13"


# ---------------------------------------------------------------- quirófano (CU-07, RN-09..12) y residentes (CU-11..15)
def test_12_quirofano(client):
    from app.models import tablas as T
    _cita_hoy(S["C"], S["pac"], hora=16)
    proc = {p.nombre: p.id_procedimiento for p in T.Procedimiento.query.all()}
    d1 = S["d1"]
    base = {"id_paciente": S["pac"], "id_procedimiento": proc["Apendicectomía laparoscópica"], "requiere_sangre": False,
            "anestesiologo": "AN-01", "num_enfermeros": 2, "fecha_preferida": str(d1), "justificacion": "Apendicitis",
            "permite_residentes": True, "insumos": [{"descripcion": "Trócar 10 mm", "cantidad": 2}]}
    r = client.post("/api/solicitudes-quirofano", headers=h(S["tC"]), json={**base, "inicio_preferido": f"{d1}T16:00:00"})
    assert cod(r) == "ERR-17"                                         # RN-09: no se elige horario manualmente
    r = client.post("/api/solicitudes-quirofano", headers=h(S["tC"]), json={**base, "id_quirofano": 1})
    assert cod(r) == "ERR-17"
    r = client.post("/api/solicitudes-quirofano", headers=h(S["tC"]), json=base)     # vespertina: ventana de 11:00 a 24:00
    assert r.status_code == 201, r.get_json()
    p = r.get_json()["programacion"]
    assert p["inicio"] == f"{d1}T11:00:00" and p["fin"] == f"{d1}T12:30:00"
    S["cirugia"] = r.get_json()["id_solicitud"]
    r = client.post("/api/solicitudes-quirofano", headers=h(S["tC"]), json=base)
    assert r.get_json()["programacion"]["inicio"] == f"{d1}T12:30:00"   # el cirujano ya está ocupado de 11:00 a 12:30
    from app.db import db
    db.session.add(T.Cita(id_paciente=S["pac"], id_medico=S["C"], inicio=dt.datetime.combine(d1, dt.time(15, 0)), id_estado_cita=1, registrada_por=1))
    db.session.commit()
    r = client.post("/api/solicitudes-quirofano", headers=h(S["tC"]), json=base)
    assert r.get_json()["programacion"]["inicio"] == f"{d1}T15:30:00"   # no se encima a la cita de 15:00 del cirujano y del paciente
    import app.services.motor_quirofano as mq
    mq.DIAS_BUSQUEDA, antes = 0, mq.DIAS_BUSQUEDA
    try:
        r = client.post("/api/solicitudes-quirofano", headers=h(S["tC"]), json=base)
        assert r.status_code == 409 and cod(r) == "ERR-18"           # sin hueco: no queda solicitud colgada
    finally:
        mq.DIAS_BUSQUEDA = antes
    assert T.SolicitudQuirofano.query.filter_by(id_medico=S["C"]).count() == 3
    bloques = client.get(f"/api/medicos/{S['C']}/disponibilidad?desde={d1}&dias=1", headers=h(S["recep"])).get_json()["bloques"]
    assert f"{d1}T13:00:00" not in bloques and f"{d1}T16:00:00" not in bloques and f"{d1}T17:00:00" in bloques   # cirugías del médico
    db.session.add(T.Cita(id_paciente=S["pac"], id_medico=S["A"], inicio=dt.datetime.combine(d1, dt.time(17, 0)), id_estado_cita=1, registrada_por=1))
    db.session.commit()
    from app.util import hoy
    client.post("/api/referencias", headers=h(S["recep"]), json={"folio": "REF-CG", "id_paciente": S["pac"], "id_especialidad": db.session.get(T.Medico, S["C"]).id_especialidad,
                "medico_general": "MG-01", "motivo": "Valoración quirúrgica", "fecha_emision": str(hoy())})
    r = client.post("/api/citas/primera-vez", headers=h(S["recep"]), json={"id_medico": S["C"], "inicio": f"{d1}T17:00:00", "folio_referencia": "REF-CG"})
    assert cod(r) == "ERR-32"                                         # el médico está libre, pero el paciente tiene otra cita
    r = client.post("/api/solicitudes-quirofano", headers=h(S["tC"]), json=base)
    assert r.get_json()["programacion"]["inicio"] == f"{d1}T17:30:00"   # tampoco se encima a la cita del paciente con otro médico
    assert cod(client.post("/api/solicitudes-quirofano", headers=h(S["tB"]), json=base)) == "ERR-02"
    r = client.post("/api/solicitudes-quirofano", headers=h(S["tA"]), json={**base, "es_emergencia": True})
    assert cod(r) == "ERR-03"                                         # RN-10: emergencia sin interconsulta
    r = client.post("/api/solicitudes-quirofano", headers=h(S["tA"]), json={**base, "es_emergencia": True, "id_interconsulta": S["inter"]})
    assert r.status_code == 201 and r.get_json()["programacion"] is not None
    assert len(client.get("/api/especialistas/me/cirugias?periodo=futuras", headers=h(S["tC"])).get_json()["cirugias"]) == 4


def test_13_residentes(client):
    res = {"contrasena": "Secreta123", "primer_apellido": "Residente", "id_especialidad": S["cardio"], "fecha_ingreso": "2024-03-01",
           "actividad": "Consulta externa de Cardiología"}
    assert cod(client.post("/api/residentes", headers=h(S["tB"]), json={**res, "correo": "x@x.mx", "matricula": "X", "nombres": "X", "grado": "R3"})) == "ERR-02"
    r = client.post("/api/residentes", headers=h(S["tA"]), json={**res, "correo": "luis@complejo.mx", "matricula": "R2026001", "nombres": "Luis", "grado": "R3"})
    assert r.status_code == 201, r.get_json()
    S["R3"] = r.get_json()["id_residente"]
    r = client.post("/api/residentes", headers=h(S["tA"]), json={**res, "correo": "mar@complejo.mx", "matricula": "R2026002", "nombres": "Mar", "grado": "R1"})
    S["R1"] = r.get_json()["id_residente"]
    S["tR3"], S["tR1"] = login(client, "luis@complejo.mx"), login(client, "mar@complejo.mx")
    assert cod(client.get(f"/api/pacientes/{S['pac']}/expediente", headers=h(S["tR3"]))) == "ERR-02"
    r = client.post(f"/api/residentes/{S['R3']}/consultas", headers=h(S["tA"]), json={"ids_consulta": [S["consulta"]]})
    assert r.status_code == 201
    r = client.get(f"/api/pacientes/{S['pac']}/expediente", headers=h(S["tR3"]))
    assert r.status_code == 200 and r.get_json()["solo_lectura"] is True       # RN-12
    assert cod(client.post("/api/consultas", headers=h(S["tR3"]), json={"id_cita": 1, "motivo": "x", "nota_evolucion": "x"})) == "ERR-21"


def test_14_participacion(client):
    assert cod(client.get("/api/cirugias/disponibles-residentes", headers=h(S["tR1"]))) == "ERR-19"
    disponibles = client.get("/api/cirugias/disponibles-residentes", headers=h(S["tR3"])).get_json()["cirugias"]
    assert any(c["id_solicitud"] == S["cirugia"] for c in disponibles)
    r = client.post("/api/participaciones", headers=h(S["tR3"]), json={"id_solicitud": S["cirugia"], "rol": "OBSERVADOR"})
    assert r.status_code == 201 and r.get_json()["codigo"] == "MSG-09"
    pid = r.get_json()["id_participacion"]
    assert cod(client.post("/api/participaciones", headers=h(S["tR3"]), json={"id_solicitud": S["cirugia"], "rol": "OBSERVADOR"})) == "ERR-23"
    assert cod(client.post("/api/participaciones", headers=h(S["tR1"]), json={"id_solicitud": S["cirugia"], "rol": "OBSERVADOR"})) == "ERR-19"
    assert cod(client.patch(f"/api/participaciones/{pid}", headers=h(S["tA"]), json={"decision": "ACEPTADA"})) == "ERR-02"
    assert cod(client.patch(f"/api/participaciones/{pid}", headers=h(S["tC"]), json={"decision": "ACEPTADA"})) == "ERR-20"   # C no es docente
    r = client.patch(f"/api/participaciones/{pid}", headers=h(S["tC"]), json={"decision": "RECHAZADA", "comentario": "Sin docente en el equipo"})
    assert r.status_code == 200 and r.get_json()["estado"] == "RECHAZADA"


def test_15_evaluacion(client):
    assert cod(client.post("/api/evaluaciones", headers=h(S["tA"]), json={"id_residente": S["R3"], "calificacion": 11, "comentarios": "x"})) == "ERR-27"
    assert cod(client.post("/api/evaluaciones", headers=h(S["tB"]), json={"id_residente": S["R3"], "calificacion": 9, "comentarios": "x"})) == "ERR-02"
    r = client.post("/api/evaluaciones", headers=h(S["tA"]), json={"id_residente": S["R3"], "calificacion": 9.5, "comentarios": "Buen desempeño"})
    assert r.status_code == 201
    r = client.get("/api/residentes/me/evaluaciones", headers=h(S["tR3"]))
    assert r.get_json()["promedio"] == 9.5


# ---------------------------------------------------------------- hospitalización y honorarios (CU-09, CU-10, RN-13)
def test_16_hospitalizacion_y_honorarios(client):
    from app.util import ahora
    body = {"id_paciente": S["pac"], "codigo_cie10": "I10", "motivo": "Crisis hipertensiva", "indicaciones": "Monitoreo continuo"}
    r = client.post("/api/ordenes-hospitalizacion", headers=h(S["tA"]), json=body)
    assert r.status_code == 201 and r.get_json()["codigo"] == "MSG-08"
    folio = r.get_json()["folio"]
    assert cod(client.post("/api/ordenes-hospitalizacion", headers=h(S["tA"]), json=body)) == "ERR-29"
    ingreso = (ahora() - dt.timedelta(days=7)).replace(hour=8, minute=0)
    r = client.post(f"/api/integracion/hospitalizacion/ordenes/{folio}/respuesta", headers={"X-API-Key": "k-hos"},
                    json={"aceptada": True, "ingreso": ingreso.isoformat(), "cama": "P2-05"})
    assert r.status_code == 200 and r.get_json()["estancia"] is not None
    egreso = {"egreso": (ingreso + dt.timedelta(days=7)).isoformat()}
    url_egreso = f"/api/integracion/hospitalizacion/ordenes/{folio}/egreso"
    assert cod(client.post(url_egreso, headers={"X-API-Key": "k-hos"}, json=egreso)) == "ERR-31"     # RN-11: falta el alta del especialista
    alta = {"contrasena": "Secreta123", "indicaciones": "Dieta hiposódica; control en consulta externa en 7 días"}
    url_alta = f"/api/ordenes-hospitalizacion/{folio}/alta"
    assert cod(client.post(url_alta, headers=h(S["tB"]), json=alta)) == "ERR-02"                    # solo el especialista tratante
    assert cod(client.post(url_alta, headers=h(S["tA"]), json={**alta, "contrasena": "mala"})) == "ERR-04"
    r = client.post(url_alta, headers=h(S["tA"]), json=alta)
    assert r.status_code == 201 and r.get_json()["codigo"] == "MSG-13" and r.get_json()["alta"] is not None
    assert cod(client.post(url_alta, headers=h(S["tA"]), json=alta)) == "ERR-23"
    r = client.post(url_egreso, headers={"X-API-Key": "k-hos"}, json=egreso)
    assert r.get_json()["estado"] == "CERRADA"
    r = client.get(f"/api/especialistas/me/honorarios-hospitalizacion?desde={(ingreso - dt.timedelta(days=1)).date()}", headers=h(S["tA"]))
    e = r.get_json()["estancias"][0]
    assert e["dias"] == 7 and e["ciclos"] == 3 and r.get_json()["total"] == 3000      # RN-13: 7 días = 3+2+2 → 3 ciclos de $1,000
    assert float(e["cargo_cama"]) == 1400 and r.get_json()["total_cama"] == 1400       # cama: 7 × $200
    from app.models.tablas import TarifaHospitalizacion
    assert [TarifaHospitalizacion.ciclos(n) for n in range(0, 8)] == [1, 1, 1, 1, 2, 2, 2, 3]   # 2→1, 5→2, 6→2 (ejemplos de RN-13)
    assert client.get("/api/tarifas-cama", headers=h(S["admin"])).get_json()["tarifas"][0]["monto_dia"] == 200
    assert client.post("/api/ordenes-hospitalizacion", headers=h(S["tA"]), json=body).status_code == 201   # tras el egreso se permite otra


# ---------------------------------------------------------------- bajas y documentación
def test_17_baja_con_compromisos(client):
    assert cod(client.delete(f"/api/medicos/{S['C']}", headers=h(S["admin"]))) == "ERR-24"


def test_18_openapi(client):
    spec = client.get("/docs/openapi.json").get_json()
    assert len(spec["paths"]) >= 55
    cuerpo = spec["paths"]["/api/citas/primera-vez"]["post"]["requestBody"]["content"]["application/json"]["schema"]
    assert cuerpo


def test_19_calendario_habil(app):
    """RN-07: ejemplos de la ficha y emisión en fin de semana."""
    from app.services.calendario import CalendarioHabil
    k = CalendarioHabil()
    D = dt.datetime
    assert k.sumar_horas_habiles(D(2026, 12, 7, 10), 72) == D(2026, 12, 10, 10)
    assert k.sumar_horas_habiles(D(2026, 12, 10, 12), 72) == D(2026, 12, 15, 12)
    assert k.sumar_horas_habiles(D(2026, 12, 11, 9), 72) == D(2026, 12, 16, 9)
    assert k.sumar_horas_habiles(D(2026, 12, 6, 15, 46), 72) == D(2026, 12, 10)          # domingo: cuenta desde el lunes
    assert k.sumar_horas_habiles(D(2026, 12, 24, 10), 72) == D(2026, 12, 30, 10)         # excluye el 25 (festivo)
    assert k.surtible(D(2026, 12, 8, 11), D(2026, 12, 10)) and not k.surtible(D(2026, 12, 8, 15), D(2026, 12, 10))


def test_20_migraciones_al_dia(app):
    """Los modelos y la base migrada coinciden: autogenerate no propone cambios (RT-7)."""
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext
    from app.db import db
    with db.engine.connect() as c:
        ctx = MigrationContext.configure(c)
        assert ctx.get_current_revision() == "0002"
        assert compare_metadata(ctx, db.metadata) == []


def test_21_minimo_especialidades(client):
    """RN-04: el catálogo conserva al menos 20 especialidades activas (ERR-30)."""
    esp = {e["nombre"]: e["id_especialidad"] for e in client.get("/api/especialidades", headers=h(S["admin"])).get_json()["especialidades"]}
    assert client.delete(f"/api/especialidades/{esp['Geriatría']}", headers=h(S["admin"])).status_code == 200      # 21 -> 20
    assert cod(client.delete(f"/api/especialidades/{esp['Dermatología']}", headers=h(S["admin"]))) == "ERR-30"
