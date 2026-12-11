"""
App web de demostración ("Plataforma Académica Demo").

Simula un sistema académico SIN API: la única forma de actualizar la
condición de un estudiante es entrar, buscarlo y editar el formulario.
Todos los datos son ficticios y se generan al iniciar.

Uso:
    python demo_app/app.py            # http://127.0.0.1:5000
Credenciales demo: usuario "demo" / clave "demo123"
"""
from __future__ import annotations

import random
import sqlite3
from functools import wraps
from pathlib import Path

from flask import Flask, g, redirect, render_template, request, session, url_for

DB_PATH = Path(__file__).with_name("demo.db")
CONDICIONES = ["Activo", "Inactivo", "Retirado", "Graduado", "Aplazado"]
PROGRAMAS = [
    "Técnico en Sistemas",
    "Técnico en Contabilidad",
    "Técnico en Diseño Gráfico",
    "Técnico en Talento Humano",
]
NOMBRES = ["Ana", "Luis", "María", "Carlos", "Sofía", "Andrés", "Valentina", "Jorge", "Camila", "Diego"]
APELLIDOS = ["Pérez", "Gómez", "Rodríguez", "Martínez", "López", "Díaz", "Torres", "Ramírez", "Castro", "Vargas"]

app = Flask(__name__)
app.secret_key = "solo-para-demo"


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(n: int = 60, seed: int = 7) -> None:
    """Crea la base con estudiantes ficticios (códigos EST-1001 ... )."""
    rnd = random.Random(seed)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("DROP TABLE IF EXISTS estudiantes")
        con.execute(
            """CREATE TABLE estudiantes (
                   codigo TEXT PRIMARY KEY,
                   nombre TEXT NOT NULL,
                   programa TEXT NOT NULL,
                   condicion TEXT NOT NULL,
                   observacion TEXT DEFAULT ''
               )"""
        )
        for i in range(n):
            con.execute(
                "INSERT INTO estudiantes VALUES (?,?,?,?,?)",
                (
                    f"EST-{1001 + i}",
                    f"{rnd.choice(NOMBRES)} {rnd.choice(APELLIDOS)}",
                    rnd.choice(PROGRAMAS),
                    "Activo",
                    "",
                ),
            )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if request.form.get("usuario") == "demo" and request.form.get("clave") == "demo123":
            session["user"] = "demo"
            return redirect(url_for("buscar"))
        error = "Usuario o clave incorrectos"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/estudiantes", methods=["GET"])
@login_required
def buscar():
    codigo = request.args.get("codigo", "").strip().upper()
    estudiante = None
    no_encontrado = False
    if codigo:
        estudiante = get_db().execute("SELECT * FROM estudiantes WHERE codigo = ?", (codigo,)).fetchone()
        no_encontrado = estudiante is None
    return render_template(
        "buscar.html", codigo=codigo, estudiante=estudiante, no_encontrado=no_encontrado, condiciones=CONDICIONES
    )


@app.route("/estudiantes/<codigo>", methods=["POST"])
@login_required
def actualizar(codigo: str):
    condicion = request.form.get("condicion", "")
    observacion = request.form.get("observacion", "")[:200]
    if condicion not in CONDICIONES:
        return render_template("mensaje.html", ok=False, texto=f"Condición no válida: {condicion}"), 400
    db = get_db()
    cur = db.execute(
        "UPDATE estudiantes SET condicion = ?, observacion = ? WHERE codigo = ?", (condicion, observacion, codigo)
    )
    db.commit()
    if cur.rowcount == 0:
        return render_template("mensaje.html", ok=False, texto=f"Estudiante {codigo} no existe"), 404
    return render_template("mensaje.html", ok=True, texto=f"Estudiante {codigo} actualizado a «{condicion}»")


@app.route("/listado")
@login_required
def listado():
    filas = get_db().execute("SELECT * FROM estudiantes ORDER BY codigo").fetchall()
    return render_template("listado.html", filas=filas)


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
