"""API pública de la normativa (sin sesión, solo lectura; PLAN §76, etapa 10).

Salen solo los documentos que la Dirección o la Comisión marcó «Publicar en la web» (ninguno por defecto): tipo, número,
título, órgano, fecha, estado y el documento (el archivo de su evidencia, que se sirve aquí, o su enlace). Nunca la nota,
quién lo registró ni cuándo se cotejó.
"""
from urllib.parse import quote

from fasthtml.common import APIRouter, FileResponse

from app.calidad import evidencias, normativa
from app.comun import config
from app.comun.api import CABECERAS_API, json_publico, no_encontrado

rt = APIRouter()


def _documento(n: dict) -> str | None:
    if n["evidencia_tipo"] == "enlace":
        return n["url"]
    if n["evidencia_tipo"] == "documento" and n["archivo"]:
        return f"{config.URL_BASE}/api/v1/normativa/{n['id']}/documento"
    return None


def _norma(n: dict) -> dict:
    return {"id": n["id"], "tipo": normativa.TIPOS[n["tipo"]], "numero": n["numero"], "titulo": n["titulo"],
            "organo": normativa.ORGANOS[n["organo"]], "fecha": n["fecha"], "estado": normativa.ESTADOS[n["estado"]],
            "documento": _documento(n)}


@rt("/api/v1/normativa")
def get():
    return json_publico([_norma(n) for n in normativa.en_la_web()])


@rt("/api/v1/normativa/{nid}/documento")
def get(nid: int):
    filas = normativa.en_la_web(nid)
    if not filas or filas[0]["evidencia_tipo"] != "documento" or not filas[0]["archivo"]:
        return no_encontrado()
    n = filas[0]
    ruta = evidencias.ruta({"archivo": n["archivo"]})
    if not ruta.exists():
        return no_encontrado()
    en_linea = n["mime"] in ("application/pdf", "image/png", "image/jpeg")
    return FileResponse(ruta, media_type=n["mime"], headers={
        **CABECERAS_API, "X-Content-Type-Options": "nosniff",
        "Content-Disposition": f"{'inline' if en_linea else 'attachment'}; filename*=UTF-8''{quote(n['nombre_archivo'] or 'documento')}"})
