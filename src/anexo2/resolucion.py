"""Resolución del director: convierte una solicitud en filas de FALTASPR.

La resolución guarda la decisión (justificada o no) y, si el director lo ajusta, otras fechas y franjas.
Las horas se calculan con `calculo.calcular_ausencia`; los justificantes no se analizan, solo los ve la persona.
`mensuales_j` / `mensuales_i` los introduce el director a mano (Jefatura: no se calculan) y van en la primera fila.
"""
import dataclasses
import datetime

from . import calculo


class ResolucionError(ValueError):
    pass


def validar(datos, solicitud, sesiones):
    """Devuelve (valores_normalizados, errores) a partir de un formulario (dict-like)."""
    errores = []
    justificada = datos.get("justificada") == "1"
    if datos.get("justificada") not in ("0", "1"):
        errores.append("Elige si la ausencia queda justificada o no")
    try:
        ini = datetime.date.fromisoformat(datos.get("fecha_inicio") or solicitud["fecha_inicio"])
        fin = datetime.date.fromisoformat(datos.get("fecha_fin") or solicitud["fecha_fin"])
        if fin < ini:
            errores.append("La fecha de fin no puede ser anterior a la de inicio")
    except ValueError:
        errores.append("Fechas no válidas")
        ini = fin = None
    s_ini = datos.get("sesion_inicio") or solicitud["sesion_inicio"]
    s_fin = datos.get("sesion_fin") or solicitud["sesion_fin"]
    for s in (s_ini, s_fin):
        if s not in sesiones:
            errores.append("Sesión no válida")
    mens = []
    for campo in ("mensuales_j", "mensuales_i"):
        v = (datos.get(campo) or "0").strip()
        if not v.isdigit() or int(v) > 999:
            errores.append("Las horas mensuales deben ser un entero entre 0 y 999")
            v = "0"
        mens.append(int(v))
    return ({"justificada": justificada, "fecha_inicio": ini, "fecha_fin": fin,
             "sesion_inicio": s_ini, "sesion_fin": s_fin,
             "mensuales_j": mens[0], "mensuales_i": mens[1]}, errores)


def calcular_filas(horario, nif, motivo, v, profesor=None, festivos=()):
    """Filas FALTASPR (una por mes) para los valores `v` de `validar` o de una fila de `resoluciones`."""
    filas = calculo.calcular_ausencia(
        horario, nif, _fecha(v["fecha_inicio"]), _fecha(v["fecha_fin"]), motivo,
        v["sesion_inicio"], v["sesion_fin"], justificada=bool(v["justificada"]),
        profesor=profesor, festivos=festivos)
    if filas and (v["mensuales_j"] or v["mensuales_i"]):
        filas[0] = dataclasses.replace(filas[0], jmensuales=v["mensuales_j"],
                                       imensuales=v["mensuales_i"])
    return filas


def _fecha(x):
    return x if isinstance(x, datetime.date) else datetime.date.fromisoformat(x)


def guardar(con, solicitud_id, director_id, v):
    """Guarda la resolución y marca la solicitud como resuelta (reemplaza una anterior)."""
    con.execute(
        "INSERT INTO resoluciones(solicitud_id, justificada, fecha_inicio, fecha_fin, sesion_inicio,"
        " sesion_fin, mensuales_j, mensuales_i, resuelta_por) VALUES (?,?,?,?,?,?,?,?,?)"
        " ON CONFLICT(solicitud_id) DO UPDATE SET justificada=excluded.justificada,"
        " fecha_inicio=excluded.fecha_inicio, fecha_fin=excluded.fecha_fin,"
        " sesion_inicio=excluded.sesion_inicio, sesion_fin=excluded.sesion_fin,"
        " mensuales_j=excluded.mensuales_j, mensuales_i=excluded.mensuales_i,"
        " resuelta_por=excluded.resuelta_por, resuelta_en=datetime('now')",
        (solicitud_id, int(v["justificada"]), v["fecha_inicio"].isoformat(),
         v["fecha_fin"].isoformat(), v["sesion_inicio"], v["sesion_fin"],
         v["mensuales_j"], v["mensuales_i"], director_id))
    con.execute("UPDATE solicitudes SET estado='resuelta' WHERE id=?", (solicitud_id,))
    con.commit()
