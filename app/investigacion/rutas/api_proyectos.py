"""API pública de los proyectos institucionales y las líneas de investigación (sin sesión, solo lectura; PLAN §76, etapas 4
y 5). Qué sale y qué no: `app/investigacion/proyectos_publico.py` y `lineas_publico.py`."""
from fasthtml.common import APIRouter

from app.comun.api import json_publico, no_encontrado
from app.investigacion import lineas_publico, proyectos_publico

rt = APIRouter()


@rt("/api/v1/proyectos")
def get(estado: str = ""):
    return json_publico(proyectos_publico.listar(estado if estado in ("vigente", "finalizado") else ""))


@rt("/api/v1/proyectos/{pid}")
def get(pid: int):
    datos = proyectos_publico.ficha(pid)
    return json_publico(datos) if datos else no_encontrado()


@rt("/api/v1/lineas")
def get():
    return json_publico(lineas_publico.listar())


@rt("/api/v1/lineas/{lid}")
def get(lid: int):
    datos = lineas_publico.ficha(lid)
    return json_publico(datos) if datos else no_encontrado()
