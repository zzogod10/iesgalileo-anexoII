#!/usr/bin/env python3
"""Seudonimiza los ficheros reales de Jefatura de Estudios antes de compartirlos.

Se ejecuta EN LOCAL, por una persona autorizada del centro. Ninguna IA ve los
datos reales: este script solo usa la biblioteca estándar de Python.

Entradas (rutas a ficheros reales; no se modifican):
  --hora         Exportación de HORA2026 (CSV con ';' y prefijos J# A# M# T# P# G# H#).
  --profesores   PROFESORES.DB (Paradox) o un CSV equivalente. Campos usados:
                 Codigo, DNI, Apellidos, Nombre y, solo para la comprobación de
                 fugas, NRP y Email.
  --faltas       FALTASPR.DB (Paradox) o un CSV (por ejemplo FALTASPR_registros.csv).
                 Campo usado: Profesor (código).

Salidas (en --salida): ficheros CSV seudonimizados, el esquema de las tablas
Paradox sin filas, y un informe con recuentos (sin datos personales).

El mismo profesor recibe el mismo seudónimo en los tres ficheros. La tabla
real ↔ seudónimo se guarda aparte (--mapa) y NO debe compartirse.

Uso:
  python anonimizar.py --hora HORA2026.csv --profesores PROFESORES.DB \\
      --faltas FALTASPR.DB --salida salida-anonimizada

Para solo inspeccionar la estructura de una tabla Paradox (sin filas):
  python anonimizar.py --esquema FALTASPR.DB
"""
import argparse
import codecs
import csv
import re
import datetime
import io
import os
import random
import struct
import sys

LETRAS_NIF = "TRWAGMYFPDXBNJZSQVHLCKE"

TIPOS_PARADOX = {
    0x01: "A", 0x02: "D", 0x03: "S", 0x04: "I", 0x05: "$", 0x06: "N",
    0x09: "L", 0x0C: "M", 0x0D: "B", 0x0E: "F", 0x0F: "O", 0x10: "G",
    0x14: "T", 0x15: "@", 0x16: "+", 0x17: "#", 0x18: "Y",
}


# --------------------------------------------------------------------------
# Lector mínimo de tablas Paradox 3.x/4.x (solo lectura)
# --------------------------------------------------------------------------
class TablaParadox:
    """Lee cabecera, campos y filas de una tabla Paradox 3.x/4.x.

    Se escribió siguiendo la descripción pública del formato y se comprueba a sí
    mismo (la suma de tamaños de campo debe igualar el tamaño de registro). Si
    algo no cuadra, falla con un mensaje claro en lugar de devolver datos dudosos.
    """

    def __init__(self, datos, codificacion="cp850", nombres=None):
        self.datos = datos
        self.codificacion = codificacion
        d = datos
        if len(d) < 0x80:
            raise ValueError("El fichero es demasiado pequeño para ser una tabla Paradox.")
        self.tam_registro, self.tam_cabecera = struct.unpack_from("<HH", d, 0)
        self.tipo_fichero = d[4]
        self.tam_bloque = d[5] * 1024
        self.num_registros = struct.unpack_from("<I", d, 6)[0]
        self.primer_bloque = struct.unpack_from("<H", d, 0x0E)[0]
        self.num_campos = struct.unpack_from("<H", d, 0x21)[0]
        self.version_id = d[0x39]
        if self.tam_registro == 0 or self.tam_bloque == 0 or not (0 < self.num_campos < 255):
            raise ValueError("La cabecera no parece de una tabla Paradox.")
        self.campos = self._leer_campos(nombres)

    def _leer_campos(self, nombres):
        d, n = self.datos, self.num_campos
        for base in (0x78, 0x58):  # 4.x y 3.x
            if base + 2 * n > len(d):
                continue
            info = [(d[base + 2 * i], d[base + 2 * i + 1]) for i in range(n)]
            if all(t in TIPOS_PARADOX for t, _ in info) and sum(s for _, s in info) == self.tam_registro:
                self.base_campos = base
                break
        else:
            raise ValueError(
                "No cuadran los tipos y tamaños de campo con el tamaño de registro. "
                "Usa --esquema y envía el volcado de la cabecera para revisarlo.")
        if nombres is None or len(nombres) != n:
            nombres = self._buscar_nombres(base + 2 * n, n)
        return [(nombres[i], TIPOS_PARADOX[info[i][0]], info[i][1]) for i in range(n)]

    def _buscar_nombres(self, inicio, n):
        """Cadenas ASCII terminadas en 0 tras la ruta de la tabla (*.DB)."""
        d = self.datos[inicio:self.tam_cabecera]
        cadenas, actual = [], bytearray()
        for b in d:
            if b == 0:
                if actual:
                    cadenas.append(actual.decode("latin-1"))
                actual = bytearray()
            elif 32 <= b < 127:
                actual.append(b)
            else:
                actual = bytearray()
        for i, c in enumerate(cadenas):
            if c.upper().endswith(".DB"):
                nombres = cadenas[i + 1:i + 1 + n]
                if len(nombres) == n:
                    return nombres
        return [f"campo{i + 1}" for i in range(n)]

    def volcado_esquema(self):
        """Esquema y cabecera en hexadecimal. No incluye ninguna fila."""
        lineas = [
            f"tamaño de registro : {self.tam_registro}",
            f"tamaño de cabecera : {self.tam_cabecera}",
            f"tamaño de bloque   : {self.tam_bloque}",
            f"registros          : {self.num_registros}",
            f"versión (byte 0x39): {self.version_id:#04x}",
            f"campos             : {self.num_campos}",
            "",
            "nº  nombre                    tipo  tamaño",
        ]
        for i, (nom, tipo, tam) in enumerate(self.campos, 1):
            lineas.append(f"{i:<3} {nom:<25} {tipo:<5} {tam}")
        lineas += ["", f"Cabecera (primeros {self.tam_cabecera} bytes):"]
        cab = self.datos[:self.tam_cabecera]
        for off in range(0, len(cab), 16):
            trozo = cab[off:off + 16]
            lineas.append(f"{off:04x}  {trozo.hex(' ')}")
        return "\n".join(lineas) + "\n"

    def _decodificar(self, tipo, b):
        if tipo == "A":
            return b.split(b"\x00")[0].decode(self.codificacion, "replace").rstrip(" ")
        if not any(b):
            return ""
        if tipo in ("S", "I", "+"):
            ancho = len(b) * 8
            v = int.from_bytes(b, "big") ^ (1 << (ancho - 1))
            return str(v - (1 << ancho) if v >= 1 << (ancho - 1) else v)
        if tipo == "D":
            v = int.from_bytes(b, "big")
            if not v & 0x80000000:
                return ""
            try:
                return datetime.date.fromordinal(v & 0x7FFFFFFF).strftime("%d/%m/%Y")
            except ValueError:
                return ""
        if tipo in ("N", "$"):
            b2 = bytes([b[0] & 0x7F]) + b[1:] if b[0] & 0x80 else bytes(~x & 0xFF for x in b)
            v = struct.unpack(">d", b2)[0]
            return str(int(v)) if v == int(v) else str(v)
        if tipo == "L":
            return {0x80: "False", 0x81: "True"}.get(b[0], "")
        return b.hex()

    def filas(self):
        d, ts = self.datos, self.tam_registro
        bloque, vistos, total = self.primer_bloque, set(), []
        while bloque and bloque not in vistos:
            vistos.add(bloque)
            off = self.tam_cabecera + (bloque - 1) * self.tam_bloque
            if off + 6 > len(d):
                break
            siguiente = struct.unpack_from("<H", d, off)[0]
            extra = struct.unpack_from("<h", d, off + 4)[0]
            if extra >= 0:
                for r in range(extra // ts + 1):
                    ini = off + 6 + r * ts
                    reg = d[ini:ini + ts]
                    if len(reg) < ts:
                        break
                    fila, p = [], 0
                    for _, tipo, tam in self.campos:
                        fila.append(self._decodificar(tipo, reg[p:p + tam]))
                        p += tam
                    total.append(fila)
            bloque = siguiente
        return total


# --------------------------------------------------------------------------
# Lectura de tablas (CSV o Paradox)
# --------------------------------------------------------------------------
def leer_texto(ruta):
    b = open(ruta, "rb").read()
    for cod in ("utf-8-sig", "cp1252"):
        try:
            texto = b.decode(cod)
        except UnicodeDecodeError:
            continue
        if cod == "utf-8-sig" and not b.startswith(codecs.BOM_UTF8):
            cod = "utf-8"  # sin BOM: no se añade uno al escribir
        return texto, cod
    raise ValueError(f"No se puede decodificar {ruta}")


def leer_tabla(ruta, codificacion_db="cp850"):
    """Devuelve (cabecera, filas, esquema_texto_o_None)."""
    if ruta.lower().endswith(".db"):
        t = TablaParadox(open(ruta, "rb").read(), codificacion_db)
        return [c[0] for c in t.campos], t.filas(), t.volcado_esquema()
    texto, _ = leer_texto(ruta)
    filas = list(csv.reader(io.StringIO(texto), delimiter=";"))
    return filas[0], filas[1:], None


def indice(cabecera, nombre):
    bajo = [c.strip().lower() for c in cabecera]
    if nombre.lower() not in bajo:
        raise SystemExit(f"Falta la columna '{nombre}'. Columnas encontradas: {', '.join(cabecera)}")
    return bajo.index(nombre.lower())


def escribir_csv(ruta, cabecera, filas):
    with open(ruta, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\r\n")
        w.writerow(cabecera)
        w.writerows(filas)


# --------------------------------------------------------------------------
# Seudónimos
# --------------------------------------------------------------------------
def norm_nif(s):
    return "".join(ch for ch in s.upper() if ch.isalnum())


def es_nif(s):
    """DNI (8 cifras + letra) o NIE (X/Y/Z + 7 cifras + letra)."""
    return re.fullmatch(r"(\d{8}|[XYZxyz]\d{7})[A-Za-z]", s.strip()) is not None


def columnas_nif_grupo(c):
    """Columnas de una línea G# que llevan un NIF: la 2 (tutor) y cualquier otra con forma de NIF (cotutor)."""
    return [i for i in range(2, len(c)) if c[i].strip() and (i == 2 or es_nif(c[i]))]


def norm_codigo(s):
    s = s.strip()
    return str(int(s)) if s.isdigit() else s


class Seudonimos:
    """Asigna a cada profesor un número aleatorio y estable en toda la ejecución."""

    def __init__(self, rng):
        self.rng = rng
        self.por_nif, self.por_codigo = {}, {}
        self.n = 0

    def _nuevo(self):
        self.n += 1
        return self.n

    def para_nif(self, nif):
        k = norm_nif(nif)
        if k not in self.por_nif:
            self.por_nif[k] = self._nuevo()
        return self.por_nif[k]

    def para_codigo(self, cod):
        k = norm_codigo(cod)
        if k not in self.por_codigo:
            self.por_codigo[k] = self._nuevo()
        return self.por_codigo[k]

    def unir(self, nif, cod):
        """Codigo y NIF son el mismo profesor: comparten seudónimo."""
        kn, kc = norm_nif(nif), norm_codigo(cod)
        n = self.por_nif.get(kn) or self.por_codigo.get(kc) or self._nuevo()
        self.por_nif[kn] = n
        self.por_codigo[kc] = n

    def barajar(self):
        """Reasigna los números en orden aleatorio para que no sigan el orden real."""
        usados = sorted(set(self.por_nif.values()) | set(self.por_codigo.values()))
        nuevo = usados[:]
        self.rng.shuffle(nuevo)
        mapa = dict(zip(usados, nuevo))
        self.por_nif = {k: mapa[v] for k, v in self.por_nif.items()}
        self.por_codigo = {k: mapa[v] for k, v in self.por_codigo.items()}


def nif_sintetico(n):
    num = 90000000 + n  # rango no asignado a personas reales
    return f"{num}{LETRAS_NIF[num % 23]}"


def ap1(n):
    return f"Sintetico{n:03d}"


def nombre(n):
    return f"Profesor{n:03d}"


# --------------------------------------------------------------------------
# Proceso
# --------------------------------------------------------------------------
def separador(texto):
    """El horario llega con ';' (CSV de Excel) o con ',' (TXT exportado por Stilus)."""
    return ";" if texto.count(";") >= texto.count(",") else ","


def registrar_hora(ruta, seud):
    """Primera pasada: da seudónimo a todo NIF que aparezca en el horario."""
    texto, _ = leer_texto(ruta)
    sep = separador(texto)
    for linea in texto.splitlines():
        c = linea.split(sep)
        if c[0].startswith("P#") and c[0][2:].strip():
            seud.para_nif(c[0][2:])
        elif c[0].startswith("G#"):
            for i in columnas_nif_grupo(c):
                seud.para_nif(c[i])
        elif c[0].startswith("H#") and len(c) >= 8 and c[7].strip():
            seud.para_nif(c[7])


def anonimizar_hora(ruta, seud, informe):
    texto, cod = leer_texto(ruta)
    eol = "\r\n" if "\r\n" in texto else "\n"
    salida, notacion = [], 0
    sep = separador(texto)
    for linea in texto.splitlines():
        c = linea.split(sep)
        pref = c[0][:2]
        if pref == "P#" and len(c) >= 7:
            n = seud.para_nif(c[0][2:])
            c[0] = "P#" + nif_sintetico(n)
            c[1], c[2] = nombre(n), f"{ap1(n)} Ficticio"
            c[4] = "01/01/1980"
            c[5], c[6] = ap1(n), "Ficticio"
        elif pref == "G#":
            for i in columnas_nif_grupo(c):
                c[i] = nif_sintetico(seud.para_nif(c[i]))
        elif pref == "H#" and len(c) >= 8:
            if c[7].strip():
                c[7] = nif_sintetico(seud.para_nif(c[7]))
            if "E+" in c[4]:
                notacion += 1
        salida.append(sep.join(c))
    informe.append(f"HORA2026: {len(salida)} líneas, separador «{sep}». Filas H# con el módulo en notación científica: {notacion}.")
    if notacion:
        informe.append("  AVISO: Excel estropeó el código de módulo; no se puede reconstruir desde este fichero.")
    return eol.join(salida) + eol, cod


def principal(a):
    rng = random.SystemRandom()
    seud = Seudonimos(rng)
    informe, textos_reales = [], {}

    cab_p, filas_p, esq_p = leer_tabla(a.profesores, a.codificacion_db)
    ic, idni = indice(cab_p, "Codigo"), indice(cab_p, "DNI")
    ia, inom = indice(cab_p, "Apellidos"), indice(cab_p, "Nombre")
    opc = {n: (indice(cab_p, n) if n.lower() in [c.lower() for c in cab_p] else None) for n in ("NRP", "Email")}
    for f in filas_p:
        seud.unir(f[idni], f[ic])
        for tipo, v in (("DNI", f[idni]), ("apellidos", f[ia]),
                        ("apellidos+nombre", f[inom] and f[ia] + " " + f[inom]),
                        ("nombre+apellidos", f[inom] and f[inom] + " " + f[ia])):
            if v and len(v.strip()) >= 5:
                textos_reales.setdefault(v.strip().lower(), tipo)
        for n, i in opc.items():
            if i is not None and len(f[i].strip()) >= 5:
                textos_reales.setdefault(f[i].strip().lower(), n)

    registrar_hora(a.hora, seud)
    cab_f, filas_f, esq_f = leer_tabla(a.faltas, a.codificacion_db)
    ip = indice(cab_f, "Profesor")
    for f in filas_f:
        if len(f) > ip and f[ip].strip():
            seud.para_codigo(f[ip])
    seud.barajar()
    texto_hora, cod_hora = anonimizar_hora(a.hora, seud, informe)

    os.makedirs(a.salida, exist_ok=True)
    with open(os.path.join(a.salida, "HORA2026_ANONIMIZADO.csv"), "w", encoding=cod_hora, newline="") as f:
        f.write(texto_hora)

    filas_prof = []
    for f in filas_p:
        n = seud.por_nif[norm_nif(f[idni])]
        filas_prof.append([str(n), nif_sintetico(n), f"{ap1(n)} Ficticio", nombre(n)])
    escribir_csv(os.path.join(a.salida, "PROFESORES_ANONIMIZADO.csv"), ["Codigo", "DNI", "Apellidos", "Nombre"], filas_prof)

    sin_prof, filas_falt = 0, []
    for f in filas_f:
        f = list(f)
        if len(f) > ip and f[ip].strip():
            f[ip] = str(seud.por_codigo[norm_codigo(f[ip])])
        else:
            sin_prof += 1
        filas_falt.append(f)
    escribir_csv(os.path.join(a.salida, "FALTASPR_ANONIMIZADO.csv"), cab_f, filas_falt)

    for nombre_fich, esq in (("ESQUEMA_PROFESORES.txt", esq_p), ("ESQUEMA_FALTASPR.txt", esq_f)):
        if esq:
            with open(os.path.join(a.salida, nombre_fich), "w", encoding="utf-8") as fh:
                fh.write(esq)

    # comprobación de fugas: ningún dato real puede aparecer en las salidas
    fugas = 0
    for nom in sorted(os.listdir(a.salida)):
        if nom == "INFORME.txt":
            continue
        with open(os.path.join(a.salida, nom), encoding=cod_hora if nom.startswith("HORA") else "utf-8-sig", errors="replace") as fh:
            cuerpo = fh.read().lower()
        for t, tipo in textos_reales.items():
            # palabra completa: evita falsos positivos dentro de otras palabras
            m = re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", cuerpo)
            if m:
                fugas += 1
                # se enmascara el valor para no volcar datos reales en pantalla
                mask = t[0] + "*" * (len(t) - 2) + t[-1]
                linea = cuerpo.count("\n", 0, m.start()) + 1
                informe.append(f"  Coincidencia: {tipo} «{mask}» ({len(t)} caracteres) en {nom}, línea {linea}.")
    informe += [
        f"PROFESORES: {len(filas_p)} fichas. FALTASPR: {len(filas_f)} registros ({sin_prof} sin código de profesor).",
        f"Profesores distintos con seudónimo: {seud.n}.",
        f"Comprobación de fugas: {'FALLA, hay ' + str(fugas) + ' coincidencias; NO compartas la carpeta' if fugas else 'sin coincidencias con nombres, apellidos, DNI, NRP o correos reales'}.",
        "Aviso: las fechas y motivos de las faltas se conservan. Con un horario conocido, una persona del centro podría reconocer a un compañero. Comparte solo con quien lo necesite.",
    ]
    with open(os.path.join(a.salida, "INFORME.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(informe) + "\n")
    if a.mapa:
        with open(a.mapa, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(["seudonimo", "NIF_real", "Codigo_real"])
            inv_c = {v: k for k, v in seud.por_codigo.items()}
            for k, v in sorted(seud.por_nif.items(), key=lambda x: x[1]):
                w.writerow([v, k, inv_c.get(v, "")])
        informe.append(f"Mapa real-seudónimo guardado en {a.mapa}. NO lo compartas.")
    print("\n".join(informe))
    return 1 if fugas else 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Seudonimiza HORA2026, PROFESORES y FALTASPR.")
    p.add_argument("--hora")
    p.add_argument("--profesores")
    p.add_argument("--faltas")
    p.add_argument("--salida", default="salida-anonimizada")
    p.add_argument("--mapa", default="mapa-seudonimos-PRIVADO.csv",
                   help="dónde guardar real↔seudónimo (fuera de --salida). '' para no guardarlo")
    p.add_argument("--codificacion-db", default="cp850", help="codificación de los textos de las .DB")
    p.add_argument("--esquema", help="solo vuelca el esquema de una tabla .DB (sin filas) y termina")
    a = p.parse_args(argv)
    if a.esquema:
        sys.stdout.reconfigure(encoding="utf-8")
        print(TablaParadox(open(a.esquema, "rb").read(), a.codificacion_db).volcado_esquema())
        return 0
    if not (a.hora and a.profesores and a.faltas):
        p.error("hacen falta --hora, --profesores y --faltas (o solo --esquema)")
    if a.mapa and os.path.abspath(os.path.dirname(os.path.abspath(a.mapa))) == os.path.abspath(a.salida):
        p.error("--mapa no puede estar dentro de --salida")
    return principal(a)


if __name__ == "__main__":
    sys.exit(main())
