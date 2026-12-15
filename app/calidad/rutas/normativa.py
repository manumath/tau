"""Normativa y sesiones (PLAN §75, etapa 3): las registran la Dirección de Carrera y la Comisión de calidad; las ven quienes
ven las evidencias del marco de calidad. Los asistentes de una sesión son solo cantidades por estamento."""
import fasthtml.common as fh
from fasthtml.common import A, APIRouter, Div, P, Redirect, Response, Span, Table, Tbody, Td, Th, Thead, Tr
from fasthtml.toaster import add_toast
from monsterui.all import H2, Button, ButtonT, Form, LabelInput, LabelTextArea, TextPresets, UkIcon

from app.calidad import evidencias, marco, normativa
from app.calidad.rutas.mejora import _botones_modal, _fecha, _select
from app.comun import unidades
from app.comun.componentes.layout import ID_MODAL, mensaje_error, modal, pagina
from app.comun.componentes.registros import insignia
from app.comun.db import auditar

rt = APIRouter()
NORMAS, SESIONES = "/calidad/normativa", "/calidad/sesiones"


def _marco():
    return marco.de_unidad(unidades.carrera())


def _no():
    return Response("No autorizado", status_code=403)


def _ve(auth, m):
    return marco.puede(auth, "ver_evidencias_calidad", m)


def _registra(auth, m):
    return marco.puede(auth, "registrar_normativa", m)


def _evidencias(m):
    return [(e["id"], e["titulo"]) for e in evidencias.listar(m["id"])]


def _validas(m):
    return {i for i, _ in _evidencias(m)}


def _v(d, k):
    return d.get(k) if d.get(k) is not None else ""


def _pestanas(actual):
    def p(url, texto, clave):
        return A(texto, href=url, cls="px-3 py-1.5 rounded-md text-sm " +
                 ("bg-primary text-primary-foreground" if clave == actual else "hover:bg-muted"))
    return Div(p(NORMAS, "Normativa", "normas"), p(SESIONES, "Sesiones y actas", "sesiones"), cls="flex gap-2 mb-4")


def _enlace_evidencia(x):
    return A(x["evidencia_titulo"], href=f"/calidad/evidencias/{x['evidencia_id']}",
             cls="text-primary hover:underline") if x["evidencia_id"] else Span("—", cls=TextPresets.muted_sm)


def _acciones(base, x, registra, que):
    if not registra:
        return Td("")
    return Td(Div(Button(UkIcon("pencil", height=14, width=14), cls=(ButtonT.ghost, ButtonT.xs), type="button",
                         aria_label=f"Editar {que}", title=f"Editar {que}",
                         hx_get=f"{base}/{x['id']}/editar", hx_target=f"#{ID_MODAL}"),
                  Button(UkIcon("trash-2", height=14, width=14), cls=(ButtonT.ghost, ButtonT.xs), type="button",
                         aria_label=f"Eliminar {que}", title=f"Eliminar {que}",
                         hx_delete=f"{base}/{x['id']}", hx_target="body", hx_confirm=f"¿Eliminar {que}?"),
                  cls="flex justify-end gap-1"), cls="w-24")


# --- Normativa --------------------------------------------------------------------------------------------------------

def _form_norma(m, d, url, metodo, errores=()):
    return modal(
        "Documento normativo",
        Form(mensaje_error(*errores),
             Div(_select("Órgano que la emitió", "organo", list(normativa.ORGANOS.items()), _v(d, "organo") or "hcu"),
                 _select("Tipo", "tipo", list(normativa.TIPOS.items()), _v(d, "tipo") or "resolucion"),
                 LabelInput("Número (por ejemplo, 443/2025)", id="numero", value=_v(d, "numero"), maxlength=60),
                 LabelInput("Fecha del documento", id="fecha", type="date", value=_v(d, "fecha"), required=True),
                 cls="grid grid-cols-1 sm:grid-cols-2 gap-4"),
             LabelInput("Título o asunto", id="titulo", value=_v(d, "titulo"), required=True, maxlength=400),
             Div(_select("Estado", "estado", list(normativa.ESTADOS.items()), _v(d, "estado") or "vigente"),
                 LabelInput("Cotejada con el documento el (opcional)", id="verificada_en", type="date",
                            value=_v(d, "verificada_en")),
                 cls="grid grid-cols-1 sm:grid-cols-2 gap-4"),
             _select("Archivo (evidencia del repositorio, opcional)", "evidencia_id", _evidencias(m), _v(d, "evidencia_id"), "—"),
             LabelTextArea("Nota (opcional)", id="nota", value=_v(d, "nota"), rows=2),
             Div(fh.Label(fh.Input(type="checkbox", name="web", value="1", checked=bool(d.get("web")), cls="uk-checkbox"),
                          " Publicar en la web de la Carrera y del Instituto", cls="flex items-center gap-2 text-sm"),
                 P("Saldrán el tipo, el número, el título, el órgano, la fecha, el estado y el archivo o enlace. La nota no "
                   "sale nunca.", cls=TextPresets.muted_sm)),
             _botones_modal(), **{f"hx_{metodo}": url}, hx_target=f"#{ID_MODAL}", cls="space-y-4"),
        ancho="max-w-2xl")


def _datos(f, campos):
    return {k: f.get(k, "") for k in campos}


@rt(NORMAS)
def get(auth, organo: str = "", estado: str = "", q: str = ""):
    m = _marco()
    if not _ve(auth, m):
        return _no()
    lista = normativa.normas(organo, estado, q)
    r = normativa.resumen_normas()
    registra = _registra(auth, m)
    return pagina(
        "Normativa",
        Div(H2("Normativa"),
            Button(UkIcon("plus", height=14, width=14), "Registrar documento", cls=(ButtonT.primary, ButtonT.sm),
                   hx_get=f"{NORMAS}/nueva", hx_target=f"#{ID_MODAL}") if registra else "",
            cls="flex flex-wrap items-end justify-between gap-4 mb-2"),
        _pestanas("normas"),
        P("Resoluciones, reglamentos y políticas que rigen a la Carrera, con su archivo. Así las citas del informe y del "
          "plan de mejora se verifican en un solo lugar.", cls="text-sm max-w-3xl mb-2"),
        P(f"{r['n']} documentos: {r['vigentes']} vigentes, {r['con_archivo']} con archivo y {r['verificadas']} cotejados.",
          cls=TextPresets.muted_sm + " mb-4"),
        Form(Div(LabelInput("Buscar por título o número", id="q", value=q),
                 _select("Órgano", "organo", list(normativa.ORGANOS.items()), organo, "Todos"),
                 _select("Estado", "estado", list(normativa.ESTADOS.items()), estado, "Todos"),
                 Div(Button("Filtrar", type="submit", cls=(ButtonT.default, ButtonT.sm)), cls="flex items-end"),
                 cls="grid grid-cols-1 sm:grid-cols-4 gap-4"), method="get", action=NORMAS, cls="mb-4"),
        Div(Table(Thead(Tr(Th("Documento"), Th("Órgano", cls="w-44"), Th("Fecha", cls="w-28"), Th("Estado", cls="w-24"),
                           Th("Archivo", cls="w-56"), Th("", cls="w-24"))),
                  Tbody(*[Tr(Td(Div(f"{normativa.TIPOS[x['tipo']]} {x['numero'] or ''}".strip(), cls="font-medium"),
                                Div(x["titulo"], cls=TextPresets.muted_sm)),
                             Td(normativa.ORGANOS[x["organo"]]), Td(_fecha(x["fecha"])),
                             Td(insignia("Vigente", "verde") if x["estado"] == "vigente" else insignia("Derogada", "gris"),
                                insignia("Web", "azul") if x["web"] else ""),
                             Td(_enlace_evidencia(x)), _acciones(NORMAS, x, registra, "el documento")) for x in lista]),
                  cls="uk-table uk-table-divider uk-table-small text-sm table-fixed min-w-[52rem]"), cls="overflow-x-auto")
        if lista else P("No hay documentos con esos criterios.", cls=TextPresets.muted_sm),
        usuario=auth)


@rt(f"{NORMAS}/nueva")
def get(auth):
    m = _marco()
    return _form_norma(m, {}, NORMAS, "post") if _registra(auth, m) else _no()


@rt(NORMAS)
async def post(auth, sess, req):
    m = _marco()
    if not _registra(auth, m):
        return _no()
    x, errores = normativa.validar_norma(_datos(await req.form(), normativa.CAMPOS_NORMA), _validas(m))
    if errores:
        return _form_norma(m, x, NORMAS, "post", errores)
    nid = normativa.crear_norma(x, auth["id"])
    auditar(auth["id"], "registrar_norma", "norma", nid, x["titulo"][:120])
    add_toast(sess, "Documento registrado.", "success")
    return Redirect(NORMAS)


@rt(f"{NORMAS}/{{nid}}/editar")
def get(auth, nid: int):
    m, n = _marco(), normativa.norma(nid)
    if not _registra(auth, m):
        return _no()
    return _form_norma(m, n, f"{NORMAS}/{nid}", "put") if n else Response("No encontrado", status_code=404)


@rt(f"{NORMAS}/{{nid}}")
async def put(auth, sess, req, nid: int):
    m, n = _marco(), normativa.norma(nid)
    if not _registra(auth, m):
        return _no()
    if n is None:
        return Response("No encontrado", status_code=404)
    x, errores = normativa.validar_norma(_datos(await req.form(), normativa.CAMPOS_NORMA), _validas(m))
    if errores:
        return _form_norma(m, x, f"{NORMAS}/{nid}", "put", errores)
    normativa.actualizar_norma(nid, x)
    auditar(auth["id"], "editar_norma", "norma", nid, x["titulo"][:120])
    add_toast(sess, "Documento guardado.", "success")
    return Redirect(NORMAS)


@rt(f"{NORMAS}/{{nid}}")
def delete(auth, sess, nid: int):
    m, n = _marco(), normativa.norma(nid)
    if not _registra(auth, m):
        return _no()
    if n is None:
        return Response("No encontrado", status_code=404)
    normativa.eliminar_norma(nid)
    auditar(auth["id"], "eliminar_norma", "norma", nid, n["titulo"][:120])
    add_toast(sess, "Documento eliminado.", "success")
    return Redirect(NORMAS)


# --- Sesiones ---------------------------------------------------------------------------------------------------------

def _form_sesion(m, d, url, metodo, errores=()):
    return modal(
        "Sesión",
        Form(mensaje_error(*errores),
             Div(_select("Instancia", "instancia", list(normativa.INSTANCIAS.items()), _v(d, "instancia") or "comision"),
                 LabelInput("Fecha", id="fecha", type="date", value=_v(d, "fecha"), required=True),
                 cls="grid grid-cols-1 sm:grid-cols-2 gap-4"),
             LabelInput("Tema u orden del día", id="tema", value=_v(d, "tema"), required=True, maxlength=400),
             Div(*[LabelInput(f"Asisten: {t.lower()}", id=k, type="number", min="0", max="1000", value=str(_v(d, k) or 0))
                   for k, t in normativa.ESTAMENTOS.items()], cls="grid grid-cols-2 sm:grid-cols-4 gap-4"),
             P("Solo el número de personas de cada estamento: no escriba nombres.", cls=TextPresets.muted_sm),
             LabelTextArea("Acuerdos (opcional)", id="acuerdos", value=_v(d, "acuerdos"), rows=3),
             _select("Acta (evidencia del repositorio, opcional)", "evidencia_id", _evidencias(m), _v(d, "evidencia_id"), "—"),
             _botones_modal(), **{f"hx_{metodo}": url}, hx_target=f"#{ID_MODAL}", cls="space-y-4"),
        ancho="max-w-2xl")


@rt(SESIONES)
def get(auth, instancia: str = "", anio: str = ""):
    m = _marco()
    if not _ve(auth, m):
        return _no()
    lista = normativa.sesiones(instancia, anio)
    registra = _registra(auth, m)
    return pagina(
        "Sesiones y actas",
        Div(H2("Sesiones y actas"),
            Button(UkIcon("plus", height=14, width=14), "Registrar sesión", cls=(ButtonT.primary, ButtonT.sm),
                   hx_get=f"{SESIONES}/nueva", hx_target=f"#{ID_MODAL}") if registra else "",
            cls="flex flex-wrap items-end justify-between gap-4 mb-2"),
        _pestanas("sesiones"),
        P("Sesiones de la Comisión, del Consejo de Carrera y de la Asamblea, con cuántas personas de cada estamento asistieron "
          "(sin nombres), sus acuerdos y el acta. Con las del Consejo de Carrera se calcula el indicador de sesiones con "
          "representación docente y estudiantil.", cls="text-sm max-w-3xl mb-4"),
        Form(Div(_select("Instancia", "instancia", list(normativa.INSTANCIAS.items()), instancia, "Todas"),
                 LabelInput("Año", id="anio", value=anio, maxlength=4, placeholder="2026"),
                 Div(Button("Filtrar", type="submit", cls=(ButtonT.default, ButtonT.sm)), cls="flex items-end"),
                 cls="grid grid-cols-1 sm:grid-cols-4 gap-4"), method="get", action=SESIONES, cls="mb-4"),
        Div(Table(Thead(Tr(Th("Sesión"), Th("Fecha", cls="w-28"),
                           *[Th(t, cls="w-24 text-right") for t in normativa.ESTAMENTOS.values()],
                           Th("Acta", cls="w-48"), Th("", cls="w-24"))),
                  Tbody(*[Tr(Td(Div(x["tema"], cls="font-medium"),
                                Div(normativa.INSTANCIAS[x["instancia"]], cls=TextPresets.muted_sm),
                                Div(x["acuerdos"], cls=TextPresets.muted_sm) if x["acuerdos"] else ""),
                             Td(_fecha(x["fecha"])), *[Td(str(x[k]), cls="text-right") for k in normativa.ESTAMENTOS],
                             Td(_enlace_evidencia(x)), _acciones(SESIONES, x, registra, "la sesión")) for x in lista]),
                  cls="uk-table uk-table-divider uk-table-small text-sm table-fixed min-w-[60rem]"), cls="overflow-x-auto")
        if lista else P("No hay sesiones con esos criterios.", cls=TextPresets.muted_sm),
        usuario=auth)


@rt(f"{SESIONES}/nueva")
def get(auth):
    m = _marco()
    return _form_sesion(m, {}, SESIONES, "post") if _registra(auth, m) else _no()


@rt(SESIONES)
async def post(auth, sess, req):
    m = _marco()
    if not _registra(auth, m):
        return _no()
    x, errores = normativa.validar_sesion(_datos(await req.form(), normativa.CAMPOS_SESION), _validas(m))
    if errores:
        return _form_sesion(m, x, SESIONES, "post", errores)
    sid = normativa.crear_sesion(x, auth["id"])
    auditar(auth["id"], "registrar_sesion", "sesion_calidad", sid, x["tema"][:120])
    add_toast(sess, "Sesión registrada.", "success")
    return Redirect(SESIONES)


@rt(f"{SESIONES}/{{sid}}/editar")
def get(auth, sid: int):
    m, s = _marco(), normativa.sesion(sid)
    if not _registra(auth, m):
        return _no()
    return _form_sesion(m, s, f"{SESIONES}/{sid}", "put") if s else Response("No encontrada", status_code=404)


@rt(f"{SESIONES}/{{sid}}")
async def put(auth, sess, req, sid: int):
    m, s = _marco(), normativa.sesion(sid)
    if not _registra(auth, m):
        return _no()
    if s is None:
        return Response("No encontrada", status_code=404)
    x, errores = normativa.validar_sesion(_datos(await req.form(), normativa.CAMPOS_SESION), _validas(m))
    if errores:
        return _form_sesion(m, x, f"{SESIONES}/{sid}", "put", errores)
    normativa.actualizar_sesion(sid, x)
    auditar(auth["id"], "editar_sesion", "sesion_calidad", sid, x["tema"][:120])
    add_toast(sess, "Sesión guardada.", "success")
    return Redirect(SESIONES)


@rt(f"{SESIONES}/{{sid}}")
def delete(auth, sess, sid: int):
    m, s = _marco(), normativa.sesion(sid)
    if not _registra(auth, m):
        return _no()
    if s is None:
        return Response("No encontrada", status_code=404)
    normativa.eliminar_sesion(sid)
    auditar(auth["id"], "eliminar_sesion", "sesion_calidad", sid, s["tema"][:120])
    add_toast(sess, "Sesión eliminada.", "success")
    return Redirect(SESIONES)
