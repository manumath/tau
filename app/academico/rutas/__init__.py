"""Rutas de la gestión académica: planes, oferta, carga y docencia.

`routers()` da los routers del paquete en el orden en que se registran (main.py, PLAN §62 ARQ-01): una pantalla nueva
se agrega a MODULOS. La importación es diferida para no crear ciclos al importar un módulo suelto del paquete.
"""
from importlib import import_module

MODULOS = ("planes", "malla", "competencias", "equivalencias", "vigencia", "api_planes", "api_docentes", "api_calendario", "oferta", "carga", "mi_docencia", "mis_pendientes", "preferencias", "programas", "listas", "evaluacion", "historial", "renovaciones", "preparacion", "avance",)


def routers() -> list:
    return [import_module(f"{__name__}.{m}").rt for m in MODULOS]
