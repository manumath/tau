"""Impacto de los proyectos de interacción social (PLAN §57, etapa 8; Política de Calidad de la UMSA, objetivo 6): a
cuántos llegó cada proyecto, qué cambió y si el impacto está comprobado con una evidencia. El indicador «Proyectos con
impacto social comprobado» (`auto:impacto_interaccion_social`) divide entre los vigentes en el año."""
from app.comun.db import AHORA, get_db

TIPOS_UNIDAD = {"colegio": "Colegio o unidad educativa", "educacion_superior": "Educación superior",
                "organizacion_social": "Organización social", "entidad_publica": "Entidad pública",
                "centro_salud": "Centro de salud", "comunidad": "Comunidad", "otra": "Otra"}
TERRITORIOS = ("La Paz", "Cochabamba", "Santa Cruz", "Oruro", "Potosí", "Chuquisaca", "Tarija", "Beni", "Pando")


def proyectos() -> list[dict]:
    """Proyectos institucionales de interacción social (no en formulación), con su impacto si se registró."""
    return get_db().q(
        """SELECT p.id, p.nombre, p.estado, p.fecha_inicio, p.fecha_fin, i.beneficiarios, i.descripcion AS impacto,
                  i.comprobado, i.evidencia_id, e.titulo AS evidencia_titulo, i.registrado_en
           FROM proyecto p LEFT JOIN impacto_proyecto i ON i.proyecto_id = p.id
           LEFT JOIN evidencia_calidad e ON e.id = i.evidencia_id
           WHERE p.tipo = 'institucional' AND p.clase = 'interaccion_social' AND p.estado != 'formulacion'
           ORDER BY p.estado = 'finalizado', COALESCE(p.fecha_inicio, '') DESC, p.nombre""")


def proyecto(pid: int) -> dict | None:
    return next((p for p in proyectos() if p["id"] == pid), None)


def es_responsable(uid: int, pid: int) -> bool:
    return bool(get_db().q("""SELECT 1 FROM proyecto_participante WHERE proyecto_id = ? AND investigador_id = ?
                                AND rol IN ('responsable', 'co_responsable')""", [pid, uid]))


def tiene_proyectos(uid: int) -> bool:
    """¿Es responsable de algún proyecto institucional de interacción social? (para el menú)."""
    return bool(get_db().q("""SELECT 1 FROM proyecto p JOIN proyecto_participante pp ON pp.proyecto_id = p.id
                              WHERE p.tipo = 'institucional' AND p.clase = 'interaccion_social' AND p.estado != 'formulacion'
                                AND pp.investigador_id = ? AND pp.rol IN ('responsable', 'co_responsable') LIMIT 1""",
                           [uid]))


def validar(d: dict, evidencias_validas: set[int]) -> tuple[dict, list[str]]:
    errores: list[str] = []
    b = str(d.get("beneficiarios") or "").strip()
    x = {"beneficiarios": int(b) if b.isdigit() else None,
         "descripcion": (d.get("descripcion") or "").strip()[:3000] or None,
         "comprobado": int(str(d.get("comprobado") or "") in ("1", "on", "true"))}
    if b and x["beneficiarios"] is None:
        errores.append("Los beneficiarios son un número entero.")
    e = str(d.get("evidencia_id") or "").strip()
    x["evidencia_id"] = int(e) if e.isdigit() and int(e) in evidencias_validas else None
    if e and x["evidencia_id"] is None:
        errores.append("Elija una evidencia del repositorio.")
    if x["comprobado"] and not x["evidencia_id"]:
        errores.append("Un impacto comprobado necesita su evidencia (informe de evaluación, testimonio, registro).")
    if x["comprobado"] and not x["descripcion"]:
        errores.append("Describa el impacto comprobado.")
    return x, errores


def guardar(pid: int, x: dict, uid: int):
    get_db().execute(
        f"""INSERT INTO impacto_proyecto (proyecto_id, beneficiarios, descripcion, comprobado, evidencia_id, registrado_por)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (proyecto_id) DO UPDATE SET beneficiarios = excluded.beneficiarios,
                descripcion = excluded.descripcion, comprobado = excluded.comprobado, evidencia_id = excluded.evidencia_id,
                registrado_por = excluded.registrado_por, registrado_en = {AHORA}""",
        [pid, x["beneficiarios"], x["descripcion"], x["comprobado"], x["evidencia_id"], uid])


# --- Unidades atendidas (PLAN §75, etapa 8; plan de mejora, actividad 11.2) -----------------------------------------------

def unidades(pid: int) -> list[dict]:
    return get_db().q("SELECT * FROM impacto_unidad WHERE proyecto_id = ? ORDER BY tipo, nombre", [pid])


def validar_unidad(d: dict) -> tuple[dict, list[str]]:
    errores: list[str] = []
    x = {"tipo": d.get("tipo") or "", "nombre": (d.get("nombre") or "").strip()[:200],
         "territorio": (d.get("territorio") or "").strip()[:80] or None}
    if x["tipo"] not in TIPOS_UNIDAD:
        errores.append("Elija el tipo de unidad.")
    if not x["nombre"]:
        errores.append("Escriba el nombre de la unidad atendida.")
    return x, errores


def agregar_unidad(pid: int, x: dict, uid: int) -> bool:
    """False si la unidad ya estaba registrada en el proyecto."""
    db = get_db()
    if db.q("SELECT 1 FROM impacto_unidad WHERE proyecto_id = ? AND tipo = ? AND nombre = ?", [pid, x["tipo"], x["nombre"]]):
        return False
    db.t.impacto_unidad.insert(proyecto_id=pid, registrado_por=uid, **x)
    return True


def quitar_unidad(pid: int, unidad_id: int):
    get_db().execute("DELETE FROM impacto_unidad WHERE id = ? AND proyecto_id = ?", [unidad_id, pid])


def cobertura(proyecto_ids: list[int] | None = None) -> dict:
    """Unidades atendidas por los proyectos dados (por omisión, todos los de interacción social), contadas una sola vez
    aunque las atiendan varios: {unidades, por_tipo, por_territorio, tipos, territorios, sin_territorio}."""
    donde, args = "", []
    if proyecto_ids is not None:
        if not proyecto_ids:
            return {"unidades": 0, "por_tipo": {}, "por_territorio": {}, "tipos": [], "territorios": [], "sin_territorio": 0}
        donde, args = f"WHERE proyecto_id IN ({','.join('?' * len(proyecto_ids))})", list(proyecto_ids)
    filas = get_db().q(f"SELECT DISTINCT tipo, nombre, territorio FROM impacto_unidad {donde}", args)
    por_tipo, por_terr = {}, {}
    for f in filas:
        por_tipo[f["tipo"]] = por_tipo.get(f["tipo"], 0) + 1
        if f["territorio"]:
            por_terr[f["territorio"]] = por_terr.get(f["territorio"], 0) + 1
    return {"unidades": len(filas), "por_tipo": por_tipo, "por_territorio": dict(sorted(por_terr.items())),
            "tipos": sorted(por_tipo), "territorios": sorted(por_terr),
            "sin_territorio": sum(not f["territorio"] for f in filas)}
