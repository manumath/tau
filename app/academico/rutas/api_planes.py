"""API pública del plan de estudios (sin sesión, solo lectura; PLAN §76). Qué sale y qué no: `app/academico/publico.py`."""
from fasthtml.common import APIRouter

from app.academico import publico
from app.comun.api import json_publico, no_encontrado

rt = APIRouter()


@rt("/api/v1/planes")
def get():
    return json_publico(publico.listar())


@rt("/api/v1/planes/{pid}")
def get(pid: int):
    datos = publico.ficha(pid)
    return json_publico(datos) if datos else no_encontrado()


@rt("/api/v1/asignaturas/{sigla}")
def get(sigla: str):
    datos = publico.asignatura(sigla)
    return json_publico(datos) if datos else no_encontrado()
