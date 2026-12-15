"""API pública del repositorio de trabajos de grado defendidos (sin sesión; PLAN §76, etapa 8): ver
`app/investigacion/trabajos_publico.py`."""
from fasthtml.common import APIRouter

from app.comun.api import json_publico
from app.investigacion import trabajos_publico

rt = APIRouter()


@rt("/api/v1/trabajos-grado")
def get(anio: str = "", nivel: str = ""):
    return json_publico(trabajos_publico.listar(int(anio) if anio.isdigit() else None,
                                                nivel if nivel in ("licenciatura", "maestria") else ""))
