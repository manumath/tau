"""API pública de los proyectos institucionales (sin sesión, solo lectura; PLAN §76, etapa 4). Qué sale y qué no:
`app/investigacion/proyectos_publico.py`."""
from fasthtml.common import APIRouter

from app.comun.api import json_publico, no_encontrado
from app.investigacion import proyectos_publico

rt = APIRouter()


@rt("/api/v1/proyectos")
def get(estado: str = ""):
    return json_publico(proyectos_publico.listar(estado if estado in ("vigente", "finalizado") else ""))


@rt("/api/v1/proyectos/{pid}")
def get(pid: int):
    datos = proyectos_publico.ficha(pid)
    return json_publico(datos) if datos else no_encontrado()
