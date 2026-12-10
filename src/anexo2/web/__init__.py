"""App Flask: formulario del profesor, subida de justificante y control de roles."""
import os
import secrets
import uuid
from datetime import date
from functools import wraps
from pathlib import Path

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from .. import db, resolucion
from ..horario import cargar_horario
from ..motivos import CASILLAS, LETRAS, MOTIVOS

EXTENSIONES = {"pdf": "application/pdf", "png": "image/png",
               "jpg": "image/jpeg", "jpeg": "image/jpeg"}
MAX_BYTES = 5 * 1024 * 1024
SESIONES = ["#", "1", "2", "3", "4", "5", "6", "7"] + [f"N{i}" for i in range(1, 7)]


def _sembrar_demo(con, clave):
    """Usuarios de demostración (solo APP_ENV=dev, datos inventados)."""
    for usuario, rol, nombre, codigo, nif in [
        ("profe1", "profesor", "Profesora Sintética Uno", "1", "91000001H"),
        ("profe2", "profesor", "Profesor Sintético Dos", "2", "91000002L"),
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
        if g.usuario["rol"] == "director":
            return redirect(url_for("revision"))
        return render_template("panel.html")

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

    # ---- Panel de revisión del director ----
    def horario():
        if "horario" not in app.extensions:
            ruta = app.config.get("HORARIO_PATH") or os.environ.get("HORARIO_PATH")
            app.extensions["horario"] = cargar_horario(ruta) if ruta else None
        return app.extensions["horario"]

    def festivos():
        return {date.fromisoformat(f) for f in app.config.get("FESTIVOS", [])}

    def solicitud_para_revisar(sid):
        s = conexion().execute(
            "SELECT s.*, u.nombre AS profesor_nombre, u.nif AS profesor_nif,"
            " u.codigo_profesor AS profesor_codigo FROM solicitudes s"
            " JOIN usuarios u ON u.id = s.usuario_id WHERE s.id = ?", (sid,)).fetchone()
        if s is None:
            abort(404)
        return s

    def filas_o_error(s, v):
        """(filas, mensaje_de_error). Sin horario o sin profesor el panel sigue funcionando."""
        h = horario()
        if h is None:
            return [], "No hay horario cargado (variable HORARIO_PATH): no se pueden calcular horas."
        try:
            return resolucion.calcular_filas(h, s["profesor_nif"] or "", s["motivo_letra"], v,
                                             profesor=s["profesor_codigo"],
                                             festivos=festivos(),
                                             solicitado=(s["fecha_inicio"], s["fecha_fin"],
                                                         s["sesion_inicio"], s["sesion_fin"])), None
        except ValueError as e:
            return [], f"No se pueden calcular las horas: {e}"

    def valores_de(s, r=None):
        base = r or s
        return {"justificada": bool(r["justificada"]) if r else True,
                "fecha_inicio": date.fromisoformat(base["fecha_inicio"]),
                "fecha_fin": date.fromisoformat(base["fecha_fin"]),
                "sesion_inicio": base["sesion_inicio"], "sesion_fin": base["sesion_fin"],
                "mensuales_j": r["mensuales_j"] if r else 0,
                "mensuales_i": r["mensuales_i"] if r else 0}

    @app.get("/revision")
    @requiere_rol("director")
    def revision():
        estado = request.args.get("estado", "pendiente")
        if estado not in ("pendiente", "resuelta"):
            estado = "pendiente"
        filas = conexion().execute(
            "SELECT s.*, u.nombre AS profesor_nombre,"
            " (SELECT COUNT(*) FROM justificantes j WHERE j.solicitud_id = s.id) AS n_just"
            " FROM solicitudes s JOIN usuarios u ON u.id = s.usuario_id"
            " WHERE s.estado = ? ORDER BY s.fecha_inicio, s.id", (estado,)).fetchall()
        return render_template("panel.html", solicitudes=filas, estado=estado)

    @app.route("/revision/<int:sid>", methods=["GET", "POST"])
    @requiere_rol("director")
    def revisar(sid):
        s = solicitud_para_revisar(sid)
        con = conexion()
        r = con.execute("SELECT * FROM resoluciones WHERE solicitud_id = ?", (sid,)).fetchone()
        errores, form = [], None
        if request.method == "POST":
            form = request.form
            v, errores = resolucion.validar(form, s, SESIONES)
            if not errores:
                _, aviso = filas_o_error(s, v)
                if aviso:
                    errores.append(aviso)
            if not errores and form.get("accion") == "resolver":
                resolucion.guardar(con, sid, g.usuario["id"], v)
                flash("Solicitud resuelta")
                return redirect(url_for("revision"))
        v_sol = valores_de(s)
        v_sol["justificada"] = True
        actual = valores_de(s, r)
        if form is not None:
            actual, _ = resolucion.validar(form, s, SESIONES)
            actual = {k: (actual[k] if actual[k] is not None else v_sol[k]) for k in actual}
        filas_sol, aviso = filas_o_error(s, v_sol)
        filas_res, _ = filas_o_error(s, actual) if r or form else ([], None)
        just = con.execute("SELECT * FROM justificantes WHERE solicitud_id = ?", (sid,)).fetchall()
        return render_template("revisar.html", s=s, r=r, justificantes=just, errores=errores,
                               aviso=aviso, filas_sol=filas_sol, filas_res=filas_res,
                               actual=actual, sesiones=SESIONES, motivos=dict(MOTIVOS),
                               casillas=dict(CASILLAS))

    @app.get("/revision/<int:sid>/justificante/<int:jid>")
    @requiere_rol("director")
    def ver_justificante(sid, jid):
        j = conexion().execute("SELECT * FROM justificantes WHERE id = ? AND solicitud_id = ?",
                               (jid, sid)).fetchone()
        if j is None:
            abort(404)
        resp = send_from_directory(Path(app.config["UPLOAD_DIR"]).resolve(), j["ruta"],
                                   mimetype=j["mime"], as_attachment=False)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Content-Security-Policy"] = "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"
        return resp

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
