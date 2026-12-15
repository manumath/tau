"""Respuestas de la API pública de solo lectura (`/api/v1/*`), común a los paquetes que la ofrecen.

Sin sesión (`auth.RUTAS_PUBLICAS`) y con `Access-Control-Allow-Origin: *`, para que la web de la Carrera y del Instituto
la consuma desde otro sitio. Cada respuesta se puede guardar cinco minutos en caché.
"""
from fasthtml.common import JSONResponse

CABECERAS_API = {"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=300"}


def json_publico(datos, status: int = 200) -> JSONResponse:
    return JSONResponse(datos, status_code=status, headers=CABECERAS_API)


def no_encontrado() -> JSONResponse:
    return json_publico({"error": "no encontrado"}, 404)
