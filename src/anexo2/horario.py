"""Lectura del horario HORA2026 (texto separado por comas o ';', Windows-1252, sin cabecera)."""
import csv
import io
from dataclasses import dataclass, field

# Código de sesión de IES2000 -> periodo HORA2026 (guia/03-desarrollo-con-agentes.md).
# 3R, NR (recreos) y N7 (15:00–15:45) se aceptan como códigos, aunque no se contabilizan o no llevan nada.
SESION_A_PERIODO = {
    "1": 1, "2": 2, "3": 3, "3R": 4, "4": 5, "5": 6, "6": 7, "7": 9,
    "N7": 10, "N1": 11, "N2": 12, "N3": 13, "NR": 14, "N4": 15, "N5": 16, "N6": 17,
}


class HorarioError(ValueError):
    """El horario no tiene el formato esperado."""


@dataclass(frozen=True)
class Hora:
    dia: int          # 0 = lunes … 4 = viernes
    periodo: int
    modulo: str
    tipo: str         # código T# (vacío si es un módulo)


@dataclass
class Horario:
    horas: dict = field(default_factory=dict)        # nif -> [Hora]
    tipos: dict = field(default_factory=dict)        # código T# -> clase ('L', 'C', 'R')
    recreos: set = field(default_factory=set)        # periodos que J# marca como «recreo»
    profesores: set = field(default_factory=set)     # NIF de las líneas P#


def _separador(texto):
    primera = texto.splitlines()[0] if texto.strip() else ""
    return ";" if primera.count(";") > primera.count(",") else ","


def _a_texto(origen):
    if isinstance(origen, (bytes, bytearray)):
        return bytes(origen).decode("cp1252")
    if hasattr(origen, "read"):
        return _a_texto(origen.read())
    return origen


def cargar_horario(ruta):
    """Lee el fichero HORA2026 de `ruta` (Windows-1252)."""
    with open(ruta, "rb") as f:
        return parsear_horario(f.read())


def parsear_horario(origen):
    """`origen`: bytes (Windows-1252) o texto del HORA2026. Devuelve un Horario."""
    texto = _a_texto(origen)
    texto = texto.lstrip("﻿")
    sep = _separador(texto)
    h = Horario()
    pendientes = []
    for n, f in enumerate(csv.reader(io.StringIO(texto), delimiter=sep), 1):
        if not f or not f[0]:
            continue
        pref = f[0][:2]
        f[0] = f[0][2:]
        if pref == "T#":
            if len(f) < 3 or f[2] not in ("L", "C", "R"):
                raise HorarioError(f"línea {n}: T# con clase inválida: {f}")
            h.tipos[f[0]] = f[2]
        elif pref == "J#":
            if len(f) < 8:
                raise HorarioError(f"línea {n}: J# incompleta")
            if f[7].strip().lower() == "recreo":
                h.recreos.add(int(f[4]))
        elif pref == "P#":
            h.profesores.add(f[0])
        elif pref == "H#":
            if len(f) < 8:
                raise HorarioError(f"línea {n}: H# incompleta")
            try:
                dia, periodo = int(f[1]), int(f[2])
            except ValueError:
                raise HorarioError(f"línea {n}: día o periodo no numérico") from None
            pendientes.append((n, Hora(dia, periodo, f[4].strip(), f[5].strip()), f[7].strip()))
    for n, hora, nif in pendientes:
        if hora.tipo and hora.tipo not in h.tipos:
            raise HorarioError(f"línea {n}: tipo de hora T# desconocido: {hora.tipo}")
        h.horas.setdefault(nif, []).append(hora)
    return h


def cargar_profesores(ruta):
    """PROFESORES (Codigo;DNI;Apellidos;Nombre) -> {nif: codigo}."""
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        return {r["DNI"]: r["Codigo"] for r in csv.DictReader(f, delimiter=";")}
