"""Personal administrativo (PLAN §75, etapa 4): lo registran y lo ven la Dirección de Carrera y Gestión de datos. Son datos
personales (nombre y correo): el formulario lleva el aviso de privacidad."""
from fasthtml.common import APIRouter, Div, P, Redirect, Response, Span, Table, Tbody, Td, Th, Thead, Tr
from fasthtml.toaster import add_toast
from monsterui.all import H2, Button, ButtonT, Card, Form, LabelInput, TextPresets, UkIcon

from app.calidad import administrativos
from app.comun import permisos, vinculos
from app.comun.componentes.layout import ID_MODAL, aviso_privacidad, mensaje_error, modal, pagina
from app.comun.componentes.registros import insignia
from app.comun.db import auditar

rt = APIRouter()
BASE = "/calidad/administrativos"


def _puede(auth) -> bool:
    return permisos.puede(auth, "registrar_administrativos", vinculos.carrera())


def _no():
    return Response("No autorizado", status_code=403)


@rt(BASE)
def get(auth):
    if not _puede(auth):
        return _no()
    lista = administrativos.listar()
    return pagina(
        "Personal administrativo",
        Div(H2("Personal administrativo"),
            Button(UkIcon("plus", height=14, width=14), "Registrar persona", cls=(ButtonT.primary, ButtonT.sm),
                   hx_get=f"{BASE}/nuevo", hx_target=f"#{ID_MODAL}"),
            cls="flex flex-wrap items-end justify-between gap-4 mb-2"),
        P("Funcionarios de la Carrera que reciben, por enlace a su correo y sin cuenta, las encuestas dirigidas a "
          "«Personal administrativo» (Estudiantes → Encuestas). Solo los activos las reciben.",
          cls=(TextPresets.muted_sm, "max-w-3xl mb-6")),
        Card(Div(Table(
            Thead(Tr(Th("Persona"), Th("Cargo"), Th("Correo"), Th("Estado"), Th(""))),
            Tbody(*[Tr(Td(f"{a['nombres']} {a['apellidos']}", cls="font-medium"), Td(a["cargo"] or "—"),
                       Td(a["email"], cls="text-sm"),
                       Td(insignia("Activo", "verde") if a["activo"] else insignia("Inactivo", "gris")),
                       Td(Div(Button("Editar", cls=(ButtonT.ghost, ButtonT.xs), hx_get=f"{BASE}/{a['id']}/editar",
                                     hx_target=f"#{ID_MODAL}"),
                              Button("Desactivar" if a["activo"] else "Activar", cls=(ButtonT.ghost, ButtonT.xs),
                                     hx_post=f"{BASE}/{a['id']}/activo", hx_target="body"),
                              cls="flex gap-1 justify-end"))) for a in lista]) if lista else
            Tbody(Tr(Td(Span("Aún no hay personal registrado.", cls=TextPresets.muted_sm), colspan=5, cls="text-center py-6"))),
            cls="uk-table uk-table-divider uk-table-small text-sm"), cls="overflow-x-auto")),
        usuario=auth)


def _form(d, url, metodo, errores=()):
    def v(k):
        return d.get(k) or ""
    return modal(
        "Personal administrativo",
        Form(mensaje_error(*errores),
             Div(LabelInput("Nombres", id="nombres", value=v("nombres"), required=True, maxlength=100),
                 LabelInput("Apellidos", id="apellidos", value=v("apellidos"), required=True, maxlength=100),
                 cls="grid grid-cols-1 sm:grid-cols-2 gap-4"),
             Div(LabelInput("Correo", id="email", type="email", value=v("email"), required=True),
                 LabelInput("Cargo (opcional)", id="cargo", value=v("cargo"), maxlength=200),
                 cls="grid grid-cols-1 sm:grid-cols-2 gap-4"),
             aviso_privacidad("administrativos"),
             Div(Button("Cancelar", type="button", cls=ButtonT.ghost, data_accion="cerrar-modal"),
                 Button("Guardar", type="submit", cls=ButtonT.primary), cls="flex justify-end gap-2"),
             **{f"hx_{metodo}": url}, hx_target=f"#{ID_MODAL}", cls="space-y-4"))


def _datos(f):
    return {k: f.get(k, "") for k in ("nombres", "apellidos", "email", "cargo")}


@rt(f"{BASE}/nuevo")
def get(auth):
    return _form({}, BASE, "post") if _puede(auth) else _no()


@rt(BASE)
async def post(auth, sess, req):
    if not _puede(auth):
        return _no()
    x, errores = administrativos.validar(_datos(await req.form()))
    if errores:
        return _form(x, BASE, "post", errores)
    aid = administrativos.crear(x, auth["id"])
    auditar(auth["id"], "registrar_administrativo", "administrativo", aid, f"{x['apellidos']}, {x['nombres']}")
    add_toast(sess, "Persona registrada.", "success")
    return Redirect(BASE)


@rt(f"{BASE}/{{aid}}/editar")
def get(auth, aid: int):
    a = administrativos.obtener(aid)
    if not _puede(auth):
        return _no()
    return _form(a, f"{BASE}/{aid}", "put") if a else Response("No encontrada", status_code=404)


@rt(f"{BASE}/{{aid}}")
async def put(auth, sess, req, aid: int):
    a = administrativos.obtener(aid)
    if not _puede(auth):
        return _no()
    if a is None:
        return Response("No encontrada", status_code=404)
    x, errores = administrativos.validar(_datos(await req.form()), aid)
    if errores:
        return _form(x, f"{BASE}/{aid}", "put", errores)
    administrativos.actualizar(a, x)
    auditar(auth["id"], "editar_administrativo", "administrativo", aid, f"{x['apellidos']}, {x['nombres']}")
    add_toast(sess, "Datos guardados.", "success")
    return Redirect(BASE)


@rt(f"{BASE}/{{aid}}/activo")
def post(auth, sess, aid: int):
    a = administrativos.obtener(aid)
    if not _puede(auth):
        return _no()
    if a is None:
        return Response("No encontrada", status_code=404)
    activo = administrativos.cambiar_activo(a)
    auditar(auth["id"], "activar_administrativo" if activo else "desactivar_administrativo", "administrativo", aid,
            f"{a['apellidos']}, {a['nombres']}")
    add_toast(sess, "Persona activada." if activo else "Persona desactivada: ya no recibirá encuestas.", "success")
    return Redirect(BASE)
