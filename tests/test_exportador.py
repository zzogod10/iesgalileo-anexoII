import csv
import os
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

from anexo2 import exportador as E  # noqa: E402
from anexo2 import paradox as P  # noqa: E402
from tests import pxlib_ayuda as PXL  # noqa: E402

SINTETICO = os.path.join(RAIZ, "datos-sinteticos", "FALTASPR_SINTETICO.csv")


def fila(dia=1, prof="0001", **kw):
    d = dict(zip(E.CAMPOS, [2026, 9, dia, dia, prof, "#", "#", "K", 4, 0, 1, 0, 0, 0, 0, 0]))
    d.update(kw)
    return d


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = os.path.join(self.tmp.name, "FALTASPR.DB")
        self.px = os.path.join(self.tmp.name, "FALTASPR.PX")

    def ficheros(self):
        return sorted(os.listdir(self.tmp.name))


class TestExportarMes(Base):
    def test_escribe_db_y_px_y_se_lee_de_vuelta(self):
        filas = [fila(3, "0002"), fila(1, "0009"), fila(1, "0001", Sesioninicio="N1", Sesionfinal="N3")]
        self.assertEqual(E.exportar_mes(filas, self.db), (self.db, self.px))
        self.assertEqual(self.ficheros(), ["FALTASPR.DB", "FALTASPR.PX"])
        leidas = E.leer_faltaspr(self.db)
        leidas = [list(f.como_lista()) if hasattr(f, "como_lista") else f for f in leidas]
        esperadas = [[f[c] for c in E.CAMPOS] for f in (filas[2], filas[1], filas[0])]
        self.assertEqual(leidas, esperadas)

    def test_acepta_secuencias(self):
        E.exportar_mes([list(fila().values())], self.db)
        self.assertEqual(len(E.leer_faltaspr(self.db)), 1)

    def test_ruta_px_explicita(self):
        px = os.path.join(self.tmp.name, "otro.PX")
        E.exportar_mes([fila()], self.db, px)
        self.assertEqual(self.ficheros(), ["FALTASPR.DB", "otro.PX"])

    def test_los_ficheros_son_legibles_por_todos(self):
        E.exportar_mes([fila()], self.db)
        self.assertEqual(os.stat(self.db).st_mode & 0o777, 0o644)

    def test_no_sobrescribe_ni_toca_lo_existente(self):
        with open(self.db, "wb") as f:
            f.write(b"datos reales")
        with self.assertRaises(E.ErrorExportacion):
            E.exportar_mes([fila()], self.db)
        with open(self.db, "rb") as f:
            self.assertEqual(f.read(), b"datos reales")
        self.assertEqual(self.ficheros(), ["FALTASPR.DB"])

    def test_sobrescribir_si_se_pide(self):
        E.exportar_mes([fila()], self.db)
        E.exportar_mes([fila(2), fila(3)], self.db, sobrescribir=True)
        self.assertEqual(len(E.leer_faltaspr(self.db)), 2)

    def test_error_no_deja_ficheros_a_medias(self):
        malas = {
            "sin filas": [],
            "clave repetida": [fila(), fila()],
            "dos meses": [fila(), fila(Mes=10)],
            "mes 13": [fila(Mes=13)],
            "diac > diaf": [fila(Diac=5, Diaf=2)],
            "dia 0": [fila(Diac=0)],
            "profesor largo": [fila(prof="12345")],
            "profesor vacío": [fila(prof=" ")],
            "sesión rara": [fila(Sesioninicio="xyz")],
            "motivo vacío": [fila(Motivo="")],
            "horas negativas": [fila(Jlectivas=-1)],
            "horas no enteras": [fila(Jlectivas=1.5)],
            "falta un campo": [{"Anno": 2026}],
            "campo de más": [list(fila().values()) + [0]],
            "año absurdo": [fila(Anno=26)],
        }
        for nombre, filas in malas.items():
            with self.subTest(nombre), self.assertRaises(E.ErrorExportacion):
                E.exportar_mes(filas, self.db)
            self.assertEqual(self.ficheros(), [], nombre)

    def test_destino_inexistente_no_deja_restos(self):
        with self.assertRaises(OSError):
            E.exportar_mes([fila()], os.path.join(self.tmp.name, "no", "FALTASPR.DB"))
        self.assertEqual(self.ficheros(), [])

    def test_mismo_fichero_para_db_y_px(self):
        with self.assertRaises(E.ErrorExportacion):
            E.exportar_mes([fila()], self.db, self.db)

    def test_demasiadas_filas_para_el_indice_no_escribe_nada(self):
        filas = [fila(prof="%04d" % i) for i in range((P.ENTRADAS_POR_BLOQUE + 1) * P.REG_POR_BLOQUE)]
        with self.assertRaises(E.ErrorExportacion):
            E.exportar_mes(filas, self.db)
        self.assertEqual(self.ficheros(), [])


class TestConDatosSinteticos(Base):
    def filas_csv(self):
        with open(SINTETICO, newline="", encoding="utf-8-sig") as f:
            return list(csv.DictReader(f, delimiter=";"))

    def test_csv_sintetico_sin_claves_repetidas_en_ningun_mes(self):
        for (a, m) in sorted({(int(r["Anno"]), int(r["Mes"])) for r in self.filas_csv()}):
            with self.subTest(anno=a, mes=m):
                filas = E.leer_csv(SINTETICO, a, m)
                self.assertTrue(filas)
                E.construir(filas)  # valida PK única y rangos

    @unittest.skipUnless(PXL.DISPONIBLE, "pxlib no está instalada (apt install libpx-dev)")
    def test_cada_mes_del_sintetico_se_lee_igual_con_pxlib(self):
        for (a, m) in sorted({(int(r["Anno"]), int(r["Mes"])) for r in self.filas_csv()}):
            with self.subTest(anno=a, mes=m):
                filas = E.leer_csv(SINTETICO, a, m)
                destino = os.path.join(self.tmp.name, "%d-%02d.DB" % (a, m))
                E.exportar_mes(filas, destino)
                nombres, leidas = PXL.leer(destino)
                self.assertEqual(nombres, E.CAMPOS)
                self.assertEqual(sorted(map(tuple, leidas)), sorted(map(tuple, filas)))
                self.assertTrue(PXL.indice_valido(destino, destino[:-3] + ".PX"))

    def test_linea_de_ordenes(self):
        salida = os.path.join(self.tmp.name, "S.DB")
        self.assertEqual(E.main([SINTETICO, salida, "--anno", "2025", "--mes", "9"]), 0)
        self.assertEqual(len(E.leer_faltaspr(salida)), len(E.leer_csv(SINTETICO, 2025, 9)))
        self.assertEqual(E.main([SINTETICO, salida, "--anno", "2025", "--mes", "9"]), 1)  # ya existe
        self.assertEqual(E.main([SINTETICO, salida, "--anno", "1999", "--sobrescribir"]), 1)  # sin filas


if __name__ == "__main__":
    unittest.main()
