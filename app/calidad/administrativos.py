"""Registro del personal administrativo (PLAN §75, etapa 4; plan de mejora, actividades 1.4 y 10.3): funcionarios de la
Carrera con su correo, a quienes se dirigen las encuestas `publico = 'administrativos'` por enlace, sin cuenta. Solo los
activos las reciben. No se eliminan (sus invitaciones los referencian): se desactivan."""
import re

from app.comun.db import get_db, transaccion

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def listar(activos: bool | None = None) -> list[dict]:
    return get_db().q(
        """SELECT a.*, pe.nombres, pe.apellidos, pe.email FROM administrativo a JOIN persona_externa pe ON pe.id = a.externo_id
           WHERE (:a IS NULL OR a.activo = :a) ORDER BY a.activo DESC, pe.apellidos, pe.nombres""",
        {"a": None if activos is None else int(activos)})


def obtener(aid: int) -> dict | None:
    f = get_db().q("""SELECT a.*, pe.nombres, pe.apellidos, pe.email FROM administrativo a
                      JOIN persona_externa pe ON pe.id = a.externo_id WHERE a.id = ?""", [aid])
    return f[0] if f else None


def validar(d: dict, aid: int | None = None) -> tuple[dict, list[str]]:
    x = {k: (d.get(k) or "").strip() for k in ("nombres", "apellidos", "email", "cargo")}
    x["email"] = x["email"].lower()
    errores = []
    if not x["nombres"] or not x["apellidos"]:
        errores.append("Indique el nombre y los apellidos.")
    if not _EMAIL.match(x["email"]):
        errores.append("Indique un correo válido: a él llegan las encuestas.")
    elif get_db().q("""SELECT 1 FROM administrativo a JOIN persona_externa pe ON pe.id = a.externo_id
                       WHERE lower(pe.email) = ? AND a.id != ?""", [x["email"], aid or 0]):
        errores.append("Ya hay una persona registrada con ese correo.")
    for k, n in (("cargo", 200), ("nombres", 100), ("apellidos", 100)):
        x[k] = x[k][:n]
    x["cargo"] = x["cargo"] or None
    return x, errores


def crear(x: dict, uid: int) -> int:
    with transaccion():
        pe = get_db().t.persona_externa.insert(nombres=x["nombres"], apellidos=x["apellidos"], email=x["email"],
                                               institucion="Carrera (personal administrativo)", creado_por=uid)
        return get_db().t.administrativo.insert(externo_id=pe["id"], cargo=x["cargo"], registrado_por=uid)["id"]


def actualizar(a: dict, x: dict):
    with transaccion():
        get_db().execute("UPDATE persona_externa SET nombres = ?, apellidos = ?, email = ? WHERE id = ?",
                         [x["nombres"], x["apellidos"], x["email"], a["externo_id"]])
        get_db().execute("UPDATE administrativo SET cargo = ? WHERE id = ?", [x["cargo"], a["id"]])


def cambiar_activo(a: dict) -> bool:
    nuevo = 0 if a["activo"] else 1
    get_db().execute("UPDATE administrativo SET activo = ? WHERE id = ?", [nuevo, a["id"]])
    return bool(nuevo)
