"""Perfil de egreso y competencias por plan (PLAN §75, etapa 6; plan de mejora, actividades 6.1 y 6.3).

Cada plan tiene un texto de perfil de egreso y una lista de competencias. La matriz competencia × asignatura dice en qué
nivel (inicial, intermedio o logrado) cada asignatura del plan desarrolla cada competencia. De ahí salen la cobertura del
perfil —competencias sin asignatura o sin una que las lleve al nivel logrado— y el indicador «Asignaturas vinculadas al
perfil de egreso». Se edita en planes que no están cerrados, solo con `elaborar_planes`.
"""
from app.comun.db import auditar, get_db, transaccion

TIPOS = {"general": "General", "especifica": "Específica"}
NIVELES = {"inicial": "Inicial", "intermedio": "Intermedio", "logrado": "Logrado"}
MAX_COMPETENCIAS = 40


def listar(pid: int) -> list[dict]:
    return get_db().q("SELECT * FROM competencia WHERE plan_id = ? ORDER BY orden, id", [pid])


def obtener(cid: int) -> dict | None:
    f = get_db().q("SELECT * FROM competencia WHERE id = ?", [cid])
    return f[0] if f else None


def validar(pid: int, d: dict, cid: int | None = None) -> tuple[dict, list[str]]:
    errores: list[str] = []
    x = {"codigo": (d.get("codigo") or "").strip().upper()[:12], "enunciado": (d.get("enunciado") or "").strip()[:1000],
         "tipo": d.get("tipo") or "especifica"}
    if not x["codigo"]:
        errores.append("Escriba el código de la competencia (por ejemplo C1).")
    elif any(c["codigo"] == x["codigo"] and c["id"] != cid for c in listar(pid)):
        errores.append(f"Ya hay una competencia {x['codigo']} en este plan.")
    if not x["enunciado"]:
        errores.append("Escriba el enunciado de la competencia.")
    if x["tipo"] not in TIPOS:
        errores.append("Elija el tipo de competencia.")
    if cid is None and len(listar(pid)) >= MAX_COMPETENCIAS:
        errores.append(f"Un plan admite hasta {MAX_COMPETENCIAS} competencias.")
    return x, errores


def guardar(pid: int, x: dict, uid: int, cid: int | None = None) -> int:
    db = get_db()
    with transaccion():
        if cid:
            db.t.competencia.update({k: x[k] for k in ("codigo", "enunciado", "tipo")}, cid)
        else:
            orden = db.q("SELECT COALESCE(MAX(orden), 0) + 1 AS n FROM competencia WHERE plan_id = ?", [pid])[0]["n"]
            cid = db.t.competencia.insert(plan_id=pid, orden=orden, **x)["id"]
    auditar(uid, "guardar_competencia", "competencia", cid, f"{x['codigo']} del plan {pid}")
    return cid


def eliminar(cid: int, uid: int):
    get_db().execute("DELETE FROM competencia WHERE id = ?", [cid])
    auditar(uid, "eliminar_competencia", "competencia", cid, "competencia y su matriz")


def guardar_perfil(pid: int, texto: str, uid: int):
    get_db().execute("UPDATE plan_estudios SET perfil_egreso = ? WHERE id = ?", [(texto or "").strip()[:6000] or None, pid])
    auditar(uid, "editar_perfil_egreso", "plan_estudios", pid, "perfil de egreso")


def asignaturas_del_plan(pid: int) -> list[dict]:
    """Asignaturas distintas del plan (sin las casillas), por semestre y orden; las electivas al final."""
    return get_db().q(
        """SELECT a.id, a.sigla, a.nombre, MIN(COALESCE(pa.semestre, 99)) AS semestre FROM plan_asignatura pa
           JOIN asignatura a ON a.id = pa.asignatura_id WHERE pa.plan_id = ? GROUP BY a.id
           ORDER BY MIN(COALESCE(pa.semestre, 99)), MIN(pa.orden)""", [pid])


def niveles(pid: int) -> dict[tuple[int, int], str]:
    """{(competencia_id, asignatura_id): nivel} de las competencias del plan."""
    return {(f["competencia_id"], f["asignatura_id"]): f["nivel"] for f in get_db().q(
        """SELECT ca.* FROM competencia_asignatura ca JOIN competencia c ON c.id = ca.competencia_id
           WHERE c.plan_id = ?""", [pid])}


def fijar_nivel(pid: int, cid: int, aid: int, nivel: str, uid: int) -> bool:
    """Anota (o quita, con nivel vacío) el nivel en que la asignatura desarrolla la competencia. False si no son del plan."""
    c = obtener(cid)
    if not c or c["plan_id"] != pid or aid not in {a["id"] for a in asignaturas_del_plan(pid)} \
            or (nivel and nivel not in NIVELES):
        return False
    db = get_db()
    with transaccion():
        db.execute("DELETE FROM competencia_asignatura WHERE competencia_id = ? AND asignatura_id = ?", [cid, aid])
        if nivel:
            db.t.competencia_asignatura.insert(competencia_id=cid, asignatura_id=aid, nivel=nivel)
    auditar(uid, "fijar_nivel_competencia", "competencia", cid, f"asignatura {aid}: {nivel or 'sin vínculo'}")
    return True


def cobertura(pid: int) -> dict:
    """Qué tanto cubre la matriz: asignaturas vinculadas a alguna competencia, y competencias sin asignatura o que ninguna
    asignatura lleva al nivel logrado."""
    comps, asigs, nv = listar(pid), asignaturas_del_plan(pid), niveles(pid)
    vinculadas = {a for (_, a) in nv}
    return {"competencias": len(comps), "asignaturas": len(asigs),
            "vinculadas": sum(a["id"] in vinculadas for a in asigs),
            "sin_asignatura": [c for c in comps if not any(k[0] == c["id"] for k in nv)],
            "sin_logro": [c for c in comps if any(k[0] == c["id"] for k in nv)
                          and not any(k[0] == c["id"] and n == "logrado" for k, n in nv.items())]}


def asignaturas_con_perfil() -> tuple[int, int]:
    """(vinculadas a alguna competencia, asignaturas) sumando los planes vigentes de licenciatura que ya definieron su
    lista de competencias; los planes sin competencias no entran (no hay con qué vincular)."""
    vinculadas = total = 0
    for p in get_db().q("""SELECT pe.id FROM plan_estudios pe JOIN programa pr ON pr.id = pe.programa_id
                           WHERE pe.estado = 'vigente' AND pr.nivel = 'licenciatura'"""):
        c = cobertura(p["id"])
        if c["competencias"]:
            vinculadas += c["vinculadas"]
            total += c["asignaturas"]
    return vinculadas, total
