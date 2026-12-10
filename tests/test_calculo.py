import csv
import datetime as d
import os
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "src"))

from anexo2 import (CAMPOS_FALTASPR, FilaFaltas, HorarioError, calcular_ausencia,  # noqa: E402
                    calcular_horas, cargar_horario, cargar_profesores, parsear_horario)

# Horario inventado, calculado a mano. Profesor 1X:
#  lunes: p1 módulo, p2 módulo, p3 TUT(L), p4 GREC en recreo, p5 G(C), p6 DD, p7 PLAC(R), p9 RDP(C)
#  martes: p10 módulo (N7, hueco), p11 módulo (N1), p12 módulo (N2)
HORA = """J#M1,X,Marco,0,4,10:55,11:20,recreo,D
J#M1,X,Marco,0,5,11:20,12:10,lectivo,D
J#M1,X,Marco,0,10,15:00,15:45,no lectivo,V
T#TUT,Tutoria,L,2
T#G,Guardia,C,3
T#GREC,Guardia Recreo,C,3
T#RDP,Reunion,C,1
T#DD,Despacho,L,10
T#PLAC,Lactancia,R,5
P#1X,Ana,Perez,N,01/01/1980,Perez,X
H#M1,0,1,A1,111,,1A,1X,08:15,09:05,,,
H#M1,0,2,A1,111,,1A,1X,09:10,10:00,S,,
H#M1,0,3,,,TUT,1A,1X,10:05,10:55,,,
H#M1,0,4,,,GREC,,1X,10:55,11:20,,,
H#M1,0,5,,,G,,1X,11:20,12:10,,,
H#M1,0,6,,,DD,,1X,12:15,13:05,,,
H#M1,0,7,,,PLAC,,1X,13:10,14:00,,,
H#M1,0,9,,,RDP,,1X,14:10,15:00,,,
H#M1,1,10,A1,111,,1A,1X,15:00,15:45,,,
H#M1,1,11,A1,111,,1A,1X,15:45,16:35,,,
H#M1,1,12,A1,111,,1A,1X,16:35,17:25,,,
"""
LUN = d.date(2026, 3, 30)   # lunes
MAR = d.date(2026, 3, 31)


class PruebasCalculo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = parsear_horario(HORA)

    def horas(self, a, b, si="#", sf="#", **kw):
        return calcular_horas(self.h, "1X", a, b, si, sf, **kw)

    def test_dia_completo(self):
        (m,) = self.horas(LUN, LUN)
        # lectivas p1,p2,p3; reducción p6 (DD); complementarias p5,p9; sin recreo (p4) ni permiso R (p7)
        self.assertEqual((m.lectivas, m.reduccion, m.complementarias), (3, 1, 2))
        self.assertEqual((m.diac, m.diaf, m.sesioninicio, m.sesionfinal), (30, 30, "#", "#"))

    def test_martes_incluye_hueco_n7_si_tuviera_horas(self):
        (m,) = self.horas(MAR, MAR)
        self.assertEqual((m.lectivas, m.reduccion, m.complementarias), (3, 0, 0))

    def test_parcial_sesiones_2_a_5(self):
        # sesión 2 = p2, 3 = p3, 4 = p5, 5 = p6 -> p2 y p3 lectivas, p5 comp., p6 reducción
        (m,) = self.horas(LUN, LUN, "2", "5")
        self.assertEqual((m.lectivas, m.reduccion, m.complementarias), (2, 1, 1))
        self.assertEqual((m.sesioninicio, m.sesionfinal), ("2", "5"))

    def test_recreo_no_cuenta(self):
        (m,) = self.horas(LUN, LUN, "3R", "3R")
        self.assertEqual((m.lectivas, m.reduccion, m.complementarias), (0, 0, 0))

    def test_permiso_r_no_cuenta(self):
        (m,) = self.horas(LUN, LUN, "6", "6")  # sesión 6 = p7 = PLAC
        self.assertEqual((m.lectivas, m.reduccion, m.complementarias), (0, 0, 0))

    def test_sesion_7_es_periodo_9(self):
        (m,) = self.horas(LUN, LUN, "7", "7")
        self.assertEqual((m.lectivas, m.reduccion, m.complementarias), (0, 0, 1))

    def test_tarde_n1_n2(self):
        (m,) = self.horas(MAR, MAR, "N1", "N2")
        self.assertEqual(m.lectivas, 2)

    def test_fin_de_semana_sin_horas(self):
        (m,) = self.horas(d.date(2026, 3, 28), d.date(2026, 3, 29))
        self.assertEqual((m.lectivas, m.reduccion, m.complementarias), (0, 0, 0))

    def test_festivo_no_cuenta(self):
        (m,) = self.horas(LUN, MAR, festivos={LUN})
        self.assertEqual((m.lectivas, m.reduccion, m.complementarias), (3, 0, 0))

    def test_cambio_de_mes_una_entrada_por_mes(self):
        marzo, abril = self.horas(LUN, d.date(2026, 4, 1))
        self.assertEqual((marzo.mes, marzo.diac, marzo.diaf), (3, 30, 31))
        self.assertEqual((marzo.lectivas, marzo.reduccion, marzo.complementarias), (6, 1, 2))
        self.assertEqual((abril.mes, abril.diac, abril.diaf), (4, 1, 1))  # miércoles sin horas
        self.assertEqual((abril.lectivas, abril.reduccion, abril.complementarias), (0, 0, 0))

    def test_cambio_de_anno(self):
        dic, ene = self.horas(d.date(2026, 12, 31), d.date(2027, 1, 4))
        self.assertEqual((dic.anno, dic.mes, dic.diac, dic.diaf, dic.lectivas), (2026, 12, 31, 31, 0))
        self.assertEqual((ene.anno, ene.mes, ene.diac, ene.diaf), (2027, 1, 1, 4))
        self.assertEqual((ene.lectivas, ene.reduccion, ene.complementarias), (3, 1, 2))  # lunes 4 de enero

    def test_parcial_de_varios_dias(self):
        # lunes desde sesión 4 (p5): G, DD, RDP; martes hasta N1 (p11): módulos de p10 y p11
        (m,) = self.horas(LUN, MAR, "4", "N1")
        self.assertEqual((m.lectivas, m.reduccion, m.complementarias), (2, 1, 2))

    def test_bisiesto(self):
        a, b = self.horas(d.date(2028, 2, 28), d.date(2028, 3, 1))
        self.assertEqual((a.diac, a.diaf, b.diac, b.diaf), (28, 29, 1, 1))

    def test_errores(self):
        with self.assertRaises(ValueError):
            self.horas(MAR, LUN)
        with self.assertRaises(ValueError):
            self.horas(LUN, LUN, "5", "2")
        with self.assertRaises(ValueError):
            self.horas(LUN, LUN, "9", "#")

    def test_ausencia_justificada_e_injustificada(self):
        (f,) = calcular_ausencia(self.h, "1X", LUN, LUN, "K", mensuales=2)
        self.assertEqual(f.como_lista(), [2026, 3, 30, 30, "1X", "#", "#", "K", 3, 1, 2, 2, 0, 0, 0, 0])
        (g,) = calcular_ausencia(self.h, "1X", LUN, LUN, "K", justificada=False, mensuales=2, profesor="0007")
        self.assertEqual(g.como_lista(), [2026, 3, 30, 30, "0007", "#", "#", "K", 0, 0, 0, 0, 3, 1, 2, 2])

    def test_mensuales_por_mes(self):
        filas = calcular_ausencia(self.h, "1X", LUN, d.date(2026, 4, 1), "A",
                                  mensuales={(2026, 3): 5, (2026, 4): 3})
        self.assertEqual([f.jmensuales for f in filas], [5, 3])

    def test_profesor_inexistente(self):
        with self.assertRaises(ValueError):
            calcular_ausencia(self.h, "NOEXISTE", LUN, LUN, "A")

    def test_campos_y_orden(self):
        self.assertEqual(len(CAMPOS_FALTASPR), 16)
        self.assertEqual(len(FilaFaltas.__dataclass_fields__), 16)
        self.assertEqual([c.lower() for c in CAMPOS_FALTASPR], list(FilaFaltas.__dataclass_fields__))


class PruebasSesiones(unittest.TestCase):
    def test_esquema_de_sesiones(self):
        from anexo2.horario import SESION_A_PERIODO as S
        # mañana: 1-2-3, recreo, 4-5-6; tarde: N1-N2-N3, recreo, N4-N5-N6
        self.assertEqual([S[c] for c in ("1", "2", "3", "3R", "4", "5", "6")], [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual([S[c] for c in ("N1", "N2", "N3", "NR", "N4", "N5", "N6")], [11, 12, 13, 14, 15, 16, 17])

    def test_lunes_desde_sesion_4_y_miercoles_hasta_sesion_2(self):
        h = parsear_horario(HORA + "H#M1,2,1,A1,111,,1A,1X,08:15,09:05,,,\nH#M1,2,2,A1,111,,1A,1X,09:10,10:00,,,\n"
                            "H#M1,2,3,A1,111,,1A,1X,10:05,10:55,,,\n")
        # lunes 30/3 desde la sesión 4 (p5 G, p6 DD, p7 R, p9 RDP); martes completo (3 lect.); miércoles 1/4 hasta la 2 (2 lect.)
        marzo, abril = calcular_horas(h, "1X", LUN, d.date(2026, 4, 1), "4", "2")
        tot = marzo.horas + abril.horas
        self.assertEqual((tot.lectivas, tot.reduccion, tot.complementarias), (5, 1, 2))
        self.assertEqual((abril.lectivas, marzo.lectivas), (2, 3))


class PruebasLectura(unittest.TestCase):
    def test_separador_punto_y_coma_y_cp1252(self):
        txt = HORA.replace(",", ";").replace("Tutoria", "Tutoría").encode("cp1252")
        h = parsear_horario(txt)
        self.assertEqual(h.tipos["TUT"], "L")
        self.assertEqual(len(h.horas["1X"]), 11)

    def test_tipo_desconocido(self):
        with self.assertRaises(HorarioError):
            parsear_horario(HORA + "H#M1,2,1,,,NOEXISTE,,1X,08:15,09:05,,,\n")

    def test_clase_invalida(self):
        with self.assertRaises(HorarioError):
            parsear_horario("T#X,Algo,Z,1\n")


class ContrasteConSinteticos(unittest.TestCase):
    """Las ausencias de FALTASPR_SINTETICO.csv se generaron con las mismas reglas: deben salir iguales."""

    def test_filas_sinteticas(self):
        datos = os.path.join(RAIZ, "datos-sinteticos")
        h = cargar_horario(os.path.join(datos, "HORA2026_SINTETICO.txt"))
        cod2nif = {c: n for n, c in cargar_profesores(os.path.join(datos, "PROFESORES_SINTETICO.csv")).items()}
        n = 0
        with open(os.path.join(datos, "FALTASPR_SINTETICO.csv"), encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f, delimiter=";"):
                a = d.date(int(r["Anno"]), int(r["Mes"]), int(r["Diac"]))
                b = d.date(int(r["Anno"]), int(r["Mes"]), int(r["Diaf"]))
                just = int(r["Jlectivas"]) + int(r["Jcomplementarias"]) > 0 or int(r["Jreduccion"]) > 0
                (fila,) = calcular_ausencia(h, cod2nif[r["Profesor"]], a, b, r["Motivo"], r["Sesioninicio"],
                                            r["Sesionfinal"], justificada=just)
                esperado = [int(r[c]) if r[c].lstrip("-").isdigit() and c not in ("Profesor", "Sesioninicio",
                            "Sesionfinal") else r[c] for c in CAMPOS_FALTASPR]
                got = fila.como_lista()
                got[4] = r["Profesor"]
                # la sintética pone la reducción siempre en J*
                tot = lambda l: (l[8] + l[12], l[9] + l[13], l[10] + l[14])  # noqa: E731
                self.assertEqual(tot(got), tot(esperado), r)
                n += 1
        self.assertGreater(n, 50)


if __name__ == "__main__":
    unittest.main()
