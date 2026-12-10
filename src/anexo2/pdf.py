"""Genera el PDF del Anexo II rellenando los campos AcroForm del formulario oficial.

Entrada: una solicitud (dict o sqlite3.Row) y, opcionalmente, los nombres de los
justificantes. Salida: bytes del PDF listo para imprimir y firmar. La parte de
resolución de la dirección se deja en blanco a propósito.
"""
import io
import json
from datetime import date
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, NumberObject

PLANTILLA = Path(__file__).parent / "recursos" / "anexo2.pdf"

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
         "Septiembre", "Octubre", "Noviembre", "Diciembre"]
TIPOS = {"carrera": "/0", "practicas": "/1", "interino": "/2"}

# Claves admitidas dentro de solicitudes.datos_personales (JSON)
CLAVES_PERSONALES = ("apellido1", "apellido2", "nombre", "nif", "telefono", "email",
                     "domicilio", "localidad", "provincia", "cp", "cuerpo", "especialidad",
                     "tipo", "centro", "centro_localidad", "centro_provincia",
                     "parentesco", "localidad_hecho", "localidad_firma")


def _fecha_es(iso):
    d = date.fromisoformat(iso)
    return f"{d.day:02d}/{d.month:02d}/{d.year}"


def _sesion(s):
    return "" if s in (None, "", "#") else s


def periodo_texto(ini, fin, ses_ini="#", ses_fin="#"):
    """Texto del apartado 2.2 (periodo solicitado)."""
    if ini == fin:
        txt = f"El {_fecha_es(ini)}"
    else:
        txt = f"Del {_fecha_es(ini)} al {_fecha_es(fin)}"
    si, sf = _sesion(ses_ini), _sesion(ses_fin)
    if si and sf and ini == fin:
        txt += f" (sesiones {si} a {sf})"
    else:
        if si:
            txt += f" (desde la sesión {si} del primer día)"
        if sf:
            txt += f" (hasta la sesión {sf} del último día)"
    return txt


def _datos(sol):
    d = dict(sol)
    raw = d.get("datos_personales") or "{}"
    p = json.loads(raw) if isinstance(raw, str) else dict(raw)
    return d, {k: str(p[k]) for k in CLAVES_PERSONALES if p.get(k) not in (None, "")}


def campos_solicitud(sol, justificantes=()):
    """Devuelve (texto, desplegables, radios) a escribir en el formulario."""
    d, p = _datos(sol)
    casilla = int(d["casilla"])
    if not 1 <= casilla <= 10:
        raise ValueError("casilla fuera de rango")
    texto = {
        "solicitante.apellido1": p.get("apellido1", ""),
        "solicitante.apellido2": p.get("apellido2", ""),
        "solicitante.nombre": p.get("nombre", ""),
        "solicitante.documentoIdentificacion": p.get("nif", "")[:10],
        "telefono": p.get("telefono", "")[:9],
        "email": p.get("email", ""),
        "domicilio": p.get("domicilio", ""),
        "solicitante.localidad": p.get("localidad", ""),
        "CP": p.get("cp", "")[:5],
        "cuerpo": p.get("cuerpo", ""),
        "especialidad": p.get("especialidad", ""),
        "centro.nombre": p.get("centro", ""),
        "centro.localidad": p.get("centro_localidad", ""),
        "observaciones": f"[Motivo {d['motivo_letra']}] " + (d.get("observaciones") or "").strip(),
        "periodo.solicitado": periodo_texto(d["fecha_inicio"], d["fecha_fin"],
                                            d.get("sesion_inicio"), d.get("sesion_fin")),
        "documentos": "; ".join(justificantes),
        "solicitante.firmaLocalidad": p.get("localidad_firma", p.get("centro_localidad", "")),
    }
    if casilla == 1:
        texto["parentesco"] = p.get("parentesco", "")
        texto["localidadFallecimiento"] = p.get("localidad_hecho", "")
    desplegables = {}
    if p.get("provincia"):
        desplegables["solicitante.provincia"] = p["provincia"]
    if p.get("centro_provincia"):
        desplegables["centro.provincia"] = p["centro_provincia"]
    creada = (d.get("creada_en") or "")[:10]
    if creada:
        f = date.fromisoformat(creada)
        desplegables["solicitante.firmaDia"] = f"{f.day:02d}"
        desplegables["solicitante.firmaMes"] = f"{f.month:02d}"
        desplegables["solicitante.firmaAnyo"] = str(f.year)
    radios = {"Concepto": f"/{casilla}"}
    if p.get("tipo") in TIPOS:
        radios["checkTipo"] = TIPOS[p["tipo"]]
    return texto, desplegables, radios


def _opcion(campo, valor):
    """Valor de exportación de una opción de lista a partir de su texto o código."""
    for o in campo.get("/Opt", []):
        if isinstance(o, list) and len(o) == 2:
            cod, txt = str(o[0]), str(o[1]).strip()
            if valor in (cod, txt) or txt.lower() == valor.lower():
                return cod
        elif str(o).strip() == valor:
            return str(o).strip()
    return None


def rellenar_anexo2(sol, justificantes=(), plantilla=PLANTILLA):
    """Rellena el Anexo II y devuelve los bytes del PDF."""
    texto, desplegables, radios = campos_solicitud(sol, justificantes)
    r = PdfReader(str(plantilla))
    w = PdfWriter()
    w.append(r)
    w.set_need_appearances_writer(True)
    pagina = w.pages[0]
    # Desplegables: traducir texto -> código de exportación
    campos = r.get_fields()
    valores = {k: v for k, v in texto.items() if v}
    for nombre, valor in desplegables.items():
        cod = _opcion(campos[nombre], valor)
        if cod is not None:
            valores[nombre] = cod
    w.update_page_form_field_values(pagina, valores, auto_regenerate=False)
    # Radios: marcar solo el widget cuyo estado coincide
    for a in pagina["/Annots"]:
        a = a.get_object()
        p = a.get("/Parent")
        p = p.get_object() if p else None
        if p is None or p.get("/T") not in radios:
            continue
        estado = radios[p["/T"]]
        estados = [k for k in a["/AP"]["/N"].keys() if k != "/Off"]
        on = estado in estados
        a[NameObject("/AS")] = NameObject(estado if on else "/Off")
        if on:
            p[NameObject("/V")] = NameObject(estado)
    # Ocultar el botón «Imprimir» del formulario (no tiene sentido en el papel)
    for a in pagina["/Annots"]:
        a = a.get_object()
        if a.get("/T") == "Imprimir":
            a[NameObject("/F")] = NumberObject(2)
    salida = io.BytesIO()
    w.write(salida)
    return salida.getvalue()
