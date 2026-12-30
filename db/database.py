import sqlite3
import os
import sys
import shutil
from datetime import datetime, date
from dateutil.relativedelta import relativedelta

# Al correr como .exe (PyInstaller) __file__ apunta al temp de extracción;
# sys.executable apunta al .exe real. Desde fuente, usamos abspath normal.
if getattr(sys, "frozen", False):
    _BASE = os.path.dirname(sys.executable)
else:
    _BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DB_PATH    = os.path.join(_BASE, "gym.db")
BACKUP_DIR = "C:/backup_gym"

MAX_DIAS_ADELANTO = 60  # cuánto se puede adelantar la fecha de un pago


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS planes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            precio REAL NOT NULL,
            activo INTEGER DEFAULT 1
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS socios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dni TEXT NOT NULL UNIQUE,
            nombre TEXT NOT NULL,
            apellido TEXT NOT NULL,
            celular TEXT NOT NULL,
            plan_id INTEGER,
            fecha_nacimiento TEXT,
            email TEXT,
            observaciones TEXT,
            activo INTEGER DEFAULT 1,
            fecha_alta TEXT NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES planes(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS pagos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            socio_id INTEGER NOT NULL,
            fecha_pago TEXT NOT NULL,
            fecha_vencimiento TEXT NOT NULL,
            meses INTEGER DEFAULT 1,
            FOREIGN KEY (socio_id) REFERENCES socios(id)
        )
    """)

    # Columnas agregadas después (las bases viejas no se recrean)
    try:
        # 1 = la nota del socio se muestra en la pantalla del DNI
        c.execute("ALTER TABLE socios ADD COLUMN nota_visible INTEGER DEFAULT 1")
    except sqlite3.OperationalError:
        pass  # ya existe

    # Planes por defecto si no hay ninguno
    c.execute("SELECT COUNT(*) FROM planes")
    if c.fetchone()[0] == 0:
        planes_default = [
            ("Gym", 0),
            ("Gym + 1 clase Pilates", 0),
            ("Gym + 2 clases Pilates", 0),
            ("Gym + 3 clases Pilates", 0),
        ]
        c.executemany("INSERT INTO planes (nombre, precio) VALUES (?, ?)", planes_default)

    conn.commit()
    conn.close()


def calcular_vencimiento(fecha_pago_str, meses=1):
    """Calcula la fecha de vencimiento sumando meses exactos a la fecha de pago."""
    fecha_pago = datetime.strptime(fecha_pago_str, "%Y-%m-%d").date()
    vencimiento = fecha_pago + relativedelta(months=meses)
    return vencimiento.strftime("%Y-%m-%d")


# ─── SOCIOS ────────────────────────────────────────────────────────────────────

def alta_socio(dni, nombre, apellido, celular, plan_id,
               fecha_nacimiento=None, email=None, observaciones=None):
    conn = get_conn()
    try:
        conn.execute("""
            INSERT INTO socios (dni, nombre, apellido, celular, plan_id,
                fecha_nacimiento, email, observaciones, fecha_alta)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (dni, nombre.strip(), apellido.strip(), celular, plan_id,
              fecha_nacimiento, email, observaciones,
              date.today().strftime("%Y-%m-%d")))
        conn.commit()
        return True, "Socio dado de alta correctamente."
    except sqlite3.IntegrityError:
        return False, "Ya existe un socio con ese DNI."
    finally:
        conn.close()


def baja_socio(socio_id):
    conn = get_conn()
    conn.execute("UPDATE socios SET activo = 0 WHERE id = ?", (socio_id,))
    conn.commit()
    conn.close()


def get_socio_inactivo_por_dni(dni):
    conn = get_conn()
    row = conn.execute("""
        SELECT s.*, p.nombre as plan_nombre
        FROM socios s
        LEFT JOIN planes p ON s.plan_id = p.id
        WHERE s.dni = ? AND s.activo = 0
    """, (dni,)).fetchone()
    conn.close()
    return dict(row) if row else None


def reactivar_socio(socio_id, nombre, apellido, celular, plan_id,
                    fecha_nacimiento=None, email=None, observaciones=None):
    conn = get_conn()
    conn.execute("DELETE FROM pagos WHERE socio_id = ?", (socio_id,))
    conn.execute("""
        UPDATE socios SET activo=1, nombre=?, apellido=?, celular=?, plan_id=?,
            fecha_nacimiento=?, email=?, observaciones=?
        WHERE id=?
    """, (nombre.strip(), apellido.strip(), celular, plan_id,
          fecha_nacimiento, email, observaciones, socio_id))
    conn.commit()
    conn.close()


def editar_socio(socio_id, dni, nombre, apellido, celular, plan_id,
                 fecha_nacimiento=None, email=None, observaciones=None):
    """Retorna (ok, mensaje). Falla si el DNI ya es de otro socio (activo o de baja)."""
    conn = get_conn()
    try:
        conn.execute("""
            UPDATE socios SET dni=?, nombre=?, apellido=?, celular=?, plan_id=?,
                fecha_nacimiento=?, email=?, observaciones=?
            WHERE id=?
        """, (dni, nombre.strip(), apellido.strip(), celular, plan_id,
              fecha_nacimiento, email, observaciones, socio_id))
        conn.commit()
        return True, "Socio actualizado."
    except sqlite3.IntegrityError:
        otro = conn.execute(
            "SELECT nombre, apellido, activo FROM socios WHERE dni=?", (dni,)
        ).fetchone()
        if not otro:
            return False, "No se pudo guardar el socio."
        baja = "" if otro["activo"] else " (dado de baja)"
        return False, f"El DNI {dni} ya es de {otro['apellido']}, {otro['nombre']}{baja}."
    finally:
        conn.close()


def set_observaciones(socio_id, texto, visible=True):
    """
    Guarda la nota rápida del socio (ej: "Debe $2500"). Texto vacío = sin nota.
    visible=True → el socio la ve en la pantalla del DNI.
    """
    texto = (texto or "").strip() or None
    conn = get_conn()
    conn.execute("UPDATE socios SET observaciones=?, nota_visible=? WHERE id=?",
                 (texto, 1 if visible else 0, socio_id))
    conn.commit()
    conn.close()


def buscar_socios(texto):
    conn = get_conn()
    q = f"%{texto}%"
    rows = conn.execute("""
        SELECT s.*, p.nombre as plan_nombre
        FROM socios s
        LEFT JOIN planes p ON s.plan_id = p.id
        WHERE s.activo = 1 AND (
            s.dni LIKE ? OR s.nombre LIKE ? OR
            s.apellido LIKE ? OR s.celular LIKE ? OR
            s.observaciones LIKE ?
        )
        ORDER BY s.apellido, s.nombre
    """, (q, q, q, q, q)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_socio_por_dni(dni):
    conn = get_conn()
    row = conn.execute("""
        SELECT s.*, p.nombre as plan_nombre
        FROM socios s
        LEFT JOIN planes p ON s.plan_id = p.id
        WHERE s.dni = ? AND s.activo = 1
    """, (dni,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_socio_por_id(socio_id):
    conn = get_conn()
    row = conn.execute("""
        SELECT s.*, p.nombre as plan_nombre
        FROM socios s
        LEFT JOIN planes p ON s.plan_id = p.id
        WHERE s.id = ?
    """, (socio_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ─── CUOTA / ACCESO ────────────────────────────────────────────────────────────

def get_ultimo_vencimiento(socio_id):
    """Fecha de vencimiento más lejana del socio ('AAAA-MM-DD') o None si nunca pagó."""
    conn = get_conn()
    row = conn.execute("""
        SELECT MAX(fecha_vencimiento) AS v FROM pagos WHERE socio_id = ?
    """, (socio_id,)).fetchone()
    conn.close()
    return row["v"] if row else None


def cuota_vigente(socio_id):
    """Devuelve True si el socio tiene cuota vigente hoy."""
    vence = get_ultimo_vencimiento(socio_id)
    return bool(vence) and vence >= date.today().strftime("%Y-%m-%d")


def verificar_acceso(dni):
    """
    Retorna: 'ok', 'vencida', 'no_encontrado'
    El socio devuelto trae además "vencimiento" ('AAAA-MM-DD' o None)
    para mostrarlo en la pantalla de acceso.
    """
    socio = get_socio_por_dni(dni)
    if not socio:
        return "no_encontrado", None
    socio["vencimiento"] = get_ultimo_vencimiento(socio["id"])
    if socio["vencimiento"] and socio["vencimiento"] >= date.today().strftime("%Y-%m-%d"):
        return "ok", socio
    return "vencida", socio


# ─── PAGOS ─────────────────────────────────────────────────────────────────────

def validar_fecha_pago(texto):
    """
    Retorna (fecha 'AAAA-MM-DD', None) o (None, mensaje de error).
    Se permite adelantar la fecha hasta MAX_DIAS_ADELANTO; más que eso es un error de tipeo
    (un pago con año 2062 daba acceso hasta 2062).
    """
    try:
        fecha = datetime.strptime(texto.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None, "La fecha de pago debe ser AAAA-MM-DD (ej: 2026-04-23)."
    if (fecha - date.today()).days > MAX_DIAS_ADELANTO:
        return None, (f"La fecha de pago {fecha.strftime('%d/%m/%Y')} está muy adelantada "
                      f"(máximo {MAX_DIAS_ADELANTO} días). Revisá el año y el mes.")
    return fecha.strftime("%Y-%m-%d"), None


def registrar_pago(socio_id, fecha_pago=None, meses=1):
    if not fecha_pago:
        fecha_pago = date.today().strftime("%Y-%m-%d")
    vencimiento = calcular_vencimiento(fecha_pago, meses)
    conn = get_conn()
    conn.execute("""
        INSERT INTO pagos (socio_id, fecha_pago, fecha_vencimiento, meses)
        VALUES (?, ?, ?, ?)
    """, (socio_id, fecha_pago, vencimiento, meses))
    conn.commit()
    conn.close()
    return vencimiento


def get_pagos_socio(socio_id):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM pagos WHERE socio_id = ?
        ORDER BY fecha_pago DESC
    """, (socio_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def borrar_pago(pago_id):
    """Borra un pago mal cargado. El vencimiento del socio sale de los pagos que quedan."""
    conn = get_conn()
    conn.execute("DELETE FROM pagos WHERE id = ?", (pago_id,))
    conn.commit()
    conn.close()


# ─── PLANES ────────────────────────────────────────────────────────────────────

def get_planes(solo_activos=True):
    conn = get_conn()
    q = "SELECT * FROM planes WHERE activo=1" if solo_activos else "SELECT * FROM planes"
    rows = conn.execute(q).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def agregar_plan(nombre, precio):
    conn = get_conn()
    conn.execute("INSERT INTO planes (nombre, precio) VALUES (?, ?)", (nombre, precio))
    conn.commit()
    conn.close()


def editar_plan(plan_id, nombre, precio):
    conn = get_conn()
    conn.execute("UPDATE planes SET nombre=?, precio=? WHERE id=?", (nombre, precio, plan_id))
    conn.commit()
    conn.close()


def activar_plan(plan_id):
    conn = get_conn()
    conn.execute("UPDATE planes SET activo=1 WHERE id=?", (plan_id,))
    conn.commit()
    conn.close()


def desactivar_plan(plan_id):
    conn = get_conn()
    conn.execute("UPDATE planes SET activo=0 WHERE id=?", (plan_id,))
    conn.commit()
    conn.close()


def borrar_plan(plan_id):
    conn = get_conn()
    count = conn.execute(
        "SELECT COUNT(*) FROM socios WHERE plan_id=? AND activo=1", (plan_id,)
    ).fetchone()[0]
    conn.close()
    if count > 0:
        msg = f"No se puede borrar: {count} socio(s) tienen este plan asignado. Desactivalo en su lugar."
        return False, msg
    return True, ""


def borrar_plan_definitivo(plan_id):
    conn = get_conn()
    conn.execute("DELETE FROM planes WHERE id=?", (plan_id,))
    conn.commit()
    conn.close()


# ─── DASHBOARD ─────────────────────────────────────────────────────────────────

def get_dashboard():
    hoy = date.today()
    hoy_str = hoy.strftime("%Y-%m-%d")
    en_7_dias = (hoy + relativedelta(days=7)).strftime("%Y-%m-%d")
    mes_actual = hoy.strftime("%m")

    conn = get_conn()

    total_activos = conn.execute(
        "SELECT COUNT(*) FROM socios WHERE activo=1"
    ).fetchone()[0]

    # Socios con cuota vencida (nunca pagaron o último vencimiento < hoy)
    vencidos = conn.execute("""
        SELECT COUNT(*) FROM socios s
        WHERE s.activo=1 AND (
            NOT EXISTS (SELECT 1 FROM pagos p WHERE p.socio_id = s.id)
            OR (
                SELECT MAX(fecha_vencimiento) FROM pagos p WHERE p.socio_id = s.id
            ) < ?
        )
    """, (hoy_str,)).fetchone()[0]

    # Socios que vencen en los próximos 7 días
    proximos = conn.execute("""
        SELECT s.nombre, s.apellido, s.celular, p.fecha_vencimiento
        FROM socios s
        JOIN pagos p ON p.socio_id = s.id
        WHERE s.activo=1 AND p.fecha_vencimiento BETWEEN ? AND ?
        AND p.fecha_vencimiento = (
            SELECT MAX(fecha_vencimiento) FROM pagos WHERE socio_id = s.id
        )
        ORDER BY p.fecha_vencimiento
    """, (hoy_str, en_7_dias)).fetchall()

    # Cumpleaños del mes
    cumples = conn.execute("""
        SELECT nombre, apellido, celular, fecha_nacimiento
        FROM socios
        WHERE activo=1 AND fecha_nacimiento IS NOT NULL
        AND strftime('%m', fecha_nacimiento) = ?
        ORDER BY strftime('%d', fecha_nacimiento)
    """, (mes_actual,)).fetchall()

    conn.close()

    return {
        "total_activos": total_activos,
        "vencidos": vencidos,
        "proximos_a_vencer": [dict(r) for r in proximos],
        "cumples_mes": [dict(r) for r in cumples],
    }


# ─── BACKUP ────────────────────────────────────────────────────────────────────

def hacer_backup():
    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        fecha = datetime.now().strftime("%Y%m%d_%H%M%S")
        destino = os.path.join(BACKUP_DIR, f"gym_backup_{fecha}.db")
        shutil.copy2(DB_PATH, destino)
        return True, destino
    except Exception as e:
        return False, str(e)
