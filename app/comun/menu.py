"""Piezas del menú lateral que usan los aportes de cada módulo (PLAN §73, etapa 2): cada módulo entrega sus ítems con
`item` y `app/navegacion.py` los ordena en grupos."""
from fasthtml.common import Span


# Ícono de cada grupo del menú (PLAN §78): con los grupos plegados, el encabezado es lo que se ve.
ICONOS_GRUPO = {"Investigación": "microscope", "Docencia": "presentation", "Estudiantes": "users-round", "Servicios": "megaphone",
                "Calidad": "badge-check", "Administración": "settings-2",
                "Mi carrera": "graduation-cap", "Participar": "megaphone", "Ayuda": "life-buoy"}


def item(clave, texto, href, icono, insignia=None, corto=None) -> dict:
    """`corto`: el nombre en la barra de abajo del teléfono, si `texto` no cabe (unos 13 caracteres)."""
    return {"clave": clave, "texto": texto, "href": href, "icono": icono, "insignia": insignia, "corto": corto or texto}


def contador(id_, url):
    """Insignia que se carga aparte y se refresca sola (para no consultar la base en cada página)."""
    return Span(id=id_, cls="hidden", hx_get=url, hx_trigger="load", hx_swap="outerHTML")


def agenda_en_el_menu() -> list[tuple]:
    """«Mis pendientes» y «Mi calendario» de toda la persona, bajo «Inicio». Los aporta cada módulo que le da algo que
    hacer (docencia, investigación, plan de mejora); el menú los muestra una sola vez."""
    return [(None, 5, item("pendientes", "Mis pendientes", "/pendientes", "list-checks")),
            (None, 6, item("calendario", "Mi calendario", "/calendario", "calendar-days"))]

