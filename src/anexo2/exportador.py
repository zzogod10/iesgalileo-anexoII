"""Exportador mensual a la tabla FALTASPR (Paradox 4.x) de IES2000.

Genera un FALTASPR.DB (y su índice primario FALTASPR.PX) que contiene SOLO las filas nuevas de un
mes. No lee ni toca la base real: Jefatura lo fusiona con copias de seguridad. Nunca sobrescribe un
fichero existente salvo que se pida, y si algo falla no deja ficheros a medias.

Uso desde la línea de órdenes (con las filas en un CSV con los 16 campos, como FALTASPR_SINTETICO.csv):
    python -m anexo2.exportador entrada.csv salida/FALTASPR.DB --anno 2025 --mes 9
"""

import argparse
import csv
import os
import re
import sys
import tempfile

from . import paradox as P

CAMPOS = [c[0] for c in P.CAMPOS]
_SESION = re.compile(r"^(#|[0-9A-Z]{1,2})$")  # '#', 1-7, N1-N7, 3R, NR...


class ErrorExportacion(ValueError):
    """Las filas no se pueden exportar; no se ha escrito nada."""


def _como_lista(fila):
    if hasattr(fila, "como_lista"):
        return list(fila.como_lista())
    if isinstance(fila, dict):
        faltan = [c for c in CAMPOS if c not in fila]
        if faltan:
            raise ErrorExportacion("faltan campos: %s" % ", ".join(faltan))
        return [fila[c] for c in CAMPOS]
    return list(fila)


def _validar(v, i):
    d = dict(zip(CAMPOS, v))

    def err(msg):
        raise ErrorExportacion("fila %d: %s" % (i, msg))

    if not 2000 <= d["Anno"] <= 2100:
        err("Anno %r fuera de 2000-2100" % d["Anno"])
    if not 1 <= d["Mes"] <= 12:
        err("Mes %r no es 1-12" % d["Mes"])
    for c in ("Diac", "Diaf"):
        if not 1 <= d[c] <= 31:
            err("%s %r no es 1-31" % (c, d[c]))
    if d["Diac"] > d["Diaf"]:
        err("Diac %d es posterior a Diaf %d" % (d["Diac"], d["Diaf"]))
    if not d["Profesor"].strip():
        err("Profesor vacío")
    for c in ("Sesioninicio", "Sesionfinal"):
        if not _SESION.match(d[c]):
            err("%s %r no es '#' ni un código de 1-2 caracteres (1, N1, 3R...)" % (c, d[c]))
    if not d["Motivo"].strip():
        err("Motivo vacío")
    for c in CAMPOS[8:]:
        if d[c] < 0:
            err("%s es negativo (%d)" % (c, d[c]))


def construir(filas):
    """Valida las filas de un mes y devuelve (bytes_db, bytes_px). No escribe nada."""
    listas = [_como_lista(f) for f in filas]
    if not listas:
        raise ErrorExportacion("no hay filas que exportar")
    for i, v in enumerate(listas, 1):
        if len(v) != len(CAMPOS):
            raise ErrorExportacion("fila %d: tiene %d campos y FALTASPR tiene %d" % (i, len(v), len(CAMPOS)))
        try:
            P.codificar_fila(v)  # tipos y longitudes
        except P.ErrorParadox as e:
            raise ErrorExportacion("fila %d: %s" % (i, e)) from None
        _validar(v, i)
    meses = {(v[0], v[1]) for v in listas}
    if len(meses) > 1:
        raise ErrorExportacion("se exporta un mes entero, pero hay filas de varios: %s" % sorted(meses))
    try:
        db = P.construir_db(listas)
        px = P.construir_px(db)
    except P.ErrorParadox as e:
        raise ErrorExportacion(str(e)) from None
    return db, px


def exportar_mes(filas, ruta_db, ruta_px=None, sobrescribir=False):
    """Escribe ruta_db y ruta_px (por defecto, el mismo nombre con extensión .PX) con las filas de un mes.

    filas: objetos con como_lista(), diccionarios por nombre de campo o secuencias de 16 valores.
    Devuelve (ruta_db, ruta_px). Lanza ErrorExportacion sin tocar el disco si algo no es válido.
    """
    ruta_db = os.fspath(ruta_db)
    ruta_px = os.fspath(ruta_px) if ruta_px is not None else os.path.splitext(ruta_db)[0] + ".PX"
    if os.path.abspath(ruta_db) == os.path.abspath(ruta_px):
        raise ErrorExportacion("el .DB y el .PX no pueden ser el mismo fichero")
    db, px = construir(filas)
    if not sobrescribir:
        for r in (ruta_db, ruta_px):
            if os.path.exists(r):
                raise ErrorExportacion("%s ya existe; no se sobrescribe" % r)
    pendientes = []
    try:
        for destino, datos in ((ruta_db, db), (ruta_px, px)):
            carpeta = os.path.dirname(os.path.abspath(destino))
            fd, tmp = tempfile.mkstemp(dir=carpeta, prefix=".faltaspr-", suffix=".tmp")
            pendientes.append((tmp, destino))
            with os.fdopen(fd, "wb") as f:
                f.write(datos)
            os.chmod(tmp, 0o644)
        for tmp, destino in pendientes:
            os.replace(tmp, destino)
    except BaseException:
        for tmp, _ in pendientes:
            if os.path.exists(tmp):
                os.remove(tmp)
        raise
    return ruta_db, ruta_px


def leer_faltaspr(ruta_db):
    """Lee un FALTASPR.DB y devuelve sus filas: FilaFaltas si existe anexo2.modelos, si no listas de 16 valores."""
    with open(ruta_db, "rb") as f:
        filas = P.leer_db(f.read())
    try:
        from .modelos import FilaFaltas
    except ImportError:
        return filas
    return [FilaFaltas(*f) for f in filas]


def leer_csv(ruta, anno=None, mes=None):
    """Filas de un CSV con los 16 campos (separador ';' o ','), opcionalmente de un solo mes."""
    with open(ruta, newline="", encoding="utf-8-sig") as f:
        muestra = f.read(2048)
        f.seek(0)
        sep = ";" if muestra.count(";") >= muestra.count(",") else ","
        lector = csv.DictReader(f, delimiter=sep)
        falta = [c for c in CAMPOS if c not in (lector.fieldnames or [])]
        if falta:
            raise ErrorExportacion("al CSV le faltan columnas: %s" % ", ".join(falta))
        out = []
        for n, r in enumerate(lector, 2):
            try:
                fila = [int(r[c]) if t == "S" else r[c].strip() for c, t, _ in P.CAMPOS]
            except ValueError as e:
                raise ErrorExportacion("CSV línea %d: %s" % (n, e)) from None
            if (anno is None or fila[0] == anno) and (mes is None or fila[1] == mes):
                out.append(fila)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Exporta un mes de faltas a FALTASPR.DB/.PX (Paradox 4.x).")
    ap.add_argument("csv", help="CSV con los 16 campos de FALTASPR")
    ap.add_argument("salida", help="ruta del .DB; el .PX se escribe al lado")
    ap.add_argument("--anno", type=int, help="solo las filas de este año")
    ap.add_argument("--mes", type=int, help="solo las filas de este mes")
    ap.add_argument("--sobrescribir", action="store_true", help="permite reemplazar ficheros existentes")
    a = ap.parse_args(argv)
    try:
        filas = leer_csv(a.csv, a.anno, a.mes)
        db, px = exportar_mes(filas, a.salida, sobrescribir=a.sobrescribir)
    except (ErrorExportacion, OSError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    print("%d filas -> %s y %s" % (len(filas), db, px))
    return 0


if __name__ == "__main__":
    sys.exit(main())
