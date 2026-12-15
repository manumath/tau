"""Proyectos institucionales para la web pública: lo que entregan `/api/v1/proyectos` (PLAN §76, etapa 4).

Decisiones del usuario (15-dic-2026):

- Salen los proyectos **institucionales** (de investigación o de interacción social) vigentes y finalizados; nunca los que
  están en formulación ni los individuales, que son de cada investigador (salen en su perfil público si lo activa).
- Del proyecto: código, nombre, clase, ámbito, descripción, objetivo general y objetivos, fechas, estado, líneas de
  investigación, instituciones contraparte y la **fuente** de financiamiento. Nunca el monto.
- Participantes: los docentes e investigadores (con cuenta en el sistema) y los colaboradores de otras instituciones, con su
  rol. Los **estudiantes** salen solo como **asistentes de investigación designados** (`asistente_investigacion`): un
  tesista o una persona externa que es estudiante de la Carrera (tiene un periodo de estudios que no terminó en titulación)
  no sale por figurar como participante.
- De cada persona, solo el nombre, el rol y si es de la Carrera o el Instituto (`interno`) o de qué otra institución; de quien activó su perfil público, el enlace a
  `/api/v1/investigadores/{id}`. Nunca el correo, el documento ni la carga horaria asignada.
"""
from app.comun.db import get_db
from app.investigacion import lineas, proyectos

CLASES = {"investigacion": "Investigación", "interaccion_social": "Interacción social"}
AMBITOS = {"nacional": "Nacional", "internacional": "Internacional"}
_PUBLICABLE = "p.tipo = 'institucional' AND p.estado IN ('vigente', 'finalizado')"


def _resumen(p: dict) -> dict:
    return {"id": p["id"], "codigo": p["codigo"], "nombre": p["nombre"], "clase": CLASES.get(p["clase"] or ""),
            "estado": proyectos.ESTADOS[p["estado"]], "fecha_inicio": p["fecha_inicio"], "fecha_fin": p["fecha_fin"],
            "lineas_investigacion": [x["nombre"] for x in lineas.de_proyecto(p["id"])]}


def listar(estado: str = "") -> list[dict]:
    """Los proyectos publicables, vigentes primero y luego por fecha de inicio (más reciente primero)."""
    filas = get_db().q(f"""SELECT p.* FROM proyecto p WHERE {_PUBLICABLE} AND (:e = '' OR p.estado = :e)
                           ORDER BY p.estado = 'finalizado', p.fecha_inicio DESC, p.nombre""", {"e": estado})
    return [_resumen(p) for p in filas]


def _estudiantes(externos: list[int]) -> set[int]:
    """Personas externas que son estudiantes: tienen un periodo de estudios que no terminó en titulación."""
    if not externos:
        return set()
    return {f["externo_id"] for f in get_db().q(
        f"""SELECT DISTINCT externo_id FROM estudiante WHERE externo_id IN ({','.join('?' * len(externos))})
              AND COALESCE(estado, '') <> 'titulado'""", externos)}


def _publicos() -> set[int]:
    return {f["usuario_id"] for f in get_db().q(
        """SELECT i.usuario_id FROM investigador i JOIN usuario u ON u.id = i.usuario_id
           WHERE i.perfil_publico = 1 AND u.activo = 1""")}


def participantes(pid: int) -> list[dict]:
    ps = proyectos.participantes(pid)
    estudiantes = _estudiantes([p["id"] for p in ps if not p["interno"]])
    publicos = _publicos()
    res = []
    for p in ps:
        if p["rol"] == "tesista" or (not p["interno"] and p["id"] in estudiantes):
            continue
        res.append({"nombres": p["nombres"], "apellidos": p["apellidos"], "rol": proyectos.ROLES[p["rol"]],
                    "interno": bool(p["interno"]),
                    "institucion": None if p["interno"] else p.get("afiliacion") or None, "vigente": bool(p["vigente"]),
                    "perfil_investigador": f"/api/v1/investigadores/{p['id']}" if p["interno"] and p["id"] in publicos
                    else None})
    for a in get_db().q("""SELECT pe.nombres, pe.apellidos, a.hasta FROM asistente_investigacion a
                           JOIN persona_externa pe ON pe.id = a.externo_id
                           WHERE a.proyecto_id = ? ORDER BY a.hasta IS NOT NULL, pe.apellidos, pe.nombres""", [pid]):
        res.append({"nombres": a["nombres"], "apellidos": a["apellidos"], "rol": "Asistente de investigación",
                    "interno": True, "institucion": None, "vigente": a["hasta"] is None,
                    "perfil_investigador": None})
    return res


def ficha(pid: int) -> dict | None:
    filas = get_db().q(f"SELECT p.* FROM proyecto p WHERE p.id = ? AND {_PUBLICABLE}", [pid])
    if not filas:
        return None
    p = filas[0]
    contrapartes = get_db().q("SELECT institucion, pais FROM proyecto_contraparte WHERE proyecto_id = ? ORDER BY id", [pid])
    return {**_resumen(p), "ambito": AMBITOS.get(p["ambito"] or ""), "descripcion": p["descripcion"],
            "objetivo_general": p["objetivo_general"],
            "objetivos_especificos": [o["texto"] for o in proyectos.objetivos(pid)],
            "fuente_financiamiento": p["fuente_financiamiento"], "contrapartes": contrapartes,
            "participantes": participantes(pid)}

