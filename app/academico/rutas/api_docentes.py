"""API pública de los docentes (sin sesión, solo lectura; PLAN §76). Qué sale y qué no: `app/academico/docentes_publico.py`."""
from fasthtml.common import APIRouter

from app.academico import docentes_publico
from app.comun.api import json_publico, no_encontrado

rt = APIRouter()


@rt("/api/v1/docentes")
def get():
    return json_publico(docentes_publico.listar())


@rt("/api/v1/docentes/{uid}")
def get(uid: int):
    datos = docentes_publico.ficha(uid)
    return json_publico(datos) if datos else no_encontrado()
