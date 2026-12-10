import io
import json
import tempfile
import unittest

from pypdf import PdfReader

from anexo2.pdf import campos_solicitud, periodo_texto, rellenar_anexo2
from anexo2.web import crear_app

SOL = {"casilla": 4, "motivo_letra": "J", "observaciones": "Consulta médica",
       "fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-03", "sesion_inicio": "2",
       "sesion_fin": "#", "creada_en": "2026-12-01 08:00:00",
       "datos_personales": json.dumps({
           "apellido1": "Sintética", "nombre": "Uno", "nif": "91000001",
           "provincia": "Valladolid", "tipo": "interino", "centro": "IES Galileo",
           "centro_provincia": "Valladolid"})}


def campos(pdf):
    return {k: v.get("/V") for k, v in PdfReader(io.BytesIO(pdf)).get_fields().items()}


class PdfTest(unittest.TestCase):
    def test_rellena_campos(self):
        f = campos(rellenar_anexo2(SOL, ["volante.pdf"]))
        self.assertEqual(f["solicitante.apellido1"], "Sintética")
        self.assertEqual(f["solicitante.documentoIdentificacion"], "91000001")
        self.assertEqual(f["solicitante.provincia"], "47")  # código de Valladolid
        self.assertEqual(f["centro.provincia"], "Valladolid")
        self.assertEqual(f["Concepto"], "/4")
        self.assertEqual(f["checkTipo"], "/2")
        self.assertIn("[Motivo J]", f["observaciones"])
        self.assertEqual(f["documentos"], "volante.pdf")
        self.assertEqual((f["solicitante.firmaDia"], f["solicitante.firmaMes"],
                          f["solicitante.firmaAnyo"]), ("01", "12", "2026"))

    def test_marca_solo_una_casilla(self):
        r = PdfReader(io.BytesIO(rellenar_anexo2(SOL)))
        marcadas = [a.get_object()["/AS"] for a in r.pages[0]["/Annots"]
                    if a.get_object().get("/Parent") is not None
                    and a.get_object()["/Parent"].get_object().get("/T") == "Concepto"
                    and a.get_object()["/AS"] != "/Off"]
        self.assertEqual(marcadas, ["/4"])

    def test_resolucion_de_direccion_en_blanco(self):
        f = campos(rellenar_anexo2(SOL))
        self.assertFalse(f.get("resolucion"))
        self.assertFalse(f.get("director.nombre"))

    def test_boton_imprimir_oculto(self):
        r = PdfReader(io.BytesIO(rellenar_anexo2(SOL)))
        for a in r.pages[0]["/Annots"]:
            if a.get_object().get("/T") == "Imprimir":
                self.assertEqual(a.get_object()["/F"], 2)

    def test_periodo(self):
        self.assertEqual(periodo_texto("2026-12-01", "2026-12-01"), "El 01/12/2026")
        self.assertEqual(periodo_texto("2026-12-01", "2026-12-01", "2", "4"),
                         "El 01/12/2026 (sesiones 2 a 4)")
        self.assertIn("Del 01/12/2026 al 03/12/2026", periodo_texto("2026-12-01", "2026-12-03"))

    def test_parentesco_solo_en_casilla_1(self):
        s = dict(SOL, casilla=1, datos_personales=json.dumps({"parentesco": "madre"}))
        self.assertEqual(campos_solicitud(s)[0]["parentesco"], "madre")
        self.assertNotIn("parentesco", campos_solicitud(SOL)[0])

    def test_casilla_invalida(self):
        with self.assertRaises(ValueError):
            rellenar_anexo2(dict(SOL, casilla=11))

    def test_acepta_texto_largo_y_tildes(self):
        s = dict(SOL, observaciones="ñandú " * 300)
        self.assertTrue(rellenar_anexo2(s).startswith(b"%PDF"))


class RutaPdfTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = crear_app({"TESTING": True, "DEMO_PASSWORD": "demo-test",
                              "DATABASE_PATH": f"{self.tmp.name}/t.sqlite",
                              "UPLOAD_DIR": f"{self.tmp.name}/up"})

    def tearDown(self):
        self.tmp.cleanup()

    def entrar(self, usuario):
        c = self.app.test_client()
        c.get("/login")
        with c.session_transaction() as s:
            csrf = s["csrf"]
        c.post("/login", data={"usuario": usuario, "clave": "demo-test", "csrf": csrf})
        c.get("/login")  # tras el login se regenera la sesión: leer el token nuevo
        with c.session_transaction() as s:
            return c, s["csrf"]

    def crear(self, c, csrf):
        r = c.post("/solicitudes/nueva", data={
            "casilla": "2", "motivo_letra": "H", "fecha_inicio": "2026-12-01",
            "fecha_fin": "2026-12-01", "csrf": csrf})
        return r.headers["Location"]

    def test_descarga_propia_ajena_y_anonima(self):
        c1, csrf = self.entrar("profe1")
        loc = self.crear(c1, csrf)
        r = c1.get(loc + "/pdf")
        self.assertEqual((r.status_code, r.mimetype), (200, "application/pdf"))
        self.assertEqual(campos(r.data)["Concepto"], "/2")
        c2, _ = self.entrar("profe2")
        self.assertEqual(c2.get(loc + "/pdf").status_code, 404)
        self.assertEqual(self.app.test_client().get(loc + "/pdf").status_code, 302)
        cd, _ = self.entrar("director")
        self.assertEqual(cd.get(loc + "/pdf").status_code, 200)


if __name__ == "__main__":
    unittest.main()
