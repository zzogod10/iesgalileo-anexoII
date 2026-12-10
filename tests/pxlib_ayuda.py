"""Lectura de tablas Paradox con pxlib (biblioteca C de terceros), independiente de src/anexo2/paradox.py.

Se usa solo en las pruebas, por ctypes. En Debian/Ubuntu: apt install libpx-dev (paquete pxlib1).
Si la biblioteca no está, DISPONIBLE es False y las pruebas que la necesitan se saltan.
"""
import ctypes
import ctypes.util

_nombre = ctypes.util.find_library("px") or "libpx.so.0"
try:
    _lib = ctypes.CDLL(_nombre)
except OSError:
    _lib = None
DISPONIBLE = _lib is not None


class _Campo(ctypes.Structure):
    _fields_ = [("nombre", ctypes.c_char_p), ("tipo", ctypes.c_char), ("tam", ctypes.c_int), ("dc", ctypes.c_int)]


if DISPONIBLE:
    _lib.PX_new.restype = ctypes.c_void_p
    for _f in ("PX_open_file", "PX_create_file", "PX_write_primary_index", "PX_read_primary_index",
               "PX_get_num_records", "PX_get_num_fields", "PX_get_recordsize", "PX_close", "PX_delete",
               "PX_get_record", "PX_get_data_short", "PX_get_data_alpha", "PX_get_field"):
        getattr(_lib, _f).argtypes = None
    _lib.PX_get_field.restype = ctypes.POINTER(_Campo)
    _lib.PX_get_record.restype = ctypes.c_void_p


def _abrir(ruta):
    doc = ctypes.c_void_p(_lib.PX_new())
    if _lib.PX_open_file(doc, ruta.encode()) != 0:
        raise OSError("pxlib no puede abrir " + ruta)
    return doc


def leer(ruta_db):
    """Devuelve (nombres_de_campo, filas) leídos con pxlib."""
    doc = _abrir(ruta_db)
    try:
        nf = _lib.PX_get_num_fields(doc)
        campos = [_lib.PX_get_field(doc, i).contents for i in range(nf)]
        nombres = [c.nombre.decode() for c in campos]
        tam = _lib.PX_get_recordsize(doc)
        filas = []
        for r in range(_lib.PX_get_num_records(doc)):
            buf = ctypes.create_string_buffer(tam)
            if not _lib.PX_get_record(doc, r, buf):
                raise OSError("pxlib no puede leer el registro %d" % r)
            off, fila = 0, []
            for c in campos:
                dato = ctypes.cast(ctypes.addressof(buf) + off, ctypes.c_char_p)
                if c.tipo == b"\x03":  # pxfShort
                    v = ctypes.c_short()
                    _lib.PX_get_data_short(doc, dato, c.tam, ctypes.byref(v))
                    fila.append(v.value)
                else:
                    p = ctypes.c_char_p()
                    _lib.PX_get_data_alpha(doc, dato, c.tam, ctypes.byref(p))
                    fila.append(p.value.decode("latin-1") if p.value else "")
                off += c.tam
            filas.append(fila)
        return nombres, filas
    finally:
        _lib.PX_close(doc)


def indice_valido(ruta_db, ruta_px):
    """True si pxlib abre el .PX y lo lee como índice primario de esa tabla."""
    doc = _abrir(ruta_px)
    try:
        return _lib.PX_read_primary_index(doc) == 0
    finally:
        _lib.PX_close(doc)


def px_de_referencia(ruta_db, ruta_px):
    """Escribe con pxlib el índice primario de ruta_db (6 campos de clave) para compararlo."""
    db = ctypes.c_void_p(_lib.PX_new())
    if _lib.PX_open_file(db, ruta_db.encode()) != 0:
        raise OSError("pxlib no puede abrir " + ruta_db)
    idx = ctypes.c_void_p(_lib.PX_new())
    campos = (_Campo * 6)()
    for i in range(6):
        c = _lib.PX_get_field(db, i).contents
        campos[i].nombre, campos[i].tipo, campos[i].tam = c.nombre, c.tipo, c.tam  # tipo 1 = A, 3 = S
    try:
        if _lib.PX_create_file(idx, campos, 6, ruta_px.encode(), 1) != 0:
            raise OSError("pxlib no puede crear " + ruta_px)
        if _lib.PX_write_primary_index(db, idx) != 0:
            raise OSError("pxlib no puede escribir el índice")
    finally:
        _lib.PX_close(idx)
        _lib.PX_close(db)
