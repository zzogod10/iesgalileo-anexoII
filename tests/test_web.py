import io
import tempfile
import unittest

from anexo2.web import crear_app


class WebTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = crear_app({"TESTING": True, "DEMO_PASSWORD": "demo-test",
                              "DATABASE_PATH": f"{self.tmp.name}/t.sqlite",
                              "UPLOAD_DIR": f"{self.tmp.name}/up"})
        self.c = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def csrf(self, c):
        c.get("/login")
        with c.session_transaction() as s:
            return s["csrf"]

    def entrar(self, usuario, c=None):
        c = c or self.app.test_client()
        r = c.post("/login", data={"usuario": usuario, "clave": "demo-test", "csrf": self.csrf(c)})
        self.assertEqual(r.status_code, 302)
        return c

    def nueva(self, c, **extra):
        d = {"casilla": "1", "motivo_letra": "J", "fecha_inicio": "2026-12-01",
             "fecha_fin": "2026-12-02", "csrf": self.csrf(c)}
        d.update(extra)
        return c.post("/solicitudes/nueva", data=d)

    def test_requiere_login(self):
        self.assertEqual(self.c.get("/solicitudes").status_code, 302)

    def test_crear_y_ver_solicitud(self):
        c = self.entrar("profe1")
        r = self.nueva(c)
        self.assertEqual(r.status_code, 302)
        self.assertIn(b"2026-12-01", c.get(r.headers["Location"]).data)

    def test_fechas_invertidas_rechazadas(self):
        c = self.entrar("profe1")
        r = self.nueva(c, fecha_inicio="2026-12-05", fecha_fin="2026-12-01")
        self.assertEqual(r.status_code, 200)
        self.assertIn("anterior".encode(), r.data)

    def test_profesor_no_ve_solicitud_ajena(self):
        c1 = self.entrar("profe1")
        loc = self.nueva(c1).headers["Location"]
        c2 = self.entrar("profe2")
        self.assertEqual(c2.get(loc).status_code, 404)

    def test_director_no_entra_al_formulario(self):
        c = self.entrar("director")
        self.assertEqual(c.get("/solicitudes/nueva").status_code, 403)

    def test_sin_csrf_rechazado(self):
        c = self.entrar("profe1")
        self.assertEqual(c.post("/solicitudes/nueva", data={}).status_code, 400)

    def test_adjunto_valido_y_no_valido(self):
        c = self.entrar("profe1")
        loc = self.nueva(c).headers["Location"]
        tok = self.csrf(c)
        ok = c.post(loc, data={"csrf": tok, "justificante": (io.BytesIO(b"%PDF-1.4 x"), "j.pdf")},
                    content_type="multipart/form-data", follow_redirects=True)
        self.assertIn(b"j.pdf", ok.data)
        mal = c.post(loc, data={"csrf": tok, "justificante": (io.BytesIO(b"x"), "j.exe")},
                     content_type="multipart/form-data", follow_redirects=True)
        self.assertIn("Tipo no permitido".encode(), mal.data)

    def test_adjunto_con_extension_falsa_rechazado(self):
        c = self.entrar("profe1")
        loc = self.nueva(c).headers["Location"]
        r = c.post(loc, data={"csrf": self.csrf(c), "justificante": (io.BytesIO(b"MZ\x90 no es pdf"), "falso.pdf")},
                   content_type="multipart/form-data", follow_redirects=True)
        self.assertIn("no corresponde".encode(), r.data)
        self.assertNotIn(b"falso.pdf", c.get(loc).data)

    def test_cabeceras_de_seguridad(self):
        r = self.c.get("/login")
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("frame-ancestors", r.headers["Content-Security-Policy"])

    def test_estilos_compatibles_con_la_csp(self):
        # La CSP es default-src 'self': nada de <style> en línea; el CSS va en /static
        html = self.c.get("/login").data.decode()
        self.assertNotIn("<style", html)
        self.assertEqual(self.c.get("/static/estilo.css").status_code, 200)

    def test_fichero_enorme_413_con_mensaje(self):
        c = self.entrar("profe1")
        loc = self.nueva(c).headers["Location"]
        grande = io.BytesIO(b"%PDF-" + b"0" * (6 * 1024 * 1024))
        r = c.post(loc, data={"csrf": self.csrf(c), "justificante": (grande, "g.pdf")},
                   content_type="multipart/form-data")
        self.assertEqual(r.status_code, 413)

    def test_sin_secret_key_en_produccion_no_arranca(self):
        import os
        previo = os.environ.pop("SECRET_KEY", None)
        os.environ["APP_ENV"] = "prod"
        try:
            with self.assertRaises(RuntimeError):
                crear_app({"DATABASE_PATH": f"{self.tmp.name}/p.sqlite", "UPLOAD_DIR": f"{self.tmp.name}/pu"})
        finally:
            os.environ.pop("APP_ENV", None)
            if previo:
                os.environ["SECRET_KEY"] = previo


if __name__ == "__main__":
    unittest.main()
