from __future__ import annotations

import os
from datetime import datetime
from functools import wraps

import pyodbc
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "clave-local-desarrollo")


def get_connection():
    driver = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")
    server = os.getenv("DB_SERVER", "18.226.60.160,1433")
    database = os.getenv("DB_DATABASE", "inventario_db")
    uid = os.getenv("DB_UID", "sa")
    pwd = os.getenv("DB_PWD", "Galoalcivar@")
    trust = os.getenv("DB_TRUST_CERTIFICATE", "yes")

    connection_string = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"UID={uid};"
        f"PWD={pwd};"
        f"TrustServerCertificate={trust};"
    )
    return pyodbc.connect(connection_string, timeout=8)


def execute_query(query: str, params: tuple = (), fetchone: bool = False, fetchall: bool = False):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        result = None
        if fetchone:
            result = cursor.fetchone()
        elif fetchall:
            result = cursor.fetchall()
        conn.commit()
        return result
    finally:
        conn.close()


def row_to_dict(row):
    if row is None:
        return None
    return {column[0]: value for column, value in zip(row.cursor_description, row)}


def rows_to_dicts(rows):
    return [row_to_dict(row) for row in rows]


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        IF OBJECT_ID('usuarios', 'U') IS NULL
        CREATE TABLE usuarios (
            id INT IDENTITY(1,1) PRIMARY KEY,
            nombre NVARCHAR(100) NOT NULL,
            usuario NVARCHAR(50) NOT NULL UNIQUE,
            password_hash NVARCHAR(255) NOT NULL,
            rol NVARCHAR(30) NOT NULL DEFAULT 'Administrador',
            creado_en DATETIME NOT NULL DEFAULT GETDATE()
        );
        """
    )

    cursor.execute(
        """
        IF OBJECT_ID('autos', 'U') IS NULL
        CREATE TABLE autos (
            id INT IDENTITY(1,1) PRIMARY KEY,
            placa NVARCHAR(20) NOT NULL UNIQUE,
            marca NVARCHAR(80) NOT NULL,
            modelo NVARCHAR(80) NOT NULL,
            anio INT NOT NULL,
            color NVARCHAR(50) NOT NULL,
            tipo NVARCHAR(50) NOT NULL,
            precio_dia DECIMAL(10,2) NOT NULL,
            estado NVARCHAR(30) NOT NULL DEFAULT 'Disponible',
            kilometraje INT NOT NULL DEFAULT 0,
            descripcion NVARCHAR(500) NULL,
            creado_en DATETIME NOT NULL DEFAULT GETDATE()
        );
        """
    )

    cursor.execute(
        """
        IF OBJECT_ID('clientes', 'U') IS NULL
        CREATE TABLE clientes (
            id INT IDENTITY(1,1) PRIMARY KEY,
            cedula NVARCHAR(20) NOT NULL UNIQUE,
            nombres NVARCHAR(120) NOT NULL,
            telefono NVARCHAR(30) NOT NULL,
            correo NVARCHAR(120) NULL,
            direccion NVARCHAR(200) NULL,
            creado_en DATETIME NOT NULL DEFAULT GETDATE()
        );
        """
    )

    cursor.execute(
        """
        IF OBJECT_ID('alquileres', 'U') IS NULL
        CREATE TABLE alquileres (
            id INT IDENTITY(1,1) PRIMARY KEY,
            auto_id INT NOT NULL,
            cliente_id INT NOT NULL,
            fecha_inicio DATE NOT NULL,
            fecha_fin DATE NOT NULL,
            total DECIMAL(10,2) NOT NULL,
            estado NVARCHAR(30) NOT NULL DEFAULT 'Activo',
            observacion NVARCHAR(500) NULL,
            creado_en DATETIME NOT NULL DEFAULT GETDATE(),
            CONSTRAINT FK_alquileres_autos FOREIGN KEY (auto_id) REFERENCES autos(id),
            CONSTRAINT FK_alquileres_clientes FOREIGN KEY (cliente_id) REFERENCES clientes(id)
        );
        """
    )

    default_hash = generate_password_hash("admin123")
    cursor.execute(
        """
        IF NOT EXISTS (SELECT 1 FROM usuarios WHERE usuario = ?)
        INSERT INTO usuarios (nombre, usuario, password_hash, rol)
        VALUES (?, ?, ?, ?);
        """,
        ("admin", "Administrador", "admin", default_hash, "Administrador"),
    )

    conn.commit()
    conn.close()


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("usuario_id"):
            flash("Primero inicia sesión para acceder al sistema.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


@app.route("/", methods=["GET", "POST"])
def login():
    if session.get("usuario_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        password = request.form.get("password", "").strip()

        try:
            row = execute_query(
                "SELECT id, nombre, usuario, password_hash, rol FROM usuarios WHERE usuario = ?",
                (usuario,),
                fetchone=True,
            )
        except Exception as exc:
            flash(f"Error de conexión con SQL Server: {exc}", "danger")
            return render_template("login.html")

        user = row_to_dict(row)
        if user and check_password_hash(user["password_hash"], password):
            session["usuario_id"] = user["id"]
            session["nombre"] = user["nombre"]
            session["rol"] = user["rol"]
            flash("Inicio de sesión correcto.", "success")
            return redirect(url_for("dashboard"))

        flash("Usuario o contraseña incorrectos.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    try:
        total_autos = execute_query("SELECT COUNT(*) AS total FROM autos", fetchone=True)[0]
        disponibles = execute_query("SELECT COUNT(*) AS total FROM autos WHERE estado = 'Disponible'", fetchone=True)[0]
        alquilados = execute_query("SELECT COUNT(*) AS total FROM autos WHERE estado = 'Alquilado'", fetchone=True)[0]
        mantenimiento = execute_query("SELECT COUNT(*) AS total FROM autos WHERE estado = 'Mantenimiento'", fetchone=True)[0]
        ultimos = rows_to_dicts(execute_query("SELECT TOP 6 * FROM autos ORDER BY id DESC", fetchall=True))
    except Exception as exc:
        flash(f"No se pudo cargar el panel: {exc}", "danger")
        total_autos = disponibles = alquilados = mantenimiento = 0
        ultimos = []

    return render_template(
        "dashboard.html",
        total_autos=total_autos,
        disponibles=disponibles,
        alquilados=alquilados,
        mantenimiento=mantenimiento,
        ultimos=ultimos,
    )


@app.route("/autos")
@login_required
def autos():
    buscar = request.args.get("buscar", "").strip()
    try:
        if buscar:
            like = f"%{buscar}%"
            rows = execute_query(
                """
                SELECT * FROM autos
                WHERE placa LIKE ? OR marca LIKE ? OR modelo LIKE ? OR estado LIKE ? OR tipo LIKE ?
                ORDER BY id DESC
                """,
                (like, like, like, like, like),
                fetchall=True,
            )
        else:
            rows = execute_query("SELECT * FROM autos ORDER BY id DESC", fetchall=True)
        autos_lista = rows_to_dicts(rows)
    except Exception as exc:
        flash(f"Error al consultar autos: {exc}", "danger")
        autos_lista = []
    return render_template("autos.html", autos=autos_lista, buscar=buscar)


@app.route("/autos/nuevo", methods=["GET", "POST"])
@login_required
def nuevo_auto():
    if request.method == "POST":
        placa = request.form.get("placa", "").upper().strip()
        marca = request.form.get("marca", "").strip()
        modelo = request.form.get("modelo", "").strip()
        anio = request.form.get("anio", "").strip()
        color = request.form.get("color", "").strip()
        tipo = request.form.get("tipo", "").strip()
        precio_dia = request.form.get("precio_dia", "").strip()
        estado = request.form.get("estado", "Disponible").strip()
        kilometraje = request.form.get("kilometraje", "0").strip()
        descripcion = request.form.get("descripcion", "").strip()

        if not all([placa, marca, modelo, anio, color, tipo, precio_dia, estado]):
            flash("Completa todos los campos obligatorios.", "warning")
            return render_template("auto_form.html", auto=None, accion="Nuevo")

        try:
            execute_query(
                """
                INSERT INTO autos (placa, marca, modelo, anio, color, tipo, precio_dia, estado, kilometraje, descripcion)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (placa, marca, modelo, int(anio), color, tipo, float(precio_dia), estado, int(kilometraje or 0), descripcion),
            )
            flash("Auto registrado correctamente en SQL Server.", "success")
            return redirect(url_for("autos"))
        except Exception as exc:
            flash(f"No se pudo guardar el auto. Verifica la placa o la conexión. Detalle: {exc}", "danger")

    return render_template("auto_form.html", auto=None, accion="Nuevo")


@app.route("/autos/<int:auto_id>/editar", methods=["GET", "POST"])
@login_required
def editar_auto(auto_id: int):
    row = execute_query("SELECT * FROM autos WHERE id = ?", (auto_id,), fetchone=True)
    auto = row_to_dict(row)
    if not auto:
        flash("Auto no encontrado.", "warning")
        return redirect(url_for("autos"))

    if request.method == "POST":
        placa = request.form.get("placa", "").upper().strip()
        marca = request.form.get("marca", "").strip()
        modelo = request.form.get("modelo", "").strip()
        anio = request.form.get("anio", "").strip()
        color = request.form.get("color", "").strip()
        tipo = request.form.get("tipo", "").strip()
        precio_dia = request.form.get("precio_dia", "").strip()
        estado = request.form.get("estado", "Disponible").strip()
        kilometraje = request.form.get("kilometraje", "0").strip()
        descripcion = request.form.get("descripcion", "").strip()

        try:
            execute_query(
                """
                UPDATE autos
                SET placa = ?, marca = ?, modelo = ?, anio = ?, color = ?, tipo = ?, precio_dia = ?, estado = ?, kilometraje = ?, descripcion = ?
                WHERE id = ?
                """,
                (placa, marca, modelo, int(anio), color, tipo, float(precio_dia), estado, int(kilometraje or 0), descripcion, auto_id),
            )
            flash("Auto actualizado correctamente en SQL Server.", "success")
            return redirect(url_for("autos"))
        except Exception as exc:
            flash(f"No se pudo actualizar el auto: {exc}", "danger")

    return render_template("auto_form.html", auto=auto, accion="Editar")


@app.route("/autos/<int:auto_id>/eliminar", methods=["POST"])
@login_required
def eliminar_auto(auto_id: int):
    try:
        execute_query("DELETE FROM autos WHERE id = ?", (auto_id,))
        flash("Auto eliminado correctamente de SQL Server.", "success")
    except Exception as exc:
        flash(f"No se pudo eliminar. Puede estar relacionado con un alquiler. Detalle: {exc}", "danger")
    return redirect(url_for("autos"))


@app.route("/clientes", methods=["GET", "POST"])
@login_required
def clientes():
    if request.method == "POST":
        cedula = request.form.get("cedula", "").strip()
        nombres = request.form.get("nombres", "").strip()
        telefono = request.form.get("telefono", "").strip()
        correo = request.form.get("correo", "").strip()
        direccion = request.form.get("direccion", "").strip()
        try:
            execute_query(
                "INSERT INTO clientes (cedula, nombres, telefono, correo, direccion) VALUES (?, ?, ?, ?, ?)",
                (cedula, nombres, telefono, correo, direccion),
            )
            flash("Cliente registrado correctamente.", "success")
            return redirect(url_for("clientes"))
        except Exception as exc:
            flash(f"No se pudo guardar el cliente: {exc}", "danger")

    try:
        lista = rows_to_dicts(execute_query("SELECT * FROM clientes ORDER BY id DESC", fetchall=True))
    except Exception as exc:
        flash(f"Error al consultar clientes: {exc}", "danger")
        lista = []
    return render_template("clientes.html", clientes=lista)


@app.route("/alquileres", methods=["GET", "POST"])
@login_required
def alquileres():
    if request.method == "POST":
        auto_id = int(request.form.get("auto_id"))
        cliente_id = int(request.form.get("cliente_id"))
        fecha_inicio = request.form.get("fecha_inicio")
        fecha_fin = request.form.get("fecha_fin")
        observacion = request.form.get("observacion", "").strip()

        try:
            auto = row_to_dict(execute_query("SELECT precio_dia FROM autos WHERE id = ?", (auto_id,), fetchone=True))
            inicio = datetime.strptime(fecha_inicio, "%Y-%m-%d").date()
            fin = datetime.strptime(fecha_fin, "%Y-%m-%d").date()
            dias = max((fin - inicio).days, 1)
            total = float(auto["precio_dia"]) * dias

            execute_query(
                """
                INSERT INTO alquileres (auto_id, cliente_id, fecha_inicio, fecha_fin, total, estado, observacion)
                VALUES (?, ?, ?, ?, ?, 'Activo', ?)
                """,
                (auto_id, cliente_id, fecha_inicio, fecha_fin, total, observacion),
            )
            execute_query("UPDATE autos SET estado = 'Alquilado' WHERE id = ?", (auto_id,))
            flash("Alquiler registrado correctamente y auto marcado como Alquilado.", "success")
            return redirect(url_for("alquileres"))
        except Exception as exc:
            flash(f"No se pudo registrar el alquiler: {exc}", "danger")

    try:
        autos_disponibles = rows_to_dicts(execute_query("SELECT id, placa, marca, modelo, precio_dia FROM autos WHERE estado = 'Disponible' ORDER BY marca", fetchall=True))
        clientes_lista = rows_to_dicts(execute_query("SELECT id, cedula, nombres FROM clientes ORDER BY nombres", fetchall=True))
        alquileres_lista = rows_to_dicts(execute_query(
            """
            SELECT a.id, au.placa, au.marca, au.modelo, c.nombres, a.fecha_inicio, a.fecha_fin, a.total, a.estado
            FROM alquileres a
            INNER JOIN autos au ON a.auto_id = au.id
            INNER JOIN clientes c ON a.cliente_id = c.id
            ORDER BY a.id DESC
            """,
            fetchall=True,
        ))
    except Exception as exc:
        flash(f"Error al consultar alquileres: {exc}", "danger")
        autos_disponibles, clientes_lista, alquileres_lista = [], [], []

    return render_template("alquileres.html", autos=autos_disponibles, clientes=clientes_lista, alquileres=alquileres_lista)


if __name__ == "__main__":
    try:
        init_db()
    except Exception as exc:
        print("No se pudo inicializar la base de datos:", exc)
    app.run(debug=True, host="127.0.0.1", port=5000)
