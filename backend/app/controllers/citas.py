# -*- coding: utf-8 -*-
"""CitaController: pacientes y pases de referencia (Recepción), cita de primera vez (CU-17), seguimiento (CU-03)
y consulta/reprogramación de citas por el paciente (CU-16)."""
import datetime as dt
from flask import g
from flask_smorest import Blueprint
from app.controllers import obtener
from app.db import db
from app.errores import NegocioError, mensaje
from app.models.dominio import id_estado, nombre_estado, CitaMixin
from app.schemas import PacienteIn, ReferenciaIn, CitaPrimeraVezIn, CitaSeguimientoIn, ReprogramarIn, BusquedaQuery
from app.security import requiere, requiere_modulo, medico_actual, paciente_actual, ESPECIALISTA, RECEPCION, PACIENTE, ADMIN
from app.services import disponibilidad as disp
from app.services.bitacora import registrar
from app.services.notificaciones import notificar_paciente
from app.util import fila, filas, ahora, hoy, nombre_completo

blp = Blueprint("citas", __name__, url_prefix="/api", description="CitaController — referencias, citas y reprogramación")


def _T():
    from app.models import tablas as T
    return T


def _cita_dict(c):
    T = _T()
    m = db.session.get(T.Medico, c.id_medico)
    pv = db.session.get(T.CitaPrimeraVez, c.id_cita)
    return {**fila(c), "estado": nombre_estado("estado_cita", c.id_estado_cita), "medico": nombre_completo(m),
            "especialidad": db.session.get(T.Especialidad, m.id_especialidad).nombre, "tipo": "PRIMERA_VEZ" if pv else "SEGUIMIENTO"}


def _upsert_paciente(d):
    T = _T()
    p = T.Paciente.query.filter_by(curp=d["curp"]).first()
    if p is None:
        p = T.Paciente(**d)
        db.session.add(p)
        db.session.flush()
    else:
        for k in ("telefono", "correo", "id_externo"):
            if d.get(k):
                setattr(p, k, d[k])
    return p


# ------------------------------------------------------------------ pacientes (réplica mínima)
@blp.route("/pacientes", methods=["POST"])
@requiere(RECEPCION, ADMIN)
@blp.arguments(PacienteIn)
def registrar_paciente(d):
    p = _upsert_paciente(d)
    db.session.commit()
    return {**fila(p), **mensaje("MSG-01")}, 201


@blp.route("/pacientes", methods=["GET"])
@requiere(RECEPCION, ADMIN)
@blp.arguments(BusquedaQuery, location="query")
def buscar_pacientes(q):
    T = _T()
    t = f"%{q['q'].strip()}%"
    r = T.Paciente.query.filter(db.or_(T.Paciente.curp.ilike(t), T.Paciente.nombres.ilike(t), T.Paciente.primer_apellido.ilike(t))).limit(50).all()
    return {"pacientes": filas(r)}


# ------------------------------------------------------------------ pases de referencia (RN-01)
def _referencia_dict(r):
    return {**fila(r), "vence_el": r.vence_el(), "vigente": r.es_vigente(hoy()), "utilizada": r.fue_utilizada()}


def _crear_referencia(d):
    T = _T()
    if d.get("paciente"):
        p = _upsert_paciente(d.pop("paciente"))
        d["id_paciente"] = p.id_paciente
    else:
        d.pop("paciente", None)
        obtener(T.Paciente, d["id_paciente"])
    obtener(T.Especialidad, d["id_especialidad"])
    r = T.Referencia(**d)
    db.session.add(r)
    db.session.commit()
    return r


@blp.route("/referencias", methods=["POST"])
@requiere(RECEPCION)
@blp.arguments(ReferenciaIn)
def capturar_referencia(d):
    """Recepción captura el pase físico cuando Medicina General no lo envía por API (CU-17 A1)."""
    return _referencia_dict(_crear_referencia(d)), 201


@blp.route("/integracion/medicina-general/referencias", methods=["POST"])
@requiere_modulo("MEDICINA_GENERAL")
@blp.arguments(ReferenciaIn)
def recibir_referencia(d):
    return _referencia_dict(_crear_referencia(d)), 201


@blp.route("/referencias/<string:folio>", methods=["GET"])
@requiere(RECEPCION, ADMIN)
def ver_referencia(folio):
    T = _T()
    r = T.Referencia.query.filter_by(folio=folio).first()
    if r is None:
        raise NegocioError("ERR-05")
    return {**_referencia_dict(r), "paciente": fila(db.session.get(T.Paciente, r.id_paciente))}


# ------------------------------------------------------------------ cita de primera vez (RF-2, CU-17)
@blp.route("/citas/primera-vez", methods=["POST"])
@requiere(RECEPCION)
@blp.arguments(CitaPrimeraVezIn)
def cita_primera_vez(d):
    T = _T()
    r = T.Referencia.query.filter_by(folio=d["folio_referencia"]).first()
    if r is None:
        raise NegocioError("ERR-05")
    if not r.es_vigente(hoy()):
        raise NegocioError("ERR-06", fecha=r.vence_el().strftime("%d/%m/%Y"))
    m = obtener(T.Medico, d["id_medico"])
    if r.fue_utilizada() or m.id_especialidad != r.id_especialidad or m.fecha_baja is not None:
        raise NegocioError("ERR-07")
    inicio = d["inicio"].replace(tzinfo=None)
    disp.validar_bloque(m, inicio, id_paciente=r.id_paciente)
    c = T.Cita(id_paciente=r.id_paciente, id_medico=m.id_medico, inicio=inicio, id_estado_cita=id_estado("estado_cita", "PROGRAMADA"),
               registrada_por=g.usuario.id_usuario)
    db.session.add(c)
    db.session.flush()                                        # índice único parcial: ERR-09 si otro lo tomó
    db.session.add(T.CitaPrimeraVez(id_cita=c.id_cita, id_referencia=r.id_referencia))   # disparador RN-01
    db.session.flush()
    notificar_paciente(c, f"Cita de {db.session.get(T.Especialidad, m.id_especialidad).nombre} el {inicio:%d/%m/%Y a las %H:%M} con Dr(a). {nombre_completo(m)}.")
    registrar("ALTA", "cita", c.id_cita)
    db.session.commit()
    return {**_cita_dict(c), **mensaje("MSG-02", folio=c.id_cita, fecha=f"{inicio:%d/%m/%Y}", hora=f"{inicio:%H:%M}", médico=nombre_completo(m))}, 201


# ------------------------------------------------------------------ cita de seguimiento (RF-3, CU-03)
@blp.route("/citas/seguimiento", methods=["POST"])
@requiere(ESPECIALISTA)
@blp.arguments(CitaSeguimientoIn)
def cita_seguimiento(d):
    T = _T()
    m = medico_actual()
    obtener(T.Paciente, d["id_paciente"])
    previa = db.session.query(T.Consulta).join(T.Cita, T.Cita.id_cita == T.Consulta.id_cita).filter(
        T.Cita.id_paciente == d["id_paciente"], T.Cita.id_medico == m.id_medico, T.Consulta.firmada_en.isnot(None)).first()
    if previa is None:
        raise NegocioError("ERR-10")                          # RN-02
    inicio = d["inicio"].replace(tzinfo=None)
    disp.validar_bloque(m, inicio, id_paciente=d["id_paciente"])
    c = T.Cita(id_paciente=d["id_paciente"], id_medico=m.id_medico, inicio=inicio, id_estado_cita=id_estado("estado_cita", "PROGRAMADA"),
               registrada_por=g.usuario.id_usuario)
    db.session.add(c)
    db.session.flush()
    notificar_paciente(c, f"Cita de seguimiento el {inicio:%d/%m/%Y a las %H:%M} con Dr(a). {nombre_completo(m)}.")
    registrar("ALTA", "cita", c.id_cita)
    db.session.commit()
    return {**_cita_dict(c), **mensaje("MSG-02", folio=c.id_cita, fecha=f"{inicio:%d/%m/%Y}", hora=f"{inicio:%H:%M}", médico=nombre_completo(m))}, 201


@blp.route("/especialistas/me/agenda", methods=["GET"])
@requiere(ESPECIALISTA)
def mi_agenda():
    T = _T()
    m = medico_actual()
    ini = dt.datetime.combine(hoy(), dt.time())
    citas = T.Cita.query.filter(T.Cita.id_medico == m.id_medico, T.Cita.inicio >= ini).order_by(T.Cita.inicio).limit(200).all()
    return {"citas": [{**_cita_dict(c), "paciente": nombre_completo(db.session.get(T.Paciente, c.id_paciente))} for c in citas]}


@blp.route("/citas/<int:id_cita>", methods=["DELETE"])
@requiere(RECEPCION, ESPECIALISTA)
def cancelar_cita(id_cita):
    T = _T()
    c = obtener(T.Cita, id_cita)
    if not c.esta_activa():
        raise NegocioError("ERR-04", campo="cita", formato="cita activa")
    c.id_estado_cita = id_estado("estado_cita", "CANCELADA")
    registrar("BAJA", "cita", c.id_cita)
    db.session.commit()
    return mensaje("MSG-01")


# ------------------------------------------------------------------ paciente: historial y reprogramación (RF-25, RF-6)
@blp.route("/pacientes/me/citas", methods=["GET"])
@requiere(PACIENTE)
def mis_citas():
    T = _T()
    p = paciente_actual()
    return {"citas": [_cita_dict(c) for c in T.Cita.query.filter_by(id_paciente=p.id_paciente).order_by(T.Cita.inicio.desc()).all()]}


def _token_valido(token):
    T = _T()
    n = T.Notificacion.query.filter_by(token_enlace=token).first()
    if n is None or n.token_usado:
        raise NegocioError("ERR-11")
    c = db.session.get(T.Cita, n.id_cita)
    if c.inicio <= ahora() or not c.esta_activa():
        raise NegocioError("ERR-11")
    return n, c


@blp.route("/citas/reprogramar/<string:token>", methods=["GET"])
def opciones_reprogramar(token):
    """Enlace público recibido por SMS (no requiere sesión; el token es de un solo uso)."""
    T = _T()
    n, c = _token_valido(token)
    m = db.session.get(T.Medico, c.id_medico)
    desde = max(ahora(), dt.datetime.combine(hoy(), dt.time()))
    opciones = []
    for med in T.Medico.query.filter(T.Medico.id_especialidad == m.id_especialidad, T.Medico.fecha_baja.is_(None)).all():
        opciones.append({"id_medico": med.id_medico, "medico": nombre_completo(med), "bloques": disp.bloques(med, desde, desde + dt.timedelta(days=14))[:40]})
    historial = [_cita_dict(x) for x in T.Cita.query.filter_by(id_paciente=c.id_paciente).order_by(T.Cita.inicio.desc()).all()]
    return {"cita": _cita_dict(c), "opciones": opciones, "historial": historial}


@blp.route("/citas/reprogramar/<string:token>", methods=["PUT"])
@blp.arguments(ReprogramarIn)
def reprogramar(d, token):
    T = _T()
    n, c = _token_valido(token)
    actual = db.session.get(T.Medico, c.id_medico)
    nuevo = obtener(T.Medico, d["id_medico"])
    if nuevo.id_especialidad != actual.id_especialidad or nuevo.fecha_baja is not None:
        raise NegocioError("ERR-08")
    inicio = d["inicio"].replace(tzinfo=None)
    disp.validar_bloque(nuevo, inicio, id_paciente=c.id_paciente, excluir_cita=c.id_cita)
    db.session.add(T.HistorialCita(id_cita=c.id_cita, tipo="REPROGRAMACION", id_medico_anterior=c.id_medico, id_medico_nuevo=nuevo.id_medico,
                                   inicio_anterior=c.inicio, inicio_nuevo=inicio))
    c.id_medico, c.inicio = nuevo.id_medico, inicio
    c.id_estado_cita = id_estado("estado_cita", "PROGRAMADA")
    n.token_usado = True                                       # RN-16: enlace de un solo uso
    db.session.flush()
    notificar_paciente(c, f"Su cita quedó el {inicio:%d/%m/%Y a las %H:%M} con Dr(a). {nombre_completo(nuevo)}.")
    db.session.commit()
    return {**_cita_dict(c), **mensaje("MSG-02", folio=c.id_cita, fecha=f"{inicio:%d/%m/%Y}", hora=f"{inicio:%H:%M}", médico=nombre_completo(nuevo))}
