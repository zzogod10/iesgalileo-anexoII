"""Formato de tabla Borland Paradox 4.x: lectura y escritura de FALTASPR (.DB) y su índice primario (.PX).

Solo biblioteca estándar. Cubre únicamente lo que necesita FALTASPR: campos S (entero corto) y A
(alfanumérico), clave primaria en los primeros campos y cabecera de 2048 bytes con bloques de 2048.

Las cabeceras se construyen a partir de las de la copia vacía que envió Jefatura el 9/12/2026
(docs/AnexoII/referencia/): se conserva todo lo fijo (nombres de campo, tipos, tamaños, clave,
página de códigos) y solo se rellena lo que depende de los datos (número de registros y bloques).
"""

import struct

TAM_BLOQUE = 2048
TAM_CABECERA = 2048
TAM_REGISTRO = 36
CAB_BLOQUE = 6
REG_POR_BLOQUE = (TAM_BLOQUE - CAB_BLOQUE) // TAM_REGISTRO  # 56

# (nombre, tipo, tamaño) en el orden de ESQUEMA_FALTASPR.txt
CAMPOS = (
    ("Anno", "S", 2), ("Mes", "S", 2), ("Diac", "S", 2), ("Diaf", "S", 2),
    ("Profesor", "A", 4), ("Sesioninicio", "A", 2), ("Sesionfinal", "A", 2), ("Motivo", "A", 4),
    ("Jlectivas", "S", 2), ("Jreduccion", "S", 2), ("Jcomplementarias", "S", 2), ("Jmensuales", "S", 2),
    ("Ilectivas", "S", 2), ("Ireduccion", "S", 2), ("Icomplementarias", "S", 2), ("Imensuales", "S", 2),
)
NUM_CLAVE = 6
TAM_CLAVE = sum(c[2] for c in CAMPOS[:NUM_CLAVE])  # 14
CODIFICACION = "cp850"  # página de códigos «ascii» de la cabecera; el exportador solo emite ASCII

# Cabecera de la copia vacía (sin los ceros finales hasta 2048 bytes).
_CABECERA_DB = bytes.fromhex(
    "24000008000200000000010001000100010003000000cc9ee06b000000000000001000060000ff00ff000000005d8400"
    "32b1e06b12b1e06b0009010000001f0f0000000000000000000000000000000000ef0100000020000901090100000000"
    "5e07ff3b1100710100005203010191010200000000000000030203020302030201040102010201040302030203020302"
    "030203020302030276b1e06bc5b1e06bcab1e06bceb1e06bd3b1e06bd8b1e06be1b1e06beeb1e06bfab1e06b01b2e06b"
    "0bb2e06b16b2e06b27b2e06b32b2e06b3cb2e06b47b2e06b58b2e06b7265737474656d702e4442000000000000000000"
    "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000416e6e6f004d6573004469616300446961660050726f6665736f7200536573696f6e696e69"
    "63696f00536573696f6e66696e616c004d6f7469766f004a6c65637469766173004a726564756363696f6e004a636f6d"
    "706c656d656e746172696173004a6d656e7375616c657300496c656374697661730049726564756363696f6e0049636f"
    "6d706c656d656e74617269617300496d656e7375616c657300010002000300040005000f00100006000700080009000a"
    "000b000c000d000e006173636969"
)
_CABECERA_PX = bytes.fromhex(
    "14000008010200000000010001000100010004000000000000000000000001000006000000000000000000005d000000"
    "0ea1e06b02a1e06b00090100000000000000000000000000000100000000000000b70000000000000302030203020302"
    "0104010212a1e06b7265737474656d702e5058"
)


class ErrorParadox(ValueError):
    """Fila o fichero que no cumple el formato de FALTASPR."""


def codificar_campo(tipo, tam, valor, nombre="campo"):
    if tipo == "S":
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise ErrorParadox("%s: se esperaba un entero, no %r" % (nombre, valor))
        if not -32767 <= valor <= 32767:
            raise ErrorParadox("%s: %d fuera del rango de un entero corto" % (nombre, valor))
        return struct.pack(">H", (valor & 0xFFFF) ^ 0x8000)
    if not isinstance(valor, str):
        raise ErrorParadox("%s: se esperaba texto, no %r" % (nombre, valor))
    try:
        b = valor.encode("ascii")
    except UnicodeEncodeError:
        raise ErrorParadox("%s: solo se admite ASCII (%r)" % (nombre, valor)) from None
    if len(b) > tam:
        raise ErrorParadox("%s: %r supera los %d caracteres" % (nombre, valor, tam))
    if b"\x00" in b:
        raise ErrorParadox("%s: no puede contener caracteres nulos" % nombre)
    return b.ljust(tam, b"\x00")


def decodificar_campo(tipo, b):
    if tipo == "A":
        return b.split(b"\x00")[0].decode(CODIFICACION).rstrip(" ")
    v = int.from_bytes(b, "big")
    if v == 0:
        return None  # nulo de Paradox
    v ^= 0x8000
    return v - 0x10000 if v >= 0x8000 else v


def codificar_fila(valores):
    """Pasa una fila de 16 valores (int o str, en el orden de CAMPOS) a 36 bytes."""
    if len(valores) != len(CAMPOS):
        raise ErrorParadox("la fila tiene %d campos y FALTASPR tiene %d" % (len(valores), len(CAMPOS)))
    return b"".join(
        codificar_campo(t, n, v, nom) for (nom, t, n), v in zip(CAMPOS, valores)
    )


def decodificar_fila(b):
    out, p = [], 0
    for _, t, n in CAMPOS:
        out.append(decodificar_campo(t, b[p:p + n]))
        p += n
    return out


def _bloques_datos(registros):
    """Registros (bytes, ya ordenados por clave) -> bytes de los bloques de datos."""
    trozos = [registros[i:i + REG_POR_BLOQUE] for i in range(0, len(registros), REG_POR_BLOQUE)] or [[]]
    n = len(trozos)
    out = bytearray()
    for i, t in enumerate(trozos, 1):
        sig = i + 1 if i < n else 0
        extra = (len(t) - 1) * TAM_REGISTRO
        bloque = struct.pack("<HHh", sig, i - 1, extra) + b"".join(t)
        out += bloque.ljust(TAM_BLOQUE, b"\x00")
    return bytes(out), n


def construir_db(filas):
    """Devuelve el contenido de un .DB con esas filas, ordenadas por clave primaria.

    Lanza ErrorParadox si una fila no es válida o si la clave primaria (6 primeros
    campos) se repite; no escribe nada, solo devuelve bytes.
    """
    regs = {}
    for i, f in enumerate(filas, 1):
        try:
            r = codificar_fila(list(f))
        except ErrorParadox as e:
            raise ErrorParadox("fila %d: %s" % (i, e)) from None
        k = r[:TAM_CLAVE]
        if k in regs:
            raise ErrorParadox("fila %d: clave primaria repetida %r" % (i, decodificar_fila(r)[:NUM_CLAVE]))
        regs[k] = r
    ordenados = [regs[k] for k in sorted(regs)]
    datos, n = _bloques_datos(ordenados)
    cab = bytearray(_CABECERA_DB.ljust(TAM_CABECERA, b"\x00"))
    struct.pack_into("<I", cab, 0x06, len(ordenados))
    struct.pack_into("<HHHH", cab, 0x0A, n, n, 1, n)
    return bytes(cab) + datos


# Una entrada de índice: clave (14) + bloque de datos + nº de registros del bloque + 0 (3 enteros cortos).
TAM_ENTRADA = TAM_CLAVE + 6
ENTRADAS_POR_BLOQUE = (TAM_BLOQUE - CAB_BLOQUE) // TAM_ENTRADA  # 102


def construir_px(db):
    """Índice primario (.PX) de un .DB construido con construir_db, con un nivel de índice.

    Cada entrada lleva la clave del primer registro de un bloque de datos, el número de ese
    bloque y cuántos registros tiene (la misma disposición que escribe pxlib). Con un nivel caben
    102 bloques de datos, unos 5.700 registros; un mes de faltas queda muy por debajo.
    """
    nreg = struct.unpack_from("<I", db, 0x06)[0]
    nbloques = struct.unpack_from("<H", db, 0x0A)[0]
    cab = bytearray(_CABECERA_PX.ljust(TAM_CABECERA, b"\x00"))
    if nreg == 0:
        return bytes(cab) + b"\x00\x00\x00\x00\xec\xff".ljust(TAM_BLOQUE, b"\x00")
    if nbloques > ENTRADAS_POR_BLOQUE:
        raise ErrorParadox(
            "demasiadas filas para el índice de un nivel (%d bloques de datos, máximo %d)"
            % (nbloques, ENTRADAS_POR_BLOQUE)
        )
    entradas = bytearray()
    for b in range(1, nbloques + 1):
        off = TAM_CABECERA + (b - 1) * TAM_BLOQUE
        extra = struct.unpack_from("<h", db, off + 4)[0]
        clave = db[off + CAB_BLOQUE:off + CAB_BLOQUE + TAM_CLAVE]
        entradas += clave + struct.pack(">HHH", b ^ 0x8000, (extra // TAM_REGISTRO + 1) ^ 0x8000, 0x8000)
    struct.pack_into("<I", cab, 0x06, nbloques)
    cab[0x20] = 1  # niveles de índice
    bloque = struct.pack("<HHh", 0, 0, nbloques * TAM_ENTRADA - TAM_ENTRADA) + bytes(entradas)
    return bytes(cab) + bloque.ljust(TAM_BLOQUE, b"\x00")


def leer_db(datos):
    """Lee los bytes de un .DB de FALTASPR y devuelve la lista de filas (listas de 16 valores).

    Recorre la cadena de bloques igual que Paradox, no se fía solo del número de registros.
    """
    if len(datos) < TAM_CABECERA:
        raise ErrorParadox("fichero demasiado corto para ser una tabla Paradox")
    tam_reg, tam_cab, tipo, bloque_kb, nreg = struct.unpack_from("<HHBBI", datos, 0)
    if (tam_reg, tam_cab, bloque_kb * 1024) != (TAM_REGISTRO, TAM_CABECERA, TAM_BLOQUE):
        raise ErrorParadox("no es una tabla FALTASPR: registro %d, cabecera %d, bloque %d KB" % (tam_reg, tam_cab, bloque_kb))
    nbloques, primero = struct.unpack_from("<HH", datos, 0x0C)  # fileBlocks, firstBlock
    if datos[0x39] != 0x09 or struct.unpack_from("<H", datos, 0x21)[0] != len(CAMPOS):
        raise ErrorParadox("versión o número de campos distintos de FALTASPR")
    filas, visto, b = [], set(), primero
    while b:
        if b in visto or b > nbloques:
            raise ErrorParadox("cadena de bloques corrupta")
        visto.add(b)
        off = TAM_CABECERA + (b - 1) * TAM_BLOQUE
        if off + TAM_BLOQUE > len(datos):
            raise ErrorParadox("bloque %d fuera del fichero" % b)
        sig, _, extra = struct.unpack_from("<HHh", datos, off)
        if extra >= 0:
            for r in range(extra // TAM_REGISTRO + 1):
                ini = off + CAB_BLOQUE + r * TAM_REGISTRO
                filas.append(decodificar_fila(datos[ini:ini + TAM_REGISTRO]))
        b = sig
    if len(filas) != nreg:
        raise ErrorParadox("la cabecera dice %d registros y hay %d" % (nreg, len(filas)))
    return filas
