"""API pública del calendario académico (sin sesión, solo lectura; PLAN §76, etapa 9).

Las gestiones (semestres I y II, cursos de invierno y de verano) con sus fechas de inicio y fin. Una gestión en
planificación sale marcada `provisional`: sus fechas todavía pueden cambiar. Por omisión, las del año en curso y del
siguiente; `?anio=` da las de un año. Nada de la oferta ni de los docentes: eso va en `/api/v1/docentes`.
"""
from datetime import date

from fasthtml.common import APIRouter

from app.academico import gestiones
from app.comun.api import json_publico
from app.comun.db import get_db

rt = APIRouter()
ESTADOS = {"planificacion": "En planificación", "activa": "En curso", "concluida": "Concluida"}


@rt("/api/v1/calendario")
def get(anio: str = ""):
    anios = [int(anio)] if anio.isdigit() else [date.today().year, date.today().year + 1]
    filas = get_db().q(f"""SELECT * FROM gestion_academica WHERE anio IN ({','.join('?' * len(anios))})
                           ORDER BY fecha_inicio""", anios)
    return json_publico([{"codigo": gestiones.codigo(g), "nombre": gestiones.nombre(g), "anio": g["anio"], "tipo": g["tipo"],
                          "fecha_inicio": g["fecha_inicio"], "fecha_fin": g["fecha_fin"], "estado": ESTADOS[g["estado"]],
                          "provisional": g["estado"] == "planificacion"} for g in filas])
