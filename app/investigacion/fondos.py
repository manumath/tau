"""Fondos externos y asistentes de investigación (PLAN §75, etapa 11; plan de mejora, actividades 8.3 y 8.4).

- **Fondos externos:** el investigador registra sus postulaciones a fondos de entidades ajenas a la universidad y su estado
  (en preparación, presentada, aprobada, rechazada, retirada). Las ve su responsable y quienes tienen `ver_fondos`; con ellas
  se calcula la tasa de éxito. TAU no valida montos ni convocatorias: es un registro propio.
- **Asistentes de investigación:** el estudiante seleccionado en una ayudantía de Oportunidades ligada a un proyecto queda
  registrado como asistente de ese proyecto (`registrar_seleccion`); si la decisión cambia, se quita. Solo lo ven el responsable
  del proyecto y quienes tienen `ver_fondos`; los informes usan el número.
"""
from datetime import date

from app.comun import permisos
from app.comun.db import auditar, get_db

ESTADOS = {"preparacion": "En preparación", "presentada": "Presentada", "aprobada": "Aprobada", "rechazada": "Rechazada",
           "retirada": "Retirada"}
MONEDAS = {"BOB": "Bs", "USD": "USD", "EUR": "EUR"}
CAMPOS = ("proyecto_id", "titulo", "entidad", "convocatoria", "monto", "moneda", "estado", "presentada_en", "resultado_en", "nota")


def puede_ver_todo(auth: dict | None) -> bool:
    return bool(auth) and permisos.puede(auth, "ver_fondos")


def puede_registrar(auth: dict | None) -> bool:
    return bool(auth) and bool(auth.get("es_investigador"))


def puede_ver(auth: dict, f: dict) -> bool:
    return f["responsable_id"] == auth["id"] or puede_ver_todo(auth)


def puede_editar(auth: dict, f: dict) -> bool:
    return f["responsable_id"] == auth["id"]


def obtener(fid: int) -> dict | None:
    f = get_db().q("""SELECT f.*, p.nombre AS proyecto, u.nombres || ' ' || u.apellidos AS responsable FROM fondo_externo f
                      LEFT JOIN proyecto p ON p.id = f.proyecto_id JOIN usuario u ON u.id = f.responsable_id WHERE f.id = ?""", [fid])
    return f[0] if f else None


def de(uid: int) -> list[dict]:
    return get_db().q("SELECT * FROM fondo_externo WHERE responsable_id = ? ORDER BY id DESC", [uid])


def todos(estado: str = "") -> list[dict]:
    donde, args = ("WHERE f.estado = ?", [estado]) if estado in ESTADOS else ("", [])
    return get_db().q(f"""SELECT f.*, u.nombres || ' ' || u.apellidos AS responsable FROM fondo_externo f JOIN usuario u ON u.id = f.responsable_id
                          {donde} ORDER BY f.id DESC""", args)


def _fecha(v, campo, errores):
    v = (v or "").strip()
    if not v:
        return None
    try:
        return date.fromisoformat(v).isoformat()
    except ValueError:
        errores.append(f"Revise {campo}.")
        return None


def validar(d: dict, auth: dict) -> tuple[dict, list[str]]:
    errores: list[str] = []
    x = {"titulo": (d.get("titulo") or "").strip()[:250], "entidad": (d.get("entidad") or "").strip()[:150],
         "convocatoria": (d.get("convocatoria") or "").strip()[:150] or None, "estado": d.get("estado") or "preparacion",
         "moneda": d.get("moneda") or "BOB", "nota": (d.get("nota") or "").strip()[:1000] or None}
    if not x["titulo"]:
        errores.append("Escriba el título de la postulación.")
    if not x["entidad"]:
        errores.append("Indique la entidad que financia.")
    if x["estado"] not in ESTADOS:
        errores.append("Elija el estado.")
    if x["moneda"] not in MONEDAS:
        errores.append("Elija la moneda.")
    m = str(d.get("monto") or "").strip().replace(",", ".")
    x["monto"] = None
    if m:
        try:
            x["monto"] = float(m)
            if x["monto"] < 0:
                raise ValueError
        except ValueError:
            errores.append("El monto debe ser un número positivo.")
    x["presentada_en"] = _fecha(d.get("presentada_en"), "la fecha de presentación", errores)
    x["resultado_en"] = _fecha(d.get("resultado_en"), "la fecha del resultado", errores)
    if x["estado"] in ("presentada", "aprobada", "rechazada") and not x["presentada_en"]:
        errores.append("Indique cuándo se presentó.")
    if x["resultado_en"] and x["presentada_en"] and x["resultado_en"] < x["presentada_en"]:
        errores.append("El resultado no puede ser anterior a la presentación.")
    if x["estado"] in ("aprobada", "rechazada") and not x["resultado_en"]:
        errores.append("Indique la fecha del resultado.")
    pid = str(d.get("proyecto_id") or "").strip()
    x["proyecto_id"] = None
    if pid:
        from app.investigacion import proyectos
        if pid.isdigit() and int(pid) in {p["id"] for p in proyectos.de_investigador(auth["id"])}:
            x["proyecto_id"] = int(pid)
        else:
            errores.append("Elija uno de sus proyectos.")
    return x, errores


def crear(x: dict, auth: dict) -> int:
    fid = get_db().t.fondo_externo.insert(responsable_id=auth["id"], **{k: x[k] for k in CAMPOS})["id"]
    auditar(auth["id"], "crear_fondo_externo", "fondo_externo", fid, x["titulo"])
    return fid


def actualizar(fid: int, x: dict, auth: dict):
    get_db().t.fondo_externo.update({k: x[k] for k in CAMPOS}, fid)
    auditar(auth["id"], "editar_fondo_externo", "fondo_externo", fid, f"{x['titulo']}: {x['estado']}")


def eliminar(fid: int, auth: dict):
    get_db().execute("DELETE FROM fondo_externo WHERE id = ?", [fid])
    auditar(auth["id"], "eliminar_fondo_externo", "fondo_externo", fid, "")


def resumen(anio: int | None = None) -> dict:
    """Postulaciones presentadas (con resultado o sin él) y aprobadas; con `anio`, por año de presentación."""
    filtro, args = ("AND substr(presentada_en, 1, 4) = ?", [str(anio)]) if anio else ("", [])
    f = get_db().q(f"""SELECT COUNT(*) AS presentadas, COALESCE(SUM(estado = 'aprobada'), 0) AS aprobadas,
                              COALESCE(SUM(estado IN ('aprobada', 'rechazada')), 0) AS resueltas
                       FROM fondo_externo WHERE estado IN ('presentada', 'aprobada', 'rechazada') {filtro}""", args)[0]
    return f


# --- Asistentes de investigación ---------------------------------------------------------------------------------------------

def sincronizar_decision(postulacion_id: int, estado: str, proyecto_id: int | None, externo_id: int, uid: int):
    """Una ayudantía ligada a un proyecto: al seleccionar al estudiante pasa a ser asistente; con otra decisión, se quita."""
    if not proyecto_id:
        return
    get_db().execute("DELETE FROM asistente_investigacion WHERE postulacion_id = ?", [postulacion_id])
    if estado == "seleccionada":
        get_db().t.asistente_investigacion.insert(proyecto_id=proyecto_id, externo_id=externo_id, postulacion_id=postulacion_id,
                                                  desde=date.today().isoformat(), registrado_por=uid)


def terminar_asistencia(aid: int, auth: dict) -> bool:
    from app.investigacion import proyectos
    f = get_db().q("SELECT * FROM asistente_investigacion WHERE id = ?", [aid])
    if not f or not (proyectos.puede_gestionar(f[0]["proyecto_id"], auth) or puede_ver_todo(auth)) or f[0]["hasta"]:
        return False
    get_db().execute("UPDATE asistente_investigacion SET hasta = ? WHERE id = ?", [date.today().isoformat(), aid])
    auditar(auth["id"], "terminar_asistencia_investigacion", "proyecto", f[0]["proyecto_id"], "")
    return True


def asistentes(proyecto_id: int | None = None) -> list[dict]:
    donde, args = ("WHERE a.proyecto_id = ?", [proyecto_id]) if proyecto_id else ("", [])
    return get_db().q(
        f"""SELECT a.*, pe.nombres, pe.apellidos, p.nombre AS proyecto, (a.hasta IS NULL) AS vigente
            FROM asistente_investigacion a JOIN persona_externa pe ON pe.id = a.externo_id
            JOIN proyecto p ON p.id = a.proyecto_id {donde} ORDER BY vigente DESC, a.desde DESC""", args)


def asistentes_vigentes() -> int:
    return get_db().q("SELECT COUNT(DISTINCT externo_id) AS n FROM asistente_investigacion WHERE hasta IS NULL")[0]["n"]


def de_mis_proyectos(auth: dict) -> list[dict]:
    from app.investigacion import proyectos
    mios = {p["id"] for p in proyectos.de_investigador(auth["id"]) if proyectos.puede_gestionar(p["id"], auth)}
    return [a for a in asistentes() if a["proyecto_id"] in mios]
