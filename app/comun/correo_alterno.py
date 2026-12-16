"""Correo alterno de una cuenta (PLAN §77).

Cada cuenta tiene un correo **principal** (`usuario.email`) y, si la persona quiere, uno **alterno** (p. ej. @umsa.bo
además de @fcpn.edu.bo). Con cualquiera de los dos se ingresa y se pide la recuperación de la contraseña; los avisos y
los enlaces salen siempre al principal (que es el que ve la Dirección y el que cuenta en los informes).

La persona lo agrega ella misma, pero solo vale cuando abre el enlace que se envía a ese alterno: nadie puede registrar el
correo de otro, y mientras no se verifica no reserva la dirección. Uno por persona; pedir otro reemplaza al anterior.
"""
import hashlib
import re
import secrets
from datetime import timedelta

from app.comun import config, correo
from app.comun.db import AHORA, auditar, get_db, marca_tiempo

VIGENCIA = timedelta(days=1)
ESPERA = timedelta(minutes=5)   # entre una solicitud y la siguiente, para no inundar un buzón ajeno
_RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def de(usuario_id: int) -> dict | None:
    filas = get_db().q("SELECT * FROM correo_alterno WHERE usuario_id = ?", [usuario_id])
    return filas[0] if filas else None


def en_uso(email: str, excepto: int | None = None) -> bool:
    """¿La dirección ya es el principal de una cuenta o el alterno verificado de otra?"""
    db = get_db()
    if db.q("SELECT 1 FROM usuario WHERE email = ? AND id IS NOT ?", [email, excepto]):
        return True
    return bool(db.q("""SELECT 1 FROM correo_alterno WHERE email = ? AND verificado_en IS NOT NULL
                       AND usuario_id IS NOT ?""", [email, excepto]))


def solicitar(u: dict, email: str) -> str | None:
    """Guarda el alterno pendiente y envía el enlace de verificación. Devuelve el motivo si no se pudo."""
    email = (email or "").strip().lower()
    if not _RE_EMAIL.match(email):
        return "Ingrese un correo válido."
    if email == u["email"].lower():
        return "Ese ya es su correo principal."
    if en_uso(email, u["id"]):
        # Mismo mensaje exista o no: no se averigua quién está registrado.
        return "No se pudo agregar esa dirección. Pruebe con otra."
    actual = get_db().q("""SELECT 1 FROM correo_alterno WHERE usuario_id = ? AND solicitado_en > ?""",
                        [u["id"], marca_tiempo(-ESPERA)])
    if actual:
        return "Espere unos minutos antes de pedir otro enlace."
    token = secrets.token_urlsafe(32)
    db = get_db()
    db.execute("DELETE FROM correo_alterno WHERE usuario_id = ?", [u["id"]])
    db.execute(f"""INSERT INTO correo_alterno (usuario_id, email, token_hash, expira_en, solicitado_en)
                  VALUES (?, ?, ?, ?, {AHORA})""", [u["id"], email, _hash(token), marca_tiempo(VIGENCIA)])
    auditar(u["id"], "solicitar_correo_alterno", "usuario", u["id"], email)
    correo.enviar(email, f"Confirme su correo alterno en {config.NOMBRE_SISTEMA}",
                  f"Hola, {u['nombres']}:\n\nSe pidió usar esta dirección como correo alterno de su cuenta en "
                  f"{config.NOMBRE_SISTEMA} (cuenta principal: {u['email']}). Para confirmarlo, abra este enlace "
                  f"(vale un día):\n\n{config.URL_BASE}/verificar-correo/{token}\n\n"
                  "Si no lo pidió usted, ignore este mensaje: no se agregará nada.")
    return None


def pendiente(token: str) -> dict | None:
    """El alterno que espera este enlace (vigente y sin verificar), o None."""
    filas = get_db().q(f"""SELECT * FROM correo_alterno WHERE token_hash = ? AND verificado_en IS NULL
                          AND expira_en > {AHORA}""", [_hash(token or "")])
    return filas[0] if filas else None


def verificar(token: str) -> dict | None:
    """Confirma el alterno. None si el enlace no vale o la dirección ya la tomó otra cuenta mientras tanto."""
    p = pendiente(token)
    if not p or en_uso(p["email"], p["usuario_id"]):
        return None
    get_db().execute(f"""UPDATE correo_alterno SET verificado_en = {AHORA}, token_hash = NULL, expira_en = NULL
                        WHERE usuario_id = ?""", [p["usuario_id"]])
    auditar(p["usuario_id"], "verificar_correo_alterno", "usuario", p["usuario_id"], p["email"])
    return p


def quitar(usuario_id: int):
    get_db().execute("DELETE FROM correo_alterno WHERE usuario_id = ?", [usuario_id])
    auditar(usuario_id, "quitar_correo_alterno", "usuario", usuario_id)


def error_dominio(email: str) -> str | None:
    """Con `TAU_DOMINIO_PRINCIPAL`, el correo principal de una cuenta nueva debe ser de ese dominio."""
    d = config.DOMINIO_PRINCIPAL
    if d and not (email or "").strip().lower().endswith("@" + d):
        return (f"El correo principal debe ser @{d}. Si la persona usa otro, "
                "lo agrega después como correo alterno en «Mis correos».")
    return None
