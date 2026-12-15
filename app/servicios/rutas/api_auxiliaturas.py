"""API pública de las convocatorias a auxiliaturas (sin sesión, solo lectura; PLAN §76, etapa 6).

Decisión del usuario (15-dic-2026): se publican las convocatorias. Salen las publicadas y las concluidas (nunca un
borrador), con lo que dice la convocatoria: gestión, modalidad, reglamento, resoluciones, fechas, lugar y horario de
recepción, requisitos e ítems (materia o proyecto, plazas, horas y fase en que está). Nunca los postulantes, las notas, la
comisión ni los designados: los resultados con nombres no salen sin una decisión nueva. Se postula en TAU (`postular`).
"""
from fasthtml.common import APIRouter

from app.comun import config
from app.comun.api import json_publico, no_encontrado
from app.comun.db import get_db
from app.servicios import auxiliaturas as aux

rt = APIRouter()


def _estado(c: dict) -> str:
    if c["estado"] == "concluida":
        return "Concluida"
    return "Recepción abierta" if (c["cierre"] or "") >= aux._ahora() else "En calificación"


def _resumen(c: dict) -> dict:
    return {"id": c["id"], "titulo": c["titulo"], "gestion": aux.gestiones_texto(c), "modalidad": aux.MODALIDADES[c["modalidad"]],
            "numero": c["numero"], "estado": _estado(c), "publicacion": c["publicacion"], "cierre": c["cierre"]}


def _publicadas(cid: int | None = None) -> list[dict]:
    return get_db().q("""SELECT c.*, g.anio, g.tipo AS gestion_tipo FROM convocatoria_auxiliatura c
                         JOIN gestion_academica g ON g.id = c.gestion_id
                         WHERE c.estado IN ('publicada', 'concluida') AND (:c IS NULL OR c.id = :c)
                         ORDER BY c.estado = 'concluida', g.anio DESC, c.cierre DESC, c.id DESC""", {"c": cid})


@rt("/api/v1/auxiliaturas")
def get():
    return json_publico([_resumen(c) for c in _publicadas()])


@rt("/api/v1/auxiliaturas/{cid}")
def get(cid: int):
    filas = _publicadas(cid)
    if not filas:
        return no_encontrado()
    c = filas[0]
    return json_publico({
        **_resumen(c), "reglamento": aux.reglamento_texto(c), "resolucion": c["resolucion"],
        "resolucion_hcf": c["resolucion_hcf"], "examen": c["examen"], "lugar": c["lugar"],
        "recepcion_lugar": c["recepcion_lugar"], "recepcion_horario": c["recepcion_horario"],
        "requisitos": [{"texto": r["texto"], "acredita": aux.ACREDITA[r["acredita"]], "opcional": bool(r["opcional"])}
                       for r in aux.requisitos(cid)],
        "items": [{"titulo": i["titulo"], "plazas": i["plazas"], "horas": i["horas"], "fase": aux.NOMBRE_FASE[i["fase"]]}
                  for i in get_db().q("SELECT * FROM item_auxiliatura WHERE convocatoria_id = ? ORDER BY titulo", [cid])],
        "postular": f"{config.URL_BASE}/estudiante/auxiliaturas"})
