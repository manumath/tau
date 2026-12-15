"""API pública de oportunidades para estudiantes y egresados (sin sesión, solo lectura; PLAN §76, etapa 11).

Salen solo las que quien publica marcó «Publicar en la web» (ninguna por defecto), mientras estén publicadas y abiertas.
Nunca el contacto ni las postulaciones: se postula en TAU, con la cuenta (`postular`). Lógica: `oportunidades.en_la_web`.
"""
from fasthtml.common import APIRouter

from app.comun import config
from app.comun.api import json_publico, no_encontrado
from app.servicios import oportunidades as op

rt = APIRouter()


def _oportunidad(o: dict) -> dict:
    return {"id": o["id"], "tipo": op.TIPOS[o["tipo"]], "titulo": o["titulo"], "descripcion": o["descripcion"],
            "requisitos": o["requisitos"], "organizacion": o["organizacion"], "proyecto": o["proyecto"],
            "plazas": o["plazas"], "cierre": o["cierre"], "para": op.PARA[o["para"]], "enlace": o["enlace"],
            "publicada_en": (o["publicada_en"] or "")[:10] or None,
            "postular": f"{config.URL_BASE}/estudiante/oportunidades/{o['id']}"}


@rt("/api/v1/oportunidades")
def get(tipo: str = ""):
    return json_publico([_oportunidad(o) for o in op.en_la_web() if not tipo or o["tipo"] == tipo])


@rt("/api/v1/oportunidades/{oid}")
def get(oid: int):
    filas = op.en_la_web(oid)
    return json_publico(_oportunidad(filas[0])) if filas else no_encontrado()
