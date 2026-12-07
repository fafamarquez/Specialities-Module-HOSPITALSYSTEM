# -*- coding: utf-8 -*-
"""RecetaController: receta electrónica NOM-024-SSA3-2012 (CU-06, RN-07)."""
import hashlib
import secrets
from flask import Response, g
from flask_smorest import Blueprint
from app.controllers import obtener
from app.db import db
from app.errores import NegocioError, mensaje
from app.schemas import RecetaIn, BusquedaQuery
from app.security import requiere, requiere_modulo, medico_actual, ESPECIALISTA
from app.services.bitacora import registrar
from app.services.calendario import CalendarioHabil
from app.services.integracion import FarmaciaFactory
from app.services.pdf import receta_pdf
from app.util import fila, filas, ahora, edad, nombre_completo

blp = Blueprint("recetas", __name__, url_prefix="/api", description="RecetaController — prescripción electrónica")

INSTITUCION = "Complejo Hospitalario — Módulo de Medicina de Especialidad"
VENTANA = "Lunes a viernes de 9:00 a 14:00 (días hábiles)"


def _T():
    from app.models import tablas as T
    return T


def _origen(id_consulta=None, id_valoracion=None):
    """(paciente, médico, filtro, firmada) a partir de la consulta o valoración de origen."""
    T = _T()
    if id_consulta:
        con = obtener(T.Consulta, id_consulta)
        cita = db.session.get(T.Cita, con.id_cita)
        return (db.session.get(T.Paciente, cita.id_paciente), db.session.get(T.Medico, cita.id_medico),
                {"id_consulta": id_consulta}, con.firmada_en is not None)
    v = obtener(T.Valoracion, id_valoracion)
    i = db.session.get(T.Interconsulta, v.id_interconsulta)
    return db.session.get(T.Paciente, i.id_paciente), db.session.get(T.Medico, i.id_medico), {"id_valoracion": id_valoracion}, True


def datos_receta(id_consulta=None, id_valoracion=None, fecha=None):
    """Datos obligatorios de la NOM-024 (RN-07) y lista de faltantes."""
    T = _T()
    paciente, medico, filtro, _ = _origen(id_consulta, id_valoracion)
    s = T.SignosVitales.query.filter_by(**filtro).order_by(T.SignosVitales.registrado_en.desc()).first()
    dx = T.DiagnosticoAtencion.query.filter_by(**filtro).order_by(T.DiagnosticoAtencion.es_principal.desc()).first()
    fecha = fecha or ahora()
    datos = {
        "medico": {"nombre": nombre_completo(medico), "especialidad": db.session.get(T.Especialidad, medico.id_especialidad).nombre,
                   "cedula": medico.cedula_profesional, "institucion": INSTITUCION, "institucion_egreso": medico.institucion_egreso,
                   "domicilio": medico.domicilio, "telefono": medico.telefono},
        "paciente": {"nombre": nombre_completo(paciente), "edad": edad(paciente.fecha_nacimiento, fecha.date()), "sexo": paciente.sexo,
                     "peso_kg": s.peso_kg if s else None, "talla_cm": s.talla_cm if s else None, "curp": paciente.curp},
        "diagnostico": f"{dx.codigo_cie10} {db.session.get(T.DiagnosticoCie10, dx.codigo_cie10).descripcion}" if dx else None,
    }
    faltantes = [k for k, v in {"peso": datos["paciente"]["peso_kg"], "talla": datos["paciente"]["talla_cm"], "diagnóstico": datos["diagnostico"],
                                "institución de egreso": medico.institucion_egreso, "domicilio": medico.domicilio,
                                "teléfono": medico.telefono}.items() if not v]
    return datos, faltantes, medico


def _completa(r):
    T = _T()
    datos, _, _ = datos_receta(r.id_consulta, r.id_valoracion, r.emitida_en)
    meds = []
    for det in T.RecetaDetalle.query.filter_by(id_receta=r.id_receta).all():
        med = db.session.get(T.Medicamento, det.id_medicamento)
        meds.append({**fila(det), "nombre": med.nombre, "clave_farmacia": med.clave_farmacia, "forma_farmaceutica": med.forma_farmaceutica,
                     "presentacion": med.presentacion, "es_controlado": med.es_controlado})
    controlada = any(m["es_controlado"] for m in meds)
    return {**fila(r), **datos, "medicamentos": meds, "controlada": controlada, "ventana_surtimiento": VENTANA if controlada else None}


@blp.route("/medicamentos", methods=["GET"])
@requiere(ESPECIALISTA)
@blp.arguments(BusquedaQuery, location="query")
def medicamentos(q):
    T = _T()
    t = f"%{q['q'].strip()}%"
    return {"medicamentos": filas(T.Medicamento.query.filter(db.or_(T.Medicamento.nombre.ilike(t), T.Medicamento.principio_activo.ilike(t))).limit(50).all())}


@blp.route("/recetas/borrador", methods=["GET"])
@requiere(ESPECIALISTA)
def borrador():
    """CU-06 paso 2: datos precargados del médico, paciente y diagnóstico, con los faltantes de la NOM-024."""
    from flask import request
    idc, idv = request.args.get("id_consulta", type=int), request.args.get("id_valoracion", type=int)
    if bool(idc) == bool(idv):
        raise NegocioError("ERR-03", detalle={"faltante": "id_consulta o id_valoracion"})
    _, medico, _, firmada = _origen(idc, idv)
    if medico.id_medico != medico_actual().id_medico:
        raise NegocioError("ERR-02")
    datos, faltantes, _ = datos_receta(idc, idv)
    return {**datos, "faltantes": faltantes, "origen_firmado": firmada}


@blp.route("/recetas", methods=["POST"])
@requiere(ESPECIALISTA)            # RN-06: solo el especialista prescribe controlados (otros roles reciben ERR-02)
@blp.arguments(RecetaIn)
def emitir(d):
    T = _T()
    yo = medico_actual()
    paciente, medico, filtro, firmada = _origen(d["id_consulta"], d["id_valoracion"])
    if medico.id_medico != yo.id_medico:
        raise NegocioError("ERR-02")
    if not firmada:
        raise NegocioError("ERR-16", lista="consulta firmada")
    datos, faltantes, _ = datos_receta(d["id_consulta"], d["id_valoracion"])
    meds = [obtener(T.Medicamento, x["id_medicamento"]) for x in d["medicamentos"]]
    if len({m.id_medicamento for m in meds}) != len(meds):
        raise NegocioError("ERR-04", campo="medicamentos", formato="sin medicamentos repetidos")
    if faltantes:
        raise NegocioError("ERR-16", detalle={"faltantes": faltantes}, lista=", ".join(faltantes))
    emitida = ahora()
    controlada = any(m.es_controlado for m in meds)
    vigencia = CalendarioHabil().sumar_horas_habiles(emitida, 72) if controlada else None      # RN-07
    folio = f"REC-{emitida:%Y%m%d}-{secrets.token_hex(3).upper()}"
    huella = hashlib.sha256(f"{folio}|{yo.cedula_profesional}|{emitida.isoformat()}|{d}".encode()).hexdigest()
    r = T.Receta(folio=folio, emitida_en=emitida, vigencia_hasta=vigencia, indicaciones=d["indicaciones"], firma_digital=huella, **filtro)
    db.session.add(r)
    db.session.flush()
    for x in d["medicamentos"]:
        db.session.add(T.RecetaDetalle(id_receta=r.id_receta, **x))
    db.session.flush()
    completa = _completa(r)
    envio = FarmaciaFactory().enviar((r, completa))
    registrar("ALTA", "receta", r.id_receta)
    db.session.commit()
    return {**completa, "integracion": {k: v for k, v in envio.items() if k != "payload"},
            **mensaje("MSG-04", folio=folio, fecha_hora=f"{vigencia:%d/%m/%Y %H:%M}" if vigencia else "sin límite de controlados")}, 201


def _por_folio(folio):
    T = _T()
    r = T.Receta.query.filter_by(folio=folio).first()
    if r is None:
        from flask import abort
        abort(404)
    return r


@blp.route("/recetas/<string:folio>", methods=["GET"])
@requiere(ESPECIALISTA)
def ver(folio):
    return _completa(_por_folio(folio))


@blp.route("/integracion/farmacia/recetas/<string:folio>", methods=["GET"])
@requiere_modulo("FARMACIA")
def ver_farmacia(folio):
    """Farmacia consulta la receta y si puede surtirse en este momento (RN-07)."""
    r = _por_folio(folio)
    c = _completa(r)
    surtible = CalendarioHabil().surtible(ahora(), r.vigencia_hasta) if c["controlada"] else True
    return {**c, "surtible_ahora": surtible}


@blp.route("/recetas/<string:folio>/pdf", methods=["GET"])
@requiere(ESPECIALISTA)
def pdf(folio):
    c = _completa(_por_folio(folio))
    c = {**c, "emitida_en": f"{c['emitida_en']:%d/%m/%Y %H:%M}",
         "vigencia_hasta": f"{c['vigencia_hasta']:%d/%m/%Y %H:%M}" if c["vigencia_hasta"] else None}
    return Response(receta_pdf(c), mimetype="application/pdf", headers={"Content-Disposition": f"inline; filename={folio}.pdf"})
