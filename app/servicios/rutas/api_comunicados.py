"""API pública de comunicados, convocatorias y eventos (sin sesión, solo lectura; PLAN §76, etapa 4).

Salen solo los que quien publica marcó «Publicar en la web» (ninguno por defecto), una vez publicados; uno cancelado sale
marcado así. Nunca los convocados, las respuestas, las inscripciones ni el enlace interno. Lógica: `comunicados.en_la_web`.
"""
from fasthtml.common import APIRouter

from app.comun.api import json_publico, no_encontrado
from app.servicios import comunicados as com

rt = APIRouter()


@rt("/api/v1/comunicados")
def get(tipo: str = ""):
    return json_publico(com.en_la_web(tipo if tipo in com.TIPOS else ""))


@rt("/api/v1/comunicados/{cid}")
def get(cid: int):
    filas = com.en_la_web(cid=cid)
    return json_publico(filas[0]) if filas else no_encontrado()
