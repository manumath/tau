"""API pública de egresados para la web de la Carrera (sin sesión, solo lectura; PLAN §76, etapa 12).

Solo cifras: nunca el nombre ni otro dato de una persona. Las de la encuesta de seguimiento salen con 5 respuestas o más
(`egresados.MIN_PUBLICO`). Lógica: `egresados.cifras_publicas`.
"""
from fasthtml.common import APIRouter

from app.comun.api import json_publico
from app.egresados import egresados

rt = APIRouter()


@rt("/api/v1/egresados")
def get():
    return json_publico(egresados.cifras_publicas())
