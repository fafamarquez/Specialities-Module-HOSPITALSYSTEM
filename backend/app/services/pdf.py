# -*- coding: utf-8 -*-
"""PDF de la receta (NOM-024-SSA3-2012) y del reporte de visita."""
import io
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

_E = getSampleStyleSheet()
AZUL = colors.HexColor("#1F5F7F")


def _doc(titulo, bloques):
    buf = io.BytesIO()
    d = SimpleDocTemplate(buf, pagesize=letter, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm, title=titulo)
    h = [Paragraph(f'<font color="#1F5F7F"><b>{titulo}</b></font>', _E["Title"])]
    for sub, filas in bloques:
        h.append(Paragraph(f"<b>{sub}</b>", _E["Heading3"]))
        if isinstance(filas, str):
            h.append(Paragraph(filas.replace("\n", "<br/>"), _E["BodyText"]))
            continue
        t = Table([[Paragraph(str(c), _E["BodyText"]) for c in f] for f in filas], hAlign="LEFT",
                  colWidths=None if len(filas[0]) != 2 else [4.5 * cm, 12 * cm])
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("BACKGROUND", (0, 0), (0, -1) if len(filas[0]) == 2 else (-1, 0), colors.HexColor("#EEF2F6"))]))
        h.append(t)
        h.append(Spacer(1, 6))
    d.build(h)
    return buf.getvalue()


def receta_pdf(d):
    m, p = d["medico"], d["paciente"]
    meds = [["Medicamento", "Forma", "Presentación", "Dosis", "Vía", "Frecuencia", "Días"]] + [
        [x["nombre"], x["forma_farmaceutica"], x["presentacion"], x["dosis"], x["via_administracion"], x["frecuencia"], x["duracion_dias"]]
        for x in d["medicamentos"]]
    bloques = [
        ("Médico", [["Nombre", m["nombre"]], ["Especialidad", m["especialidad"]], ["Cédula profesional", m["cedula"]],
                    ["Institución de egreso", m["institucion_egreso"]], ["Institución", m["institucion"]], ["Domicilio", m["domicilio"]],
                    ["Teléfono", m["telefono"]]]),
        ("Paciente", [["Nombre", p["nombre"]], ["Edad", f'{p["edad"]} años'], ["Sexo", p["sexo"]], ["Peso", f'{p["peso_kg"]} kg'],
                      ["Talla", f'{p["talla_cm"]} cm'], ["Diagnóstico", d["diagnostico"]]]),
        ("Prescripción", meds),
        ("Datos de la receta", [["Folio", d["folio"]], ["Emitida", d["emitida_en"]],
                                ["Vigencia", d["vigencia_hasta"] or "No aplica (sin medicamentos controlados)"],
                                ["Surtimiento de controlados", d["ventana_surtimiento"] or "No aplica"],
                                ["Firma electrónica", d["firma_digital"]]]),
    ]
    if d.get("indicaciones"):
        bloques.append(("Indicaciones", d["indicaciones"]))
    return _doc("Receta médica electrónica", bloques)


def visita_pdf(d):
    bloques = [("Paciente", [["Nombre", d["paciente"]], ["Edad", f'{d["edad"]} años'], ["Fecha de atención", d["fecha"]]]),
               ("Médico", [["Nombre", d["medico"]], ["Especialidad", d["especialidad"]], ["Cédula", d["cedula"]]]),
               ("Signos vitales", [[k, v] for k, v in d["signos"].items()] or "Sin registro."),
               ("Diagnósticos", [["Código", "Descripción", "Principal"]] + [[x["codigo_cie10"], x["descripcion"], "Sí" if x["es_principal"] else ""] for x in d["diagnosticos"]]),
               ("Motivo", d["motivo"]), ("Nota de evolución", d["nota_evolucion"]), ("Plan de tratamiento", d["plan_tratamiento"] or "—")]
    return _doc("Reporte de visita de especialidad", bloques)
