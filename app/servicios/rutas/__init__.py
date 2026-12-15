"""Rutas de los servicios (PLAN §58).

`routers()` da los routers del paquete en el orden en que se registran (main.py, PLAN §62 ARQ-01): una pantalla nueva
se agrega a MODULOS. La importación es diferida para no crear ciclos al importar un módulo suelto del paquete.
"""
from importlib import import_module

MODULOS = ("comunicados", "api_comunicados", "auxiliaturas", "api_auxiliaturas", "designaciones", "formularios", "grado", "oportunidades", "api_oportunidades", "temas", "recursos", "reclamos",)


def routers() -> list:
    return [import_module(f"{__name__}.{m}").rt for m in MODULOS]
