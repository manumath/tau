"""Capacitación del personal (PLAN §57, etapa 8): la registran la Dirección de Carrera y Gestión de datos; la ven quienes
ven el marco de calidad. Cada académico registra además las suyas en «Mis capacitaciones», que quedan por revisar."""
import base64
from datetime import date

import fasthtml.common as fh
from fasthtml.common import (A, APIRouter, Code, Div, FileResponse, Option, P, Redirect, Response, Select, Span, Table, Tbody, Td, Th,
                             Thead, Tr, UploadFile)
from fasthtml.toaster import add_toast
from monsterui.all import H2, H3, Button, ButtonT, Card, Form, Input, Label, LabelInput, LabelT, TextPresets, UkIcon

from app.calidad import capacitacion, evidencias, importar_capacitacion, marco
from app.calidad.rutas.mejora import _botones_modal, _fecha, _select
from app.comun import formato, unidades
from app.comun.componentes.layout import ID_MODAL, aviso_privacidad, mensaje_error, modal, pagina
from app.comun.componentes.registros import insignia
from app.comun.db import auditar

rt = APIRouter()
BASE = "/calidad/capacitacion"


def _marco():
    return marco.de_unidad(unidades.carrera())


def _no():
    return Response("No autorizado", status_code=403)


def _registra(auth, m):
    return marco.puede(auth, "registrar_capacitacion", m)


@rt(BASE)
def get(auth, anio: str = ""):
    m = _marco()
    if not marco.puede(auth, "ver_marco_calidad", m):
        return _no()
    hoy = date.today().year
    a = int(anio) if anio.isdigit() and 2000 <= int(anio) <= hoy else hoy
    r = capacitacion.resumen(a)
    lista = capacitacion.listar(a)
    registra = _registra(auth, m)
    return pagina(
        "Capacitación",
        Div(Div(H2("Capacitación del personal"), P(f"Año {a}", cls=TextPresets.muted_sm)),
            Div(Form(Select(*[Option(str(x), value=str(x), selected=x == a) for x in range(hoy, hoy - 15, -1)],
                            name="anio", aria_label="Año", cls="uk-select uk-form-small w-28"),
                     Button("Ver", type="submit", cls=(ButtonT.default, ButtonT.sm)), method="get", action=BASE,
                     cls="flex gap-2"),
                Button(UkIcon("file-up", height=14, width=14), "Importar CSV", cls=(ButtonT.default, ButtonT.sm),
                       hx_get=f"{BASE}/importar", hx_target=f"#{ID_MODAL}") if registra else "",
                Button(UkIcon("plus", height=14, width=14), "Registrar capacitación", cls=(ButtonT.primary, ButtonT.sm),
                       hx_get=f"{BASE}/nueva", hx_target=f"#{ID_MODAL}") if registra else "",
                cls="flex flex-wrap items-center gap-2"),
            cls="flex flex-wrap items-end justify-between gap-4 mb-4"),
        P("Cursos, talleres, diplomados y pasantías de formación que concluyó el personal académico de la Carrera. Cada uno "
          "cuenta en el año en que concluyó. Alimenta el indicador «Personal capacitado».", cls="text-sm max-w-3xl mb-4"),
        Div(*[Card(Div(str(v), cls="text-2xl font-semibold"), Div(t, cls=TextPresets.muted_sm), cls="text-center")
              for v, t in ((f"{r['capacitados']} de {r['vinculados']}", "académicos vinculados se capacitaron"),
                           (r["cursos"], "capacitaciones"), (r["horas"], "horas en total"))],
            cls="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-6"),
        _por_revisar() if registra else "",
        Div(Table(Thead(Tr(Th("Persona", cls="w-48"), Th("Capacitación"), Th("Área", cls="w-40"), Th("Horas", cls="w-16 text-right"),
                           Th("Concluyó", cls="w-24"), Th("", cls="w-24"))),
                  Tbody(*[Tr(Td(f"{c['apellidos']}, {c['nombres']}"),
                             Td(Div(c["titulo"], cls="font-medium"), Div(c["institucion"] or "", cls=TextPresets.muted_sm),
                                A(UkIcon("folder-open", height=12, width=12), f" {c['evidencia_titulo']}",
                                  href=f"/calidad/evidencias/{c['evidencia_id']}", cls="text-xs text-primary hover:underline")
                                if c["evidencia_id"] else ""),
                             Td(capacitacion.AREAS[c["area"]]), Td(str(c["horas"] or "—"), cls="text-right"),
                             Td(_fecha(c["fecha_fin"])),
                             Td(Div(Button(UkIcon("pencil", height=12, width=12), cls=(ButtonT.ghost, ButtonT.xs),
                                           aria_label="Editar", title="Editar", hx_get=f"{BASE}/{c['id']}/editar",
                                           hx_target=f"#{ID_MODAL}"),
                                    Button(UkIcon("trash-2", height=12, width=12), cls=(ButtonT.ghost, ButtonT.xs),
                                           aria_label="Quitar", title="Quitar", hx_delete=f"{BASE}/{c['id']}",
                                           hx_target="body", hx_confirm="¿Quitar esta capacitación?"),
                                    cls="flex justify-end") if registra else ""))
                          for c in lista]),
                  cls="uk-table uk-table-divider uk-table-small text-sm table-fixed min-w-[48rem]"), cls="overflow-x-auto")
        if lista else P(Span(f"No hay capacitaciones concluidas en {a}."), cls=TextPresets.muted_sm),
        usuario=auth)


def _por_revisar():
    pend = capacitacion.listar(estado="pendiente")
    if not pend:
        return ""
    return Card(
        H3(f"Por revisar ({len(pend)})", cls="text-base font-semibold"),
        P("Registradas por cada persona. No cuentan hasta que las apruebe.", cls=(TextPresets.muted_sm, "mb-2")),
        *[Div(Div(Div(f"{c['apellidos']}, {c['nombres']} · {c['titulo']}", cls="text-sm font-medium"),
                  Div(" · ".join(x for x in (c["institucion"], capacitacion.AREAS[c["area"]],
                                             f"{c['horas']} horas" if c["horas"] else "",
                                             f"concluyó el {formato.fecha(c['fecha_fin'])}") if x), cls=TextPresets.muted_sm),
                  _enlace_certificado(c, BASE) or Div("Sin certificado", cls=TextPresets.muted_sm)),
              Div(Form(Button("Aprobar", type="submit", cls=(ButtonT.primary, ButtonT.sm)), method="post",
                       action=f"{BASE}/{c['id']}/aprobar"),
                  Button("Rechazar", cls=(ButtonT.default, ButtonT.sm), hx_get=f"{BASE}/{c['id']}/rechazar",
                         hx_target=f"#{ID_MODAL}"), cls="flex gap-2"),
              cls="flex flex-wrap items-center justify-between gap-3 py-2 border-t border-border") for c in pend],
        cls="mb-6")


def _form(m, d, url, metodo, errores=(), propia=False):
    def v(k):
        return d.get(k) if d.get(k) is not None else ""
    gente = [] if propia else [(p["id"], f"{p['apellidos']}, {p['nombres']}") for p in capacitacion.personas()]
    evs = [] if propia else [(e["id"], e["titulo"]) for e in evidencias.listar(m["id"])]
    return modal(
        "Capacitación",
        Form(mensaje_error(*errores),
             "" if propia else _select("Persona", "usuario_id", gente, v("usuario_id"), "—"),
             LabelInput("Capacitación", id="titulo", value=v("titulo"), required=True, maxlength=300),
             Div(LabelInput("Institución que la dictó (opcional)", id="institucion", value=v("institucion"), maxlength=300),
                 _select("Área", "area", list(capacitacion.AREAS.items()), v("area") or "disciplinar"),
                 cls="grid grid-cols-1 sm:grid-cols-2 gap-4"),
             Div(LabelInput("Inicio", id="fecha_inicio", type="date", value=v("fecha_inicio"), required=True),
                 LabelInput("Concluyó", id="fecha_fin", type="date", value=v("fecha_fin"), required=True),
                 LabelInput("Horas (opcional)", id="horas", type="number", min=1, max=2000, value=v("horas")),
                 cls="grid grid-cols-1 sm:grid-cols-3 gap-4"),
             "" if propia else _select("Certificado (evidencia del repositorio, opcional)", "evidencia_id", evs,
                                       v("evidencia_id"), "—"),
             _campo_certificado(d) if propia else "",
             aviso_privacidad("capacitacion") if propia else "",
             _botones_modal("Enviar a revisión") if propia else _botones_modal(), **{f"hx_{metodo}": url}, hx_target=f"#{ID_MODAL}", cls="space-y-4", hx_encoding="multipart/form-data" if propia else None),
        ancho="max-w-2xl")


def _campo_certificado(d):
    return Div(fh.Label("Certificado (opcional)", fr="archivo", cls="uk-form-label"),
               fh.Input(type="file", id="archivo", name="archivo", accept=".pdf,.png,.jpg,.jpeg", cls="uk-input"),
               P(("Ya adjuntó uno; si elige otro, lo reemplaza. " if d.get("evidencia_id") else "")
                 + "PDF, PNG o JPG, hasta 20 MB.", cls=TextPresets.muted_sm), cls="space-y-1")


async def _certificado(f):
    """(nombre, contenido, errores) del archivo del formulario; sin archivo, contenido vacío."""
    archivo = f.get("archivo")
    if not (hasattr(archivo, "filename") and archivo.filename):
        return "", b"", []
    contenido = await archivo.read(evidencias.MAX_BYTES + 1)
    return archivo.filename, contenido, [f"Certificado: {e}" for e in evidencias.validar_archivo(archivo.filename, contenido)]


def _descarga(c):
    e = evidencias.obtener(c["evidencia_id"]) if c and c["evidencia_id"] else None
    if not e or not e["archivo"] or not evidencias.ruta(e).exists():
        return Response("No encontrado", status_code=404)
    return FileResponse(evidencias.ruta(e), media_type=e["mime"], filename=e["nombre_archivo"])


def _enlace_certificado(c, base):
    return Div(A(UkIcon("paperclip", height=12, width=12), "Ver certificado", href=f"{base}/{c['id']}/certificado",
                 cls="inline-flex items-center gap-1 text-xs text-primary hover:underline")) if c["evidencia_id"] else ""


def _datos(f):
    return {k: f.get(k, "") for k in capacitacion.CAMPOS}


def _validos(m):
    return {e["id"] for e in evidencias.listar(m["id"])}


@rt(f"{BASE}/nueva")
def get(auth):
    m = _marco()
    return _form(m, {}, BASE, "post") if _registra(auth, m) else _no()


@rt(BASE)
async def post(auth, sess, req):
    m = _marco()
    if not _registra(auth, m):
        return _no()
    x, errores = capacitacion.validar(_datos(await req.form()), _validos(m))
    if errores:
        return _form(m, x, BASE, "post", errores)
    cid = capacitacion.crear(x, auth["id"])
    auditar(auth["id"], "registrar_capacitacion", "capacitacion", cid, x["titulo"])
    add_toast(sess, "Capacitación registrada.", "success")
    return Redirect(f"{BASE}?anio={x['fecha_fin'][:4]}")


@rt(f"{BASE}/{{cid}}/editar")
def get(auth, cid: int):
    m, c = _marco(), capacitacion.obtener(cid)
    if not _registra(auth, m):
        return _no()
    return _form(m, c, f"{BASE}/{cid}", "put") if c else Response("No encontrada", status_code=404)


@rt(f"{BASE}/{{cid}}")
async def put(auth, sess, req, cid: int):
    m, c = _marco(), capacitacion.obtener(cid)
    if not _registra(auth, m):
        return _no()
    if c is None:
        return Response("No encontrada", status_code=404)
    x, errores = capacitacion.validar(_datos(await req.form()), _validos(m))
    if errores:
        return _form(m, x, f"{BASE}/{cid}", "put", errores)
    capacitacion.actualizar(cid, x)
    auditar(auth["id"], "editar_capacitacion", "capacitacion", cid, x["titulo"])
    add_toast(sess, "Capacitación guardada.", "success")
    return Redirect(f"{BASE}?anio={x['fecha_fin'][:4]}")


@rt(f"{BASE}/{{cid}}")
def delete(auth, sess, cid: int):
    m, c = _marco(), capacitacion.obtener(cid)
    if not _registra(auth, m):
        return _no()
    if c is None:
        return Response("No encontrada", status_code=404)
    capacitacion.eliminar(cid)
    auditar(auth["id"], "quitar_capacitacion", "capacitacion", cid, c["titulo"])
    add_toast(sess, "Capacitación quitada.", "success")
    return Redirect(f"{BASE}?anio={c['fecha_fin'][:4]}")


# --- Revisión de lo que registra cada persona ------------------------------------------------------------------

@rt(f"{BASE}/{{cid}}/aprobar")
def post(auth, sess, cid: int):
    m, c = _marco(), capacitacion.obtener(cid)
    if not _registra(auth, m):
        return _no()
    if c is None:
        return Response("No encontrada", status_code=404)
    errores = capacitacion.resolver(c, True, auth["id"])
    if not errores:
        auditar(auth["id"], "aprobar_capacitacion", "capacitacion", cid, c["titulo"])
    add_toast(sess, errores[0] if errores else "Capacitación aprobada.", "error" if errores else "success")
    return Redirect(BASE)


def _form_rechazar(c, errores=()):
    return modal("Rechazar la capacitación",
                 Form(mensaje_error(*errores), P(c["titulo"], cls="text-sm font-medium"),
                      LabelInput("Motivo (lo verá la persona)", id="motivo", required=True, maxlength=500),
                      _botones_modal("Rechazar"), hx_post=f"{BASE}/{c['id']}/rechazar", hx_target=f"#{ID_MODAL}",
                      cls="space-y-4"))


@rt(f"{BASE}/{{cid}}/rechazar")
def get(auth, cid: int):
    m, c = _marco(), capacitacion.obtener(cid)
    if not _registra(auth, m):
        return _no()
    return _form_rechazar(c) if c else Response("No encontrada", status_code=404)


@rt(f"{BASE}/{{cid}}/rechazar")
def post(auth, sess, cid: int, motivo: str = ""):
    m, c = _marco(), capacitacion.obtener(cid)
    if not _registra(auth, m):
        return _no()
    if c is None:
        return Response("No encontrada", status_code=404)
    errores = capacitacion.resolver(c, False, auth["id"], motivo)
    if errores:
        return _form_rechazar(c, errores)
    auditar(auth["id"], "rechazar_capacitacion", "capacitacion", cid, c["titulo"])
    add_toast(sess, "Capacitación rechazada; se avisó a la persona.", "success")
    return Redirect(BASE)


@rt(f"{BASE}/{{cid}}/certificado")
def get(auth, cid: int):
    if not _registra(auth, _marco()):
        return _no()
    return _descarga(capacitacion.obtener(cid))


# --- Mis capacitaciones: siempre las de quien ingresó --------------------------------------------------------------

_TONOS = {"pendiente": "ambar", "aprobada": "verde", "rechazada": "rojo"}


def _mia(auth, cid: int):
    """(capacitación propia que aún se puede cambiar, None) o (None, error)."""
    c = capacitacion.obtener(cid)
    if not auth["es_investigador"]:
        return None, _no()
    if not c or c["usuario_id"] != auth["id"]:
        return None, Response("No encontrada", status_code=404)
    if c["estado"] == "aprobada":
        return None, _no()
    return c, None


@rt(capacitacion.MIA)
def get(auth):
    if not auth["es_investigador"]:
        return _no()
    lista = capacitacion.listar(usuario=auth["id"], estado=None)
    return pagina(
        "Mis capacitaciones",
        Div(H2("Mis capacitaciones"),
            Button(UkIcon("plus", height=14, width=14), "Registrar capacitación", cls=(ButtonT.primary, ButtonT.sm),
                   hx_get=f"{capacitacion.MIA}/nueva", hx_target=f"#{ID_MODAL}"),
            cls="flex flex-wrap items-end justify-between gap-4 mb-4"),
        P("Cursos, talleres, diplomados y pasantías que concluyó. La Dirección los revisa antes de que cuenten; puede "
          "adjuntar el certificado.", cls="text-sm max-w-3xl mb-4"),
        Div(*[Card(Div(Div(c["titulo"], cls="font-medium"), insignia(capacitacion.ESTADOS[c["estado"]], _TONOS[c["estado"]]),
                       cls="flex items-start justify-between gap-2"),
                   P(" · ".join(x for x in (c["institucion"], capacitacion.AREAS[c["area"]],
                                            f"{c['horas']} horas" if c["horas"] else "",
                                            f"concluyó el {formato.fecha(c['fecha_fin'])}") if x), cls=TextPresets.muted_sm),
                   _enlace_certificado(c, capacitacion.MIA),
                   P(f"Motivo del rechazo: {c['motivo']}", cls="text-sm") if c["estado"] == "rechazada" else "",
                   Div(Button("Corregir", cls=(ButtonT.default, ButtonT.sm), hx_get=f"{capacitacion.MIA}/{c['id']}/editar",
                              hx_target=f"#{ID_MODAL}"),
                       Button("Quitar", cls=(ButtonT.ghost, ButtonT.sm), hx_delete=f"{capacitacion.MIA}/{c['id']}",
                              hx_target="body", hx_confirm="¿Quitar esta capacitación?"), cls="flex gap-2")
                   if c["estado"] != "aprobada" else "", cls="space-y-2") for c in lista], cls="space-y-3")
        if lista else P("Aún no registró ninguna capacitación.", cls=TextPresets.muted_sm),
        usuario=auth)


@rt(f"{capacitacion.MIA}/nueva")
def get(auth):
    if not auth["es_investigador"]:
        return _no()
    return _form(_marco(), {}, capacitacion.MIA, "post", propia=True)


@rt(capacitacion.MIA)
async def post(auth, sess, req):
    if not auth["es_investigador"]:
        return _no()
    f, m = await req.form(), _marco()
    x, errores = capacitacion.validar(_datos(f) | {"evidencia_id": ""}, set(), propia=auth["id"])
    nombre, contenido, err = await _certificado(f)
    if errores + err:
        return _form(m, x, capacitacion.MIA, "post", errores + err, propia=True)
    cid = capacitacion.crear(x, auth["id"], "pendiente")
    if contenido:
        capacitacion.adjuntar_certificado(capacitacion.obtener(cid), m["id"], nombre, contenido)
    auditar(auth["id"], "enviar_capacitacion", "capacitacion", cid, x["titulo"])
    add_toast(sess, "Enviada a revisión.", "success")
    return Redirect(capacitacion.MIA)


@rt(f"{capacitacion.MIA}/{{cid}}/certificado")
def get(auth, cid: int):
    c = capacitacion.obtener(cid)
    if not auth["es_investigador"] or not c or c["usuario_id"] != auth["id"]:
        return Response("No encontrado", status_code=404)
    return _descarga(c)


@rt(f"{capacitacion.MIA}/{{cid}}/editar")
def get(auth, cid: int):
    c, error = _mia(auth, cid)
    return error or _form(_marco(), c, f"{capacitacion.MIA}/{cid}", "put", propia=True)


@rt(f"{capacitacion.MIA}/{{cid}}")
async def put(auth, sess, req, cid: int):
    c, error = _mia(auth, cid)
    if error:
        return error
    f, m = await req.form(), _marco()
    x, errores = capacitacion.validar(_datos(f) | {"evidencia_id": ""}, set(), propia=auth["id"])
    nombre, contenido, err = await _certificado(f)
    x["evidencia_id"] = c["evidencia_id"]
    if errores + err:
        return _form(m, x, f"{capacitacion.MIA}/{cid}", "put", errores + err, propia=True)
    capacitacion.reenviar(cid, x)
    if contenido:
        capacitacion.adjuntar_certificado(capacitacion.obtener(cid), m["id"], nombre, contenido)
    auditar(auth["id"], "enviar_capacitacion", "capacitacion", cid, x["titulo"])
    add_toast(sess, "Enviada a revisión.", "success")
    return Redirect(capacitacion.MIA)


@rt(f"{capacitacion.MIA}/{{cid}}")
def delete(auth, sess, cid: int):
    c, error = _mia(auth, cid)
    if error:
        return error
    capacitacion.quitar_certificado(c)
    capacitacion.eliminar(cid)
    auditar(auth["id"], "quitar_capacitacion", "capacitacion", cid, c["titulo"])
    add_toast(sess, "Capacitación quitada.", "success")
    return Redirect(capacitacion.MIA)


# --- Carga por CSV (PLAN §61) -------------------------------------------------------------------------------

def _form_importar(errores=()):
    return modal(
        "Importar capacitaciones",
        Form(mensaje_error(*errores),
             P("Suba un CSV con una fila por persona y capacitación: ", Code("email"), ", ", Code("titulo"), ", ",
               Code("area"), " (disciplinar, pedagógica, investigación, gestión, IA u otra) y, si los tiene, ",
               Code("institucion"), ", ", Code("horas"), ", ", Code("fecha_inicio"), " y ", Code("fecha_fin"), ".",
               cls="text-sm"),
             P("Si solo conoce el año, use la columna ", Code("anio"), ": la capacitación se registra como concluida el "
               "31 de diciembre de ese año. Lo que ya está registrado se omite. Primero verá una vista previa.",
               cls=TextPresets.muted_sm),
             A(UkIcon("download", height=14, width=14), "Descargar plantilla", href=f"{BASE}/importar/plantilla",
               cls="inline-flex items-center gap-1 text-sm text-primary hover:underline"),
             Input(type="file", name="archivo", accept=".csv,text/csv", required=True, aria_label="Archivo CSV"),
             Div(Button("Cancelar", type="button", cls=ButtonT.ghost, data_accion="cerrar-modal"),
                 Button("Revisar", type="submit", cls=ButtonT.primary), cls="flex justify-end gap-2"),
             hx_post=f"{BASE}/importar/revisar", hx_encoding="multipart/form-data", hx_target=f"#{ID_MODAL}",
             cls="space-y-4"),
        ancho="max-w-2xl")


@rt(f"{BASE}/importar")
def get(auth):
    return _form_importar() if _registra(auth, _marco()) else _no()


@rt(f"{BASE}/importar/plantilla")
def get(auth):
    if not _registra(auth, _marco()):
        return _no()
    return Response(importar_capacitacion.PLANTILLA.encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="plantilla-capacitacion.csv"'})


@rt(f"{BASE}/importar/revisar")
async def post(auth, archivo: UploadFile = None):
    if not _registra(auth, _marco()):
        return _no()
    if archivo is None or not archivo.filename:
        return _form_importar(["Seleccione un archivo."])
    contenido = await archivo.read(importar_capacitacion.MAX_BYTES + 1)
    filas, errores = importar_capacitacion.leer(contenido)
    if not filas:
        return _form_importar(errores)
    nuevas = sum(f["estado"] == "nueva" for f in filas)
    insignias = {"nueva": ("Nueva", LabelT.primary), "existe": ("Ya registrada", LabelT.secondary),
                 "error": ("Error", LabelT.destructive)}
    return modal(
        "Vista previa de las capacitaciones",
        P(f"{nuevas} nueva(s) · {sum(f['estado'] == 'existe' for f in filas)} ya registrada(s) · "
          f"{sum(f['estado'] == 'error' for f in filas)} con errores, se omiten.", cls="text-sm font-medium mb-3"),
        Div(Table(Thead(Tr(Th("Fila", cls="w-12"), Th("Persona"), Th("Capacitación"), Th("Concluyó", cls="w-24"),
                           Th("Resultado"))),
                  Tbody(*[Tr(Td(str(f["linea"])), Td(f["nombre"] or f["email"]), Td(f["titulo"]),
                             Td(_fecha(f["datos"]["fecha_fin"]) if f["datos"] else "—"),
                             Td(Label(insignias[f["estado"]][0], cls=insignias[f["estado"]][1]),
                                P(f["mensaje"], cls="text-sm") if f["mensaje"] else ""))
                          for f in filas]),
                  cls="uk-table uk-table-divider uk-table-small text-sm"),
            cls="max-h-96 overflow-y-auto border border-border rounded-md mb-4"),
        Form(Input(type="hidden", name="contenido", value=base64.b64encode(contenido).decode()),
             Div(Button("Cancelar", type="button", cls=ButtonT.ghost, data_accion="cerrar-modal"),
                 Button(f"Registrar {nuevas} capacitación(es)", type="submit", cls=ButtonT.primary, disabled=not nuevas),
                 cls="flex justify-end gap-2"),
             hx_post=f"{BASE}/importar/confirmar", hx_target=f"#{ID_MODAL}"),
        ancho="max-w-4xl")


@rt(f"{BASE}/importar/confirmar")
def post(auth, sess, contenido: str = ""):
    if not _registra(auth, _marco()):
        return _no()
    try:
        datos = base64.b64decode(contenido, validate=True)
    except ValueError:
        return _form_importar(["No se pudo leer el archivo. Súbalo otra vez."])
    filas, _ = importar_capacitacion.leer(datos)
    n = importar_capacitacion.aplicar(filas, auth["id"])
    add_toast(sess, f"Se registraron {n} capacitación(es).", "success")
    return Redirect(BASE)
