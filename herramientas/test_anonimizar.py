"""Pruebas de anonimizar.py con datos inventados (nunca datos reales).

Ejecutar:  python -m unittest herramientas/test_anonimizar.py

Aviso: el escritor de Paradox de este fichero lo ha escrito la misma persona
(o agente) que el lector, así que prueba la coherencia interna, NO que el lector
funcione con una tabla real de IES2000. Eso se comprueba con --esquema sobre
el FALTASPR.DB real.
"""
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import anonimizar as an  # noqa: E402

PROFES = [  # (codigo, dni, apellidos, nombre, nrp, email)
    ("12", "12345678Z", "Quintanilla Obregon", "Ernestina", "0123456789A0001", "ernestina.q@educa.example"),
    ("345", "87654321X", "Villalonga Pimentel", "Teodoro", "9876543210A0001", "teodoro.v@educa.example"),
    ("7", "X1234567L", "Sandoval Echeverria", "Florinda", "5555555555A0001", "florinda.s@educa.example"),
]


def tabla_paradox(campos, filas, nombre_tabla="C:\\TEST\\T.DB"):
    """Escribe una tabla mínima con layout Paradox 4 (campos A, S, N, D)."""
    n = len(campos)
    tam_reg = sum(t for _, _, t in campos)
    cab = bytearray(0x78)
    info = b"".join(bytes([{"A": 1, "D": 2, "S": 3, "N": 6}[ty], tam]) for _, ty, tam in campos)
    nombres = nombre_tabla.encode() + b"\0" + b"".join(c.encode() + b"\0" for c, _, _ in campos)
    cab += info + b"\0" * (4 + 4 * n) + nombres
    tam_cab = (len(cab) + 0x3FF) // 0x400 * 0x400
    cab += b"\0" * (tam_cab - len(cab))
    struct.pack_into("<HH", cab, 0, tam_reg, tam_cab)
    cab[4], cab[5] = 2, 1
    struct.pack_into("<I", cab, 6, len(filas))
    struct.pack_into("<H", cab, 0x0E, 1)
    struct.pack_into("<H", cab, 0x21, n)
    cab[0x39] = 5
    cuerpo = bytearray(1024)
    struct.pack_into("<HHh", cuerpo, 0, 0, 0, (len(filas) - 1) * tam_reg)
    pos = 6
    for fila in filas:
        for (_, ty, tam), v in zip(campos, fila):
            if ty == "A":
                b = v.encode("cp850").ljust(tam, b"\0")
            elif ty == "S":
                b = struct.pack(">H", (int(v) & 0xFFFF) ^ 0x8000)
            elif ty == "N":
                b = struct.pack(">d", float(v))
                b = bytes([b[0] | 0x80]) + b[1:] if float(v) >= 0 else bytes(~x & 0xFF for x in b)
            cuerpo[pos:pos + tam] = b
            pos += tam
    return bytes(cab) + bytes(cuerpo)


class PruebasLector(unittest.TestCase):
    def test_lee_tabla_con_nombres_y_tipos(self):
        campos = [("Anno", "S", 2), ("Profesor", "A", 4), ("Jlectivas", "N", 8)]
        datos = tabla_paradox(campos, [("2025", "345", "3"), ("2026", "12", "0.5")])
        t = an.TablaParadox(datos)
        self.assertEqual([c[0] for c in t.campos], ["Anno", "Profesor", "Jlectivas"])
        self.assertEqual(t.filas(), [["2025", "345", "3"], ["2026", "12", "0.5"]])

    def test_rechaza_cabecera_incoherente(self):
        datos = bytearray(tabla_paradox([("A", "A", 4)], [("x",)]))
        struct.pack_into("<H", datos, 0, 99)  # tamaño de registro que no cuadra
        with self.assertRaises(ValueError):
            an.TablaParadox(bytes(datos))


class PruebasAnonimizacion(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        j = lambda *x: os.path.join(self.d, *x)
        with open(j("PROFESORES.csv"), "w", encoding="utf-8-sig", newline="") as f:
            f.write("Codigo;Apellidos;Nombre;NRP;DNI;Email\r\n")
            for c, dni, ap, no, nrp, em in PROFES:
                f.write(f"{c};{ap};{no};{nrp};{dni};{em}\r\n")
        hora = ["J#M11895;IES GALILEO;Marco;0;1;8:15;9:05;lectivo;D;;", "M#122421022008;DAGS;Dig. apl.;;;;;;;;"]
        for c, dni, ap, no, *_ in PROFES:
            hora.append(f"P#{dni};{no};{ap};N;01/02/1970;{ap.split()[0]};{ap.split()[1]};;;;")
            hora.append(f"G#1DAW;M11895;{dni};{PROFES[0][1]};;;;;;;")  # tutor y cotutor
            hora.append(f"H#M11895;0;1;INF2;1.22421E+11;;1DAW;{dni};8:15;9:05;")
        with open(j("HORA.csv"), "wb") as f:
            f.write(("\r\n".join(hora) + "\r\n").encode("cp1252"))
        with open(j("FALTAS.csv"), "w", encoding="utf-8-sig", newline="") as f:
            f.write("id_origen;Anno;Profesor;Motivo\r\n1;2025;12;A\r\n2;2025;345;J\r\n3;2025;9999;K\r\n4;2025;12;G\r\n")
        self.out = j("salida")
        self.mapa = j("mapa-PRIVADO.csv")

    def ejecutar(self, profesores=None, faltas=None):
        j = lambda *x: os.path.join(self.d, *x)
        return an.main(["--hora", j("HORA.csv"), "--profesores", profesores or j("PROFESORES.csv"),
                        "--faltas", faltas or j("FALTAS.csv"), "--salida", self.out, "--mapa", self.mapa])

    def leer(self, nombre, cod="utf-8-sig"):
        return open(os.path.join(self.out, nombre), encoding=cod).read()

    def test_no_queda_ningun_dato_real(self):
        self.assertEqual(self.ejecutar(), 0)
        todo = "".join(self.leer(n, "cp1252" if n.startswith("HORA") else "utf-8-sig")
                       for n in os.listdir(self.out)).lower()
        for _, dni, ap, no, nrp, em in PROFES:
            for real in (dni, ap, no, nrp, em):
                self.assertNotIn(real.lower(), todo)

    def test_horario_separado_por_comas_tambien_se_anonimiza(self):
        ruta = os.path.join(self.d, "HORA.csv")
        datos = open(ruta, "rb").read().decode("cp1252").replace(";", ",")
        open(ruta, "wb").write(datos.encode("cp1252"))
        self.assertEqual(self.ejecutar(), 0)
        nuevo = self.leer("HORA2026_ANONIMIZADO.csv", "cp1252")
        self.assertNotIn(";", nuevo)  # conserva el separador original
        todo = nuevo.lower()
        for _, dni, ap, no, nrp, em in PROFES:
            for real in (dni, ap, no):
                self.assertNotIn(real.lower(), todo)

    def test_mismo_profesor_mismo_seudonimo_en_los_tres_ficheros(self):
        self.ejecutar()
        profes = [l.split(";") for l in self.leer("PROFESORES_ANONIMIZADO.csv").splitlines()[1:]]
        por_dni = {p[1]: p[0] for p in profes}
        hora = self.leer("HORA2026_ANONIMIZADO.csv", "cp1252").splitlines()
        nifs_h = {l.split(";")[7] for l in hora if l.startswith("H#")}
        self.assertEqual(nifs_h, set(por_dni))
        faltas = [l.split(";") for l in self.leer("FALTASPR_ANONIMIZADO.csv").splitlines()[1:]]
        cod_12 = {f[2] for f in faltas if f[0] in ("1", "4")}
        self.assertEqual(len(cod_12), 1)  # el profesor 12 es el mismo en sus dos faltas
        self.assertIn(cod_12.pop(), por_dni.values())

    def test_codigo_sin_ficha_recibe_seudonimo_propio(self):
        self.ejecutar()
        faltas = [l.split(";") for l in self.leer("FALTASPR_ANONIMIZADO.csv").splitlines()[1:]]
        self.assertNotEqual(faltas[2][2], "9999")
        profes = {l.split(";")[0] for l in self.leer("PROFESORES_ANONIMIZADO.csv").splitlines()[1:]}
        self.assertNotIn(faltas[2][2], profes)

    def test_conserva_estructura_y_codificacion_del_horario(self):
        self.ejecutar()
        orig = open(os.path.join(self.d, "HORA.csv"), "rb").read().decode("cp1252").splitlines()
        nuevo = self.leer("HORA2026_ANONIMIZADO.csv", "cp1252").splitlines()
        self.assertEqual(len(orig), len(nuevo))
        for a, b in zip(orig, nuevo):
            self.assertEqual(a[:2], b[:2])
            self.assertEqual(a.count(";"), b.count(";"))
        self.assertIn("1.22421E+11", nuevo[4])  # no inventa el módulo estropeado

    def test_el_mapa_real_no_va_en_la_salida(self):
        self.ejecutar()
        self.assertNotIn("mapa-PRIVADO.csv", os.listdir(self.out))
        self.assertTrue(os.path.exists(self.mapa))

    def test_acepta_paradox_y_vuelca_esquema_sin_filas(self):
        campos = [("Anno", "S", 2), ("Profesor", "A", 4), ("Motivo", "A", 1)]
        db = os.path.join(self.d, "FALTASPR.DB")
        with open(db, "wb") as f:
            f.write(tabla_paradox(campos, [("2025", "12", "A"), ("2025", "345", "J")]))
        self.assertEqual(self.ejecutar(faltas=db), 0)
        esq = self.leer("ESQUEMA_FALTASPR.txt", "utf-8")
        self.assertIn("Profesor", esq)
        self.assertNotIn("345", esq.split("Cabecera")[0])
        filas = self.leer("FALTASPR_ANONIMIZADO.csv").splitlines()
        self.assertEqual(len(filas), 3)


if __name__ == "__main__":
    unittest.main()
