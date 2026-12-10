import tempfile
import unittest
from pathlib import Path

from anexo2.web import crear_app

RAIZ = Path(__file__).resolve().parent.parent
HORARIO = RAIZ / "datos-sinteticos" / "HORA2026_SINTETICO.txt"


class RevisionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = crear_app({"TESTING": True, "DEMO_PASSWORD": "demo-test",
                              "DATABASE_PATH": f"{self.tmp.name}/t.sqlite",
                              "UPLOAD_DIR": f"{self.tmp.name}/up", "HORARIO_PATH": str(HORARIO)})

    def tearDown(self):
        self.tmp.cleanup()

    def entrar(self, usuario):
        c = self.app.test_client()
        c.get("/login")
        with c.session_transaction() as s:
            tok = s["csrf"]
        c.post("/login", data={"usuario": usuario, "clave": "demo-test", "csrf": tok})
        c.get("/login")  # el login renueva la sesión: se lee el token nuevo
        with c.session_transaction() as s:
            tok = s["csrf"]
        return c, tok

    def solicitud(self, **extra):
        c, tok = self.entrar("profe1")
        d = {"casilla": "1", "motivo_letra": "J", "fecha_inicio": "2026-12-01",
             "fecha_fin": "2026-12-03", "csrf": tok}
        d.update(extra)
        r = c.post("/solicitudes/nueva", data=d)
        return int(r.headers["Location"].rsplit("/", 1)[1])

    def subir(self, sid, nombre="j.pdf", datos=b"%PDF-1.4 sintetico"):
        import io
        c, tok = self.entrar("profe1")
        c.post(f"/solicitudes/{sid}", data={"csrf": tok, "justificante": (io.BytesIO(datos), nombre)},
               content_type="multipart/form-data")

    def test_roles(self):
        sid = self.solicitud()
        self.assertEqual(self.entrar("profe1")[0].get("/revision").status_code, 403)
        self.assertEqual(self.entrar("profe1")[0].get(f"/revision/{sid}").status_code, 403)
        self.assertEqual(self.app.test_client().get("/revision").status_code, 302)
        d, _ = self.entrar("director")
        self.assertEqual(d.get("/").status_code, 302)
        self.assertIn(b"Profesora", d.get("/revision").data)

    def test_ver_justificante_junto_a_solicitud(self):
        sid = self.solicitud()
        self.subir(sid)
        d, _ = self.entrar("director")
        pag = d.get(f"/revision/{sid}")
        self.assertIn(b"2026-12-01", pag.data)
        self.assertIn(b"j.pdf", pag.data)
        r = d.get(f"/revision/{sid}/justificante/1")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(d.get(f"/revision/{sid}/justificante/99").status_code, 404)
        # el profesor no puede usar esta ruta
        self.assertEqual(self.entrar("profe2")[0].get(f"/revision/{sid}/justificante/1").status_code, 403)

    def test_resolver_justificada_ajustando_franja(self):
        sid = self.solicitud()
        d, tok = self.entrar("director")
        data = {"csrf": tok, "justificada": "1", "fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-01",
                "sesion_inicio": "2", "sesion_fin": "4", "mensuales_j": "0", "mensuales_i": "0"}
        previa = d.post(f"/revision/{sid}", data={**data, "accion": "previa"})
        self.assertEqual(previa.status_code, 200)
        r = d.post(f"/revision/{sid}", data={**data, "accion": "resolver"})
        self.assertEqual(r.status_code, 302)
        from anexo2 import db
        c = db.conectar(self.app.config["DATABASE_PATH"])
        res = c.execute("SELECT * FROM resoluciones").fetchall()
        self.assertEqual(len(res), 1)
        self.assertEqual((res[0]["fecha_fin"], res[0]["sesion_inicio"], res[0]["sesion_fin"]),
                         ("2026-12-01", "2", "4"))
        self.assertEqual(c.execute("SELECT estado FROM solicitudes").fetchone()[0], "resuelta")

    def test_previa_no_guarda(self):
        sid = self.solicitud()
        d, tok = self.entrar("director")
        d.post(f"/revision/{sid}", data={"csrf": tok, "justificada": "0", "accion": "previa"})
        from anexo2 import db
        c = db.conectar(self.app.config["DATABASE_PATH"])
        self.assertEqual(c.execute("SELECT COUNT(*) FROM resoluciones").fetchone()[0], 0)

    def test_rechaza_datos_invalidos(self):
        sid = self.solicitud()
        d, tok = self.entrar("director")
        r = d.post(f"/revision/{sid}", data={"csrf": tok, "accion": "resolver", "justificada": "1",
                                             "fecha_inicio": "2026-12-05", "fecha_fin": "2026-12-01"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("anterior".encode(), r.data)
        r = d.post(f"/revision/{sid}", data={"csrf": tok, "accion": "resolver", "mensuales_j": "x"})
        self.assertIn("justificada".encode(), r.data)

    # Horario sintético, profesor 91000001H, calculado a mano del fichero (L = lectivas, C = complementarias):
    #   mar 1/12: AMP(C) + 2 módulos        -> 2 L, 1 C
    #   mié 2/12: G(C) + 3 módulos          -> 3 L, 1 C
    #   jue 3/12: 2 RDP(C) + 1 módulo       -> 1 L, 2 C
    # Solicitado 1-3/12 = 6 L, 4 C.
    SOL = ("2026-12-01", "2026-12-03", "#", "#")

    def valores(self, justificada, ini, fin, s1="#", s2="#", mj=0, mi=0):
        from datetime import date
        return {"justificada": justificada, "fecha_inicio": date.fromisoformat(ini),
                "fecha_fin": date.fromisoformat(fin), "sesion_inicio": s1, "sesion_fin": s2,
                "mensuales_j": mj, "mensuales_i": mi}

    def filas(self, v):
        from anexo2 import cargar_horario, resolucion
        return resolucion.calcular_filas(cargar_horario(HORARIO), "91000001H", "J", v, profesor="1",
                                         solicitado=self.SOL)

    def test_3_dias_1_justificado(self):
        (f,) = self.filas(self.valores(True, "2026-12-02", "2026-12-02"))
        self.assertEqual((f.diac, f.diaf, f.sesioninicio, f.sesionfinal), (1, 3, "#", "#"))  # PK = lo pedido
        self.assertEqual((f.jlectivas, f.jreduccion, f.jcomplementarias), (3, 0, 1))
        self.assertEqual((f.ilectivas, f.ireduccion, f.icomplementarias), (3, 0, 3))

    def test_todo_justificado(self):
        (f,) = self.filas(self.valores(True, "2026-12-01", "2026-12-03"))
        self.assertEqual((f.jlectivas, f.jcomplementarias, f.ilectivas, f.icomplementarias), (6, 4, 0, 0))

    def test_nada_justificado(self):
        (f,) = self.filas(self.valores(False, "2026-12-02", "2026-12-02", mi=2))
        self.assertEqual((f.jlectivas, f.jreduccion, f.jcomplementarias), (0, 0, 0))
        self.assertEqual((f.ilectivas, f.ireduccion, f.icomplementarias, f.imensuales), (6, 0, 4, 2))

    def test_justificado_fuera_de_lo_solicitado(self):
        from anexo2 import resolucion
        with self.assertRaises(resolucion.ResolucionError):
            self.filas(self.valores(True, "2026-12-02", "2026-12-04"))

    def test_vista_muestra_j_e_i_antes_de_confirmar(self):
        sid = self.solicitud(fecha_fin="2026-12-03")
        d, tok = self.entrar("director")
        r = d.post(f"/revision/{sid}", data={"csrf": tok, "accion": "previa", "justificada": "1",
                                             "fecha_inicio": "2026-12-02", "fecha_fin": "2026-12-02"})
        self.assertIn("3/0/1/0".encode(), r.data)   # J
        self.assertIn("3/0/3/0".encode(), r.data)   # I

    def test_sin_horario_no_rompe(self):
        self.app.extensions["horario"] = None
        sid = self.solicitud()
        d, _ = self.entrar("director")
        r = d.get(f"/revision/{sid}")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"No hay horario", r.data)
