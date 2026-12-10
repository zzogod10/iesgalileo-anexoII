import os
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

from anexo2 import paradox as P  # noqa: E402
from tests import pxlib_ayuda as PXL  # noqa: E402

REF = os.path.join(RAIZ, "docs", "AnexoII", "referencia")


def fila(dia=1, prof="0001", ses="#", **kw):
    f = [2026, 9, dia, dia, prof, ses, ses, "K", 4, 0, 1, 0, 0, 0, 0, 0]
    return f


def leer_ref(nombre):
    with open(os.path.join(REF, nombre), "rb") as f:
        return f.read()


class TestCodificacion(unittest.TestCase):
    def test_corto_con_signo_invertido_y_big_endian(self):
        self.assertEqual(P.codificar_campo("S", 2, 0), b"\x80\x00")
        self.assertEqual(P.codificar_campo("S", 2, 2026), b"\x87\xea")
        self.assertEqual(P.codificar_campo("S", 2, -1), b"\x7f\xff")

    def test_alfanumerico_relleno_con_ceros(self):
        self.assertEqual(P.codificar_campo("A", 2, "#"), b"#\x00")
        self.assertEqual(P.codificar_campo("A", 4, "K"), b"K\x00\x00\x00")

    def test_ida_y_vuelta(self):
        f = fila() 
        self.assertEqual(P.decodificar_fila(P.codificar_fila(f)), f)
        self.assertEqual(len(P.codificar_fila(f)), P.TAM_REGISTRO)

    def test_rechaza_valores_invalidos(self):
        for malo in (
            fila()[:15],
            [True] + fila()[1:],
            ["2026"] + fila()[1:],
            [40000] + fila()[1:],
            fila(prof="12345"),
            fila(prof="ñ"),
            fila(prof="a\x00"),
        ):
            with self.assertRaises(P.ErrorParadox, msg=repr(malo)):
                P.codificar_fila(malo)


class TestEstructura(unittest.TestCase):
    def test_vacio_identico_byte_a_byte_a_la_referencia_de_jefatura(self):
        db = P.construir_db([])
        self.assertEqual(db, leer_ref("FALTASPR_VACIA.DB"))
        self.assertEqual(P.construir_px(db), leer_ref("FALTASPR_VACIA.PX"))

    def test_con_filas_la_cabecera_solo_cambia_en_numero_de_registros_y_bloques(self):
        ref = leer_ref("FALTASPR_VACIA.DB")[:2048]
        db = P.construir_db([fila(d) for d in range(1, 29)])
        dif = [i for i in range(2048) if db[i] != ref[i]]
        self.assertEqual(dif, [0x06])  # 28 registros; bloques y punteros ya valen 1 como en la vacía

    def test_tamano_y_bloques(self):
        self.assertEqual(P.REG_POR_BLOQUE, 56)
        db = P.construir_db([fila(1 + i % 28, "%04d" % i) for i in range(57)])
        self.assertEqual(len(db), 2048 * 3)
        self.assertEqual(P.leer_db(db), sorted((fila(1 + i % 28, "%04d" % i) for i in range(57)), key=lambda f: (f[2], f[3], f[4])))

    def test_ordena_por_clave_primaria(self):
        a, b, c = fila(3, "0002"), fila(1, "0009"), fila(1, "0001")
        self.assertEqual(P.leer_db(P.construir_db([a, b, c])), [c, b, a])

    def test_clave_repetida(self):
        with self.assertRaises(P.ErrorParadox):
            P.construir_db([fila(1, "0001"), fila(1, "0001")])

    def test_misma_clave_distinta_sesion_no_es_repetida(self):
        self.assertEqual(len(P.leer_db(P.construir_db([fila(1, "0001", "#"), fila(1, "0001", "1")]))), 2)

    def test_lectura_rechaza_ficheros_que_no_son_faltaspr(self):
        for malo in (b"", b"\x00" * 5000, leer_ref("FALTASPR_VACIA.PX")):
            with self.assertRaises(P.ErrorParadox):
                P.leer_db(malo)

    def test_lectura_detecta_cadena_de_bloques_rota(self):
        db = bytearray(P.construir_db([fila(1 + i % 28, "%04d" % i) for i in range(60)]))
        db[2048:2050] = b"\x01\x00"  # el bloque 1 apunta a sí mismo
        with self.assertRaises(P.ErrorParadox):
            P.leer_db(bytes(db))

    def test_indice_de_un_nivel_tiene_limite(self):
        n = (P.ENTRADAS_POR_BLOQUE + 1) * P.REG_POR_BLOQUE
        filas = [fila(1, "%04d" % i) for i in range(n)]
        db = P.construir_db(filas)
        with self.assertRaises(P.ErrorParadox):
            P.construir_px(db)


@unittest.skipUnless(PXL.DISPONIBLE, "pxlib no está instalada (apt install libpx-dev)")
class TestContraPxlib(unittest.TestCase):
    """Lectura de vuelta con pxlib, una biblioteca C ajena a nuestro código."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def ruta(self, n):
        return os.path.join(self.tmp.name, n)

    def escribir(self, filas):
        db = P.construir_db(filas)
        with open(self.ruta("T.DB"), "wb") as f:
            f.write(db)
        with open(self.ruta("T.PX"), "wb") as f:
            f.write(P.construir_px(db))
        return db

    def test_pxlib_lee_los_16_campos_y_los_valores(self):
        filas = [fila(1 + i % 28, "%04d" % (i * 7), "#" if i % 3 else "N1") for i in range(130)]
        filas[5][8:] = [1, 2, 3, 4, -5, 6, 7, 32767]
        self.escribir(filas)
        nombres, leidas = PXL.leer(self.ruta("T.DB"))
        self.assertEqual(nombres, [c[0] for c in P.CAMPOS])
        self.assertEqual(leidas, sorted(filas, key=lambda f: P.codificar_fila(f)[:P.TAM_CLAVE]))

    def test_pxlib_lee_la_tabla_vacia(self):
        # pxlib avisa por stderr con la tabla vacía; también con la copia vacía de Jefatura (mismos bytes)
        self.escribir([])
        self.assertEqual(PXL.leer(self.ruta("T.DB"))[1], [])

    def test_pxlib_acepta_el_indice(self):
        self.escribir([fila(1 + i % 28, "%04d" % i) for i in range(200)])
        self.assertTrue(PXL.indice_valido(self.ruta("T.DB"), self.ruta("T.PX")))

    def test_bloques_del_indice_iguales_a_los_que_escribe_pxlib(self):
        for n in (1, 56, 57, 500, 5000):
            with self.subTest(filas=n):
                filas = [fila(1 + i % 28, "%04d" % i) for i in range(n)]
                filas = [f[:2] + [1 + i % 28, 1 + i % 28] + f[4:] for i, f in enumerate(filas)]
                db = self.escribir(filas)
                PXL.px_de_referencia(self.ruta("T.DB"), self.ruta("REF.PX"))
                with open(self.ruta("REF.PX"), "rb") as f:
                    ref = f.read()
                self.assertEqual(P.construir_px(db)[2048:], ref[2048:])


if __name__ == "__main__":
    unittest.main()
