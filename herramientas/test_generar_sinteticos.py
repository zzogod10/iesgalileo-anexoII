import csv
import os
import tempfile
import unittest

import anonimizar as an
import generar_sinteticos as g


class PruebasGenerador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp()
        cls.datos = g.construir(semilla=7, n_profes=30)
        g.escribir(cls.datos, cls.d)
        cls.hora = open(os.path.join(cls.d, "HORA2026_SINTETICO.txt"), "rb").read().decode("cp1252")
        cls.lineas = cls.hora.splitlines()

    def test_formato_de_cada_tipo_de_linea(self):
        campos = {"J#": 9, "A#": 2, "M#": 4, "T#": 4, "P#": 7, "G#": 5, "H#": 13}
        for l in self.lineas:
            self.assertEqual(len(l.split(",")), campos[l[:2]], l)

    def test_separador_y_modulos_sin_notacion_cientifica(self):
        self.assertEqual(an.separador(self.hora), ",")
        self.assertNotIn("E+", self.hora)

    def test_los_nif_de_h_y_g_existen_en_p(self):
        nifs = {l.split(",")[0][2:] for l in self.lineas if l.startswith("P#")}
        for l in self.lineas:
            c = l.split(",")
            if l.startswith("H#"):
                self.assertIn(c[7], nifs)
            if l.startswith("G#"):
                self.assertIn(c[2], nifs)
                self.assertTrue(c[3] == "" or c[3] in nifs)

    def test_hay_algun_cotutor(self):
        self.assertTrue(any(l.startswith("G#") and l.split(",")[3] for l in self.lineas))

    def test_sin_choques_de_horario(self):
        vistos = {k: set() for k in ("profe", "grupo", "aula")}
        for l in self.lineas:
            if not l.startswith("H#"):
                continue
            c = l.split(",")
            for clave, val in (("profe", c[7]), ("grupo", c[6]), ("aula", c[3])):
                if val and c[4]:  # grupo y aula solo cuentan en horas con módulo
                    k = (val, c[1], c[2])
                    self.assertNotIn(k, vistos[clave], l)
                    vistos[clave].add(k)
            self.assertNotIn(c[2], ("4", "8", "10", "14"))  # recreos y franja no lectiva

    def test_cada_hora_lleva_modulo_o_tipo_y_no_ambos(self):
        for l in self.lineas:
            if l.startswith("H#"):
                c = l.split(",")
                self.assertNotEqual(bool(c[4]), bool(c[5]), l)

    def test_los_nif_estan_en_rango_ficticio(self):
        for l in self.lineas:
            if l.startswith("P#"):
                self.assertTrue(l.split(",")[0][2:].startswith("9100"))

    def test_faltas_tienen_16_campos_y_codigos_de_profesor_validos(self):
        with open(os.path.join(self.d, "FALTASPR_SINTETICO.csv"), encoding="utf-8-sig") as f:
            filas = list(csv.reader(f, delimiter=";"))
        self.assertEqual(filas[0], g.CAB_FALTAS)
        codigos = {str(p["codigo"]) for p in self.datos["profes"]}
        self.assertGreater(len(filas), 10)
        for r in filas[1:]:
            self.assertEqual(len(r), 16)
            self.assertIn(r[4], codigos)
            self.assertLessEqual(int(r[2]), int(r[3]))

    def test_clave_primaria_sin_duplicados(self):
        # la clave primaria de FALTASPR son sus 6 primeros campos (docs/AnexoII/referencia)
        with open(os.path.join(self.d, "FALTASPR_SINTETICO.csv"), encoding="utf-8-sig") as f:
            claves = [tuple(r[:6]) for r in list(csv.reader(f, delimiter=";"))[1:]]
        self.assertEqual(len(claves), len(set(claves)))

    def test_misma_semilla_mismos_ficheros(self):
        otra = tempfile.mkdtemp()
        g.escribir(g.construir(semilla=7, n_profes=30), otra)
        for n in ("HORA2026_SINTETICO.txt", "PROFESORES_SINTETICO.csv", "FALTASPR_SINTETICO.csv"):
            self.assertEqual(open(os.path.join(self.d, n), "rb").read(), open(os.path.join(otra, n), "rb").read())

    def test_el_anonimizador_acepta_los_datos_sinteticos(self):
        # los ficheros sintéticos deben poder pasar por la misma tubería que los reales
        prof = os.path.join(self.d, "PROFESORES_SINTETICO.csv")
        out = os.path.join(self.d, "anon")
        rc = an.main(["--hora", os.path.join(self.d, "HORA2026_SINTETICO.txt"), "--profesores", prof,
                      "--faltas", os.path.join(self.d, "FALTASPR_SINTETICO.csv"), "--salida", out,
                      "--mapa", os.path.join(self.d, "mapa-PRIVADO.csv")])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
