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

    def test_filas_faltaspr(self):
        from datetime import date
        from anexo2 import cargar_horario, resolucion
        h = cargar_horario(HORARIO)
        v = {"justificada": False, "fecha_inicio": date(2026, 12, 1), "fecha_fin": date(2026, 12, 1),
             "sesion_inicio": "#", "sesion_fin": "#", "mensuales_j": 0, "mensuales_i": 2}
        filas = resolucion.calcular_filas(h, "91000001H", "J", v, profesor="0001")
        self.assertEqual(len(filas), 1)
        f = filas[0]
        self.assertEqual((f.jlectivas, f.jreduccion, f.jcomplementarias), (0, 0, 0))
        self.assertEqual(f.imensuales, 2)
        self.assertGreater(f.ilectivas + f.ireduccion + f.icomplementarias, 0)

    def test_sin_horario_no_rompe(self):
        self.app.extensions["horario"] = None
        sid = self.solicitud()
        d, _ = self.entrar("director")
        r = d.get(f"/revision/{sid}")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"No hay horario", r.data)
