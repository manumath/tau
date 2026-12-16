"""API pública de egresados para la web de la Carrera (sin sesión, solo lectura; PLAN §76, etapa 12).

Cifras (`egresados.cifras_publicas`): nunca el nombre ni otro dato de una persona; las de la encuesta de seguimiento salen
con 5 respuestas o más (`egresados.MIN_PUBLICO`). Testimonios (`testimonios.en_la_web`, etapa 13): solo de quien dio su
permiso para la web y la Dirección destacó, con su foto mientras siga así.
"""
from fasthtml.common import APIRouter, FileResponse

from app.comun import config, fotos
from app.comun.api import CABECERAS_API, json_publico, no_encontrado
from app.egresados import egresados, testimonios

rt = APIRouter()


@rt("/api/v1/egresados")
def get():
    return json_publico(egresados.cifras_publicas())


def _testimonio(t: dict) -> dict:
    return {"id": t["id"], "nombre": f"{t['nombres']} {t['apellidos']}", "titulacion": int(t["fecha_titulacion"][:4]),
            "ocupacion": t["ocupacion"], "institucion": t["institucion"], "testimonio": t["testimonio"],
            "foto": f"{config.URL_BASE}/api/v1/egresados/testimonios/{t['id']}/foto" if t["foto"] else None}


@rt("/api/v1/egresados/testimonios")
def get():
    return json_publico([_testimonio(t) for t in testimonios.en_la_web()])


@rt("/api/v1/egresados/testimonios/{eid}/foto")
def get(eid: int):
    filas = testimonios.en_la_web(eid)
    if not filas or not filas[0]["foto"] or not fotos.ruta(filas[0]["foto"], egresados=True).exists():
        return no_encontrado()
    return FileResponse(fotos.ruta(filas[0]["foto"], egresados=True), media_type="image/jpeg",
                        headers={**CABECERAS_API, "X-Content-Type-Options": "nosniff"})
