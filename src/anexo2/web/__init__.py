"""App Flask: formulario del profesor, subida de justificante y control de roles."""
import json
import os
import secrets
import uuid
from datetime import date
from functools import wraps
from pathlib import Path

from flask import (Flask, Response, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from .. import db
from ..pdf import rellenar_anexo2
from ..motivos import CASILLAS, LETRAS, MOTIVOS

EXTENSIONES = {"pdf": "application/pdf", "png": "image/png",
               "jpg": "image/jpeg", "jpeg": "image/jpeg"}
MAX_BYTES = 5 * 1024 * 1024
SESIONES = ["#", "1", "2", "3", "4", "5", "6", "7"] + [f"N{i}" for i in range(1, 7)]


def _sembrar_demo(con, clave):
    """Usuarios de demostración (solo APP_ENV=dev, datos inventados)."""
    for usuario, rol, nombre, codigo, nif in [
        ("profe1", "profesor", "Profesora Sintética Uno", "1", "91000001"),
        ("profe2", "profesor", "Profesor Sintético Dos", "2", "91000002"),
        ("director", "director", "Dirección Sintética", None, None),
        ("jefatura", "jefatura", "Jefatura Sintética", None, None),
    ]:
        con.execute(
            "INSERT OR IGNORE INTO usuarios(usuario, clave_hash, rol, nombre, codigo_profesor, nif)"
            " VALUES (?,?,?,?,?,?)",
            (usuario, generate_password_hash(clave), rol, nombre, codigo, nif))
    con.commit()


def crear_app(config=None):
    app = Flask(__name__)
    entorno = os.environ.get("APP_ENV", "prod")
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        DATABASE_PATH=os.environ.get("DATABASE_PATH", "data/anexo2.sqlite"),
        UPLOAD_DIR=os.environ.get("UPLOAD_DIR", "data/justificantes"),
        MAX_CONTENT_LENGTH=MAX_BYTES + 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if config:
        app.config.update(config)
    if not app.config["SECRET_KEY"]:
        if entorno == "dev" or app.config.get("TESTING"):
            app.config["SECRET_KEY"] = secrets.token_hex(16)
        else:
            raise RuntimeError("Falta la variable de entorno SECRET_KEY")
    Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)

    con = db.conectar(app.config["DATABASE_PATH"])
    db.iniciar(con)
    clave_demo = os.environ.get("DEMO_PASSWORD") or app.config.get("DEMO_PASSWORD")
    if clave_demo and (entorno == "dev" or app.config.get("TESTING")):
        _sembrar_demo(con, clave_demo)
    con.close()

    def conexion():
        if "con" not in g:
            g.con = db.conectar(app.config["DATABASE_PATH"])
        return g.con

    @app.teardown_appcontext
    def cerrar(_):
        con = g.pop("con", None)
        if con is not None:
            con.close()

    @app.before_request
    def cargar_usuario():
        g.usuario = None
        if "uid" in session:
            g.usuario = conexion().execute(
                "SELECT * FROM usuarios WHERE id = ?", (session["uid"],)).fetchone()

    @app.before_request
    def proteger_csrf():
        if request.method == "POST":
            if not session.get("csrf") or request.form.get("csrf") != session["csrf"]:
                abort(400, "Token CSRF no válido")

    @app.context_processor
    def contexto():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        return {"csrf": session["csrf"], "usuario": g.get("usuario")}

    def requiere_rol(*roles):
        def deco(f):
            @wraps(f)
            def envoltura(*a, **k):
                if g.usuario is None:
                    return redirect(url_for("login"))
                if g.usuario["rol"] not in roles:
                    abort(403)
                return f(*a, **k)
            return envoltura
        return deco

    @app.get("/salud")
    def salud():
        return {"estado": "ok"}

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            u = conexion().execute("SELECT * FROM usuarios WHERE usuario = ?",
                                   (request.form.get("usuario", ""),)).fetchone()
            if u and check_password_hash(u["clave_hash"], request.form.get("clave", "")):
                session.clear()
                session["uid"] = u["id"]
                return redirect(url_for("inicio"))
            flash("Usuario o contraseña incorrectos")
        return render_template("login.html")

    @app.post("/salir")
    def salir():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/")
    def inicio():
        if g.usuario is None:
            return redirect(url_for("login"))
        if g.usuario["rol"] == "profesor":
            return redirect(url_for("mis_solicitudes"))
        return render_template("panel.html")  # el panel real lo implementa su pieza

    @app.get("/solicitudes")
    @requiere_rol("profesor")
    def mis_solicitudes():
        filas = conexion().execute(
            "SELECT * FROM solicitudes WHERE usuario_id = ? ORDER BY id DESC",
            (g.usuario["id"],)).fetchall()
        return render_template("mis_solicitudes.html", solicitudes=filas)

    @app.route("/solicitudes/nueva", methods=["GET", "POST"])
    @requiere_rol("profesor")
    def nueva():
        errores, datos = [], request.form
        if request.method == "POST":
            errores = validar_solicitud(datos)
            if not errores:
                cur = conexion().execute(
                    "INSERT INTO solicitudes(usuario_id, casilla, motivo_letra, observaciones,"
                    " fecha_inicio, fecha_fin, sesion_inicio, sesion_fin) VALUES (?,?,?,?,?,?,?,?)",
                    (g.usuario["id"], int(datos["casilla"]), datos["motivo_letra"],
                     datos.get("observaciones", "").strip(), datos["fecha_inicio"],
                     datos["fecha_fin"], datos.get("sesion_inicio", "#"),
                     datos.get("sesion_fin", "#")))
                conexion().commit()
                flash("Solicitud enviada")
                return redirect(url_for("detalle", sid=cur.lastrowid))
        return render_template("nueva.html", errores=errores, datos=datos, casillas=CASILLAS,
                               motivos=MOTIVOS, sesiones=SESIONES)

    def solicitud_propia(sid):
        s = conexion().execute("SELECT * FROM solicitudes WHERE id = ?", (sid,)).fetchone()
        if s is None or s["usuario_id"] != g.usuario["id"]:
            abort(404)  # no revela si existe la de otro profesor
        return s

    @app.route("/solicitudes/<int:sid>", methods=["GET", "POST"])
    @requiere_rol("profesor")
    def detalle(sid):
        s = solicitud_propia(sid)
        if request.method == "POST":
            f = request.files.get("justificante")
            error = validar_adjunto(f)
            if error:
                flash(error)
            else:
                nombre = f"{uuid.uuid4().hex}.{f.filename.rsplit('.', 1)[1].lower()}"
                ruta = Path(app.config["UPLOAD_DIR"]) / nombre
                f.save(ruta)
                conexion().execute(
                    "INSERT INTO justificantes(solicitud_id, nombre_fichero, mime, bytes, ruta)"
                    " VALUES (?,?,?,?,?)",
                    (sid, os.path.basename(f.filename), EXTENSIONES[ruta.suffix[1:]],
                     ruta.stat().st_size, nombre))
                conexion().commit()
                flash("Justificante subido")
            return redirect(url_for("detalle", sid=sid))
        just = conexion().execute("SELECT * FROM justificantes WHERE solicitud_id = ?",
                                  (sid,)).fetchall()
        return render_template("detalle.html", s=s, justificantes=just)

    @app.get("/solicitudes/<int:sid>/pdf")
    def anexo_pdf(sid):
        """PDF del Anexo II rellenado: el profesor, solo el suyo; dirección y jefatura, cualquiera."""
        if g.usuario is None:
            return redirect(url_for("login"))
        s = conexion().execute("SELECT * FROM solicitudes WHERE id = ?", (sid,)).fetchone()
        if s is None or (g.usuario["rol"] == "profesor" and s["usuario_id"] != g.usuario["id"]):
            abort(404)
        prof = conexion().execute("SELECT * FROM usuarios WHERE id = ?",
                                  (s["usuario_id"],)).fetchone()
        d = dict(s)
        datos = json.loads(d["datos_personales"] or "{}")
        datos.setdefault("nombre", prof["nombre"])
        datos.setdefault("nif", prof["nif"] or "")
        d["datos_personales"] = datos
        nombres = [r["nombre_fichero"] for r in conexion().execute(
            "SELECT nombre_fichero FROM justificantes WHERE solicitud_id = ?", (sid,))]
        pdf = rellenar_anexo2(d, nombres)
        return Response(pdf, mimetype="application/pdf", headers={
            "Content-Disposition": f'inline; filename="anexo-ii-{sid}.pdf"'})

    return app


def validar_solicitud(d):
    e = []
    try:
        ini, fin = date.fromisoformat(d.get("fecha_inicio", "")), date.fromisoformat(d.get("fecha_fin", ""))
        if fin < ini:
            e.append("La fecha de fin no puede ser anterior a la de inicio")
    except ValueError:
        e.append("Fechas no válidas")
    if not d.get("casilla", "").isdigit() or not 1 <= int(d["casilla"]) <= 10:
        e.append("Elige una casilla del Anexo II")
    if d.get("motivo_letra") not in LETRAS:
        e.append("Elige la categoría del motivo")
    for campo in ("sesion_inicio", "sesion_fin"):
        if d.get(campo, "#") not in SESIONES:
            e.append("Sesión no válida")
    if len(d.get("observaciones", "")) > 2000:
        e.append("Observaciones demasiado largas (máx. 2000)")
    return e


def validar_adjunto(f):
    if f is None or not f.filename:
        return "Selecciona un fichero"
    ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
    if ext not in EXTENSIONES:
        return "Tipo no permitido (PDF, PNG o JPG)"
    f.stream.seek(0, 2)
    tam = f.stream.tell()
    f.stream.seek(0)
    if tam == 0:
        return "El fichero está vacío"
    if tam > MAX_BYTES:
        return "El fichero supera 5 MB"
    return None
