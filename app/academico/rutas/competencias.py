"""Perfil de egreso y competencias de un plan, con la matriz competencia × asignatura (PLAN §75, etapa 6). Lo ve quien ve el
plan; solo quienes elaboran planes lo editan, y solo si el plan no está cerrado."""
import fasthtml.common as fh
from fasthtml.common import A, APIRouter, Div, Input, Option, P, Response, Select, Span, Textarea
from fasthtml.toaster import add_toast
from monsterui.all import H2, H3, Button, ButtonT, Card, TextPresets, UkIcon

from app.academico import competencias, planes
from app.comun import permisos
from app.comun.componentes.layout import CERRAR, ID_MODAL, campo, cerrar_modal, mensaje_error, modal, pagina
from app.comun.componentes.registros import insignia

rt = APIRouter()
BASE = "/docencia/planes"


def _plan(auth, pid):
    """(plan, None) o (None, respuesta de error): lo ve quien ve el plan."""
    p = planes.obtener(pid)
    if not p or not planes.puede_ver(p, auth):
        return None, Response("No encontrado", status_code=404)
    return p, None


def _editable(auth, pid):
    """(plan, None) o (None, error): solo quienes elaboran planes, y no en un plan cerrado."""
    if not permisos.puede(auth, "elaborar_planes"):
        return None, Response("No autorizado", status_code=403)
    p = planes.obtener(pid)
    if not p or p["estado"] == "cerrado":
        return None, Response("No encontrado", status_code=404)
    return p, None


def _celda(pid, c, a, nivel, editable):
    if not editable:
        return fh.Td(competencias.NIVELES.get(nivel, "—"), cls="text-sm text-center", id=f"celda-{c['id']}-{a['id']}")
    return fh.Td(Select(Option("—", value="", selected=not nivel),
                        *[Option(t, value=k, selected=k == nivel) for k, t in competencias.NIVELES.items()],
                        name="nivel", cls="uk-select text-sm py-0", hx_post=f"{BASE}/{pid}/competencias/nivel",
                        hx_vals=f'{{"c": {c["id"]}, "a": {a["id"]}}}', hx_trigger="change",
                        hx_target="#cobertura-competencias", hx_swap="outerHTML",
                        aria_label=f"Nivel de {a['sigla']} en {c['codigo']}"),
                 cls="p-1", id=f"celda-{c['id']}-{a['id']}")


def _cobertura(pid):
    cob = competencias.cobertura(pid)
    if not cob["competencias"]:
        return Div(id="cobertura-competencias")
    avisos = []
    if cob["sin_asignatura"]:
        avisos.append(insignia(f"{len(cob['sin_asignatura'])} sin asignatura: " +
                               ", ".join(c["codigo"] for c in cob["sin_asignatura"]), "ambar", icono="circle-alert"))
    if cob["sin_logro"]:
        avisos.append(insignia(f"{len(cob['sin_logro'])} sin nivel logrado: " +
                               ", ".join(c["codigo"] for c in cob["sin_logro"]), "ambar", icono="circle-alert"))
    return Div(insignia(f"{cob['vinculadas']} de {cob['asignaturas']} asignaturas vinculadas", "azul", icono="link"),
               *avisos, cls="flex flex-wrap gap-2 mb-3", id="cobertura-competencias")


def _matriz(pid, editable):
    comps, asigs, nv = competencias.listar(pid), competencias.asignaturas_del_plan(pid), competencias.niveles(pid)
    if not comps:
        return P("Aún no hay competencias. Agregue la primera para armar la matriz.", cls=TextPresets.muted_sm)
    if not asigs:
        return P("El plan aún no tiene asignaturas en su malla.", cls=TextPresets.muted_sm)
    cabecera = fh.Tr(fh.Th("Asignatura"), *[fh.Th(c["codigo"], title=c["enunciado"], cls="text-center") for c in comps])
    filas = [fh.Tr(fh.Td(Span(a["sigla"], cls="font-mono text-sm"), Span(f" {a['nombre']}", cls=TextPresets.muted_sm),
                         cls="whitespace-nowrap"),
                   *[_celda(pid, c, a, nv.get((c["id"], a["id"])), editable) for c in comps]) for a in asigs]
    return Div(fh.Table(fh.Thead(cabecera), fh.Tbody(*filas), cls="uk-table uk-table-small uk-table-divider"),
               cls="overflow-x-auto")


def _lista(pid, editable):
    comps = competencias.listar(pid)
    if not comps:
        return P("Aún no hay competencias.", cls=TextPresets.muted_sm)
    return fh.Ul(*[fh.Li(Span(c["codigo"], cls="font-mono text-sm font-semibold"), Span(c["enunciado"], cls="text-sm flex-1"),
                         insignia(competencias.TIPOS[c["tipo"]], "gris"),
                         *([Button(UkIcon("pencil", height=14, width=14), hx_get=f"{BASE}/{pid}/competencias/{c['id']}",
                                   hx_target=f"#{ID_MODAL}", hx_swap="innerHTML", cls=(ButtonT.ghost, ButtonT.xs),
                                   aria_label=f"Editar {c['codigo']}"),
                           Button(UkIcon("trash-2", height=14, width=14),
                                  hx_post=f"{BASE}/{pid}/competencias/{c['id']}/quitar",
                                  hx_confirm=f"¿Quitar la competencia {c['codigo']} y su columna de la matriz?",
                                  hx_target="#competencias", hx_swap="outerHTML",
                                  cls=(ButtonT.ghost, ButtonT.xs, "text-destructive"),
                                  aria_label=f"Quitar {c['codigo']}")] if editable else []),
                         cls="flex items-start gap-3") for c in comps], cls="space-y-2")


def _contenido(pid, editable, oob=False):
    return Div(
        Card(Div(H3("Competencias", cls="text-base font-semibold"),
                 Button(UkIcon("plus", height=14, width=14), "Agregar", hx_get=f"{BASE}/{pid}/competencias/nueva",
                        hx_target=f"#{ID_MODAL}", hx_swap="innerHTML", cls=(ButtonT.default, ButtonT.sm))
                 if editable else "", cls="flex items-center justify-between mb-2"), _lista(pid, editable)),
        Card(H3("Matriz competencia × asignatura", cls="text-base font-semibold mb-1"),
             P("Nivel en que cada asignatura desarrolla la competencia." + (" Cada cambio se guarda al instante."
                                                                               if editable else ""),
               cls=(TextPresets.muted_sm, "mb-2")), _cobertura(pid), _matriz(pid, editable)),
        id="competencias", cls="space-y-4", hx_swap_oob="true" if oob else None)


@rt(f"{BASE}/{{pid}}/competencias")
def get(auth, pid: int):
    p, error = _plan(auth, pid)
    if error:
        return error
    editable = permisos.puede(auth, "elaborar_planes") and p["estado"] != "cerrado"
    return pagina(
        f"Competencias · {p['programa']} · {p['nombre']}",
        A(UkIcon("arrow-left", height=14, width=14), "Volver al plan", href=f"{BASE}/{pid}",
          cls="inline-flex items-center gap-1 text-sm text-primary hover:underline mb-4"),
        H2(f"Perfil de egreso y competencias · {p['programa']}"),
        P(f"{p['nombre']}", cls=(TextPresets.muted_sm, "mb-4")),
        Card(Div(H3("Perfil de egreso", cls="text-base font-semibold"),
                 Button(UkIcon("pencil", height=14, width=14), "Editar", hx_get=f"{BASE}/{pid}/competencias/perfil",
                        hx_target=f"#{ID_MODAL}", hx_swap="innerHTML", cls=(ButtonT.default, ButtonT.sm))
                 if editable else "", cls="flex items-center justify-between mb-2"),
             P(p["perfil_egreso"], cls="text-sm whitespace-pre-line") if p["perfil_egreso"] else
             P("Aún no se ha registrado el perfil de egreso.", cls=TextPresets.muted_sm), id="perfil-egreso"),
        Div(_contenido(pid, editable), cls="mt-4"), usuario=auth, seccion="docencia")


# --- Perfil -----------------------------------------------------------------------------------------------------------

@rt(f"{BASE}/{{pid}}/competencias/perfil")
def get(auth, pid: int):
    p, error = _editable(auth, pid)
    if error:
        return error
    return modal("Perfil de egreso", fh.Form(
        campo("Perfil de egreso", Textarea(p["perfil_egreso"] or "", name="perfil", rows="10", maxlength="6000",
                                           cls="uk-textarea")),
        Div(Button("Guardar", type="submit", cls=ButtonT.primary),
            Button("Cancelar", type="button", cls=ButtonT.ghost, **CERRAR), cls="flex gap-2 justify-end mt-4"),
        hx_post=f"{BASE}/{pid}/competencias/perfil", hx_target="#perfil-egreso", hx_swap="outerHTML",
        hx_disabled_elt="find button[type='submit']"), ancho="max-w-2xl")


@rt(f"{BASE}/{{pid}}/competencias/perfil")
def post(auth, pid: int, perfil: str = ""):
    p, error = _editable(auth, pid)
    if error:
        return error
    competencias.guardar_perfil(pid, perfil, auth["id"])
    texto = planes.obtener(pid)["perfil_egreso"]
    return cerrar_modal(), Card(Div(H3("Perfil de egreso", cls="text-base font-semibold"),
                                    Button(UkIcon("pencil", height=14, width=14), "Editar",
                                           hx_get=f"{BASE}/{pid}/competencias/perfil", hx_target=f"#{ID_MODAL}",
                                           hx_swap="innerHTML", cls=(ButtonT.default, ButtonT.sm)),
                                    cls="flex items-center justify-between mb-2"),
                                P(texto, cls="text-sm whitespace-pre-line") if texto else
                                P("Aún no se ha registrado el perfil de egreso.", cls=TextPresets.muted_sm),
                                id="perfil-egreso")


# --- Competencias -----------------------------------------------------------------------------------------------------

def _form(pid, c, errores=()):
    return fh.Form(
        mensaje_error(*errores),
        Input(type="hidden", name="cid", value=str(c.get("id") or "")),
        Div(campo("Código", Input(name="codigo", value=c.get("codigo") or "", maxlength="12", placeholder="C1",
                                  cls="uk-input")),
            campo("Tipo", Select(*[Option(t, value=k, selected=k == (c.get("tipo") or "especifica"))
                                   for k, t in competencias.TIPOS.items()], name="tipo", cls="uk-select")),
            cls="grid grid-cols-2 gap-3"),
        campo("Enunciado", Textarea(c.get("enunciado") or "", name="enunciado", rows="4", maxlength="1000",
                                    cls="uk-textarea")),
        Div(Button("Guardar", type="submit", cls=ButtonT.primary),
            Button("Cancelar", type="button", cls=ButtonT.ghost, **CERRAR), cls="flex gap-2 justify-end mt-4"),
        hx_post=f"{BASE}/{pid}/competencias", hx_target=f"#{ID_MODAL}", hx_swap="innerHTML",
        hx_disabled_elt="find button[type='submit']")


@rt(f"{BASE}/{{pid}}/competencias/nueva")
def get(auth, pid: int):
    p, error = _editable(auth, pid)
    if error:
        return error
    return modal("Agregar competencia", _form(pid, {}))


@rt(f"{BASE}/{{pid}}/competencias/{{cid}}")
def get(auth, pid: int, cid: int):
    p, error = _editable(auth, pid)
    c = competencias.obtener(cid)
    if error or not c or c["plan_id"] != pid:
        return error or Response("No encontrado", status_code=404)
    return modal("Editar competencia", _form(pid, c))


@rt(f"{BASE}/{{pid}}/competencias")
def post(auth, pid: int, cid: str = "", codigo: str = "", enunciado: str = "", tipo: str = "especifica"):
    p, error = _editable(auth, pid)
    if error:
        return error
    n = int(cid) if cid.isdigit() else None
    if n and (not (c := competencias.obtener(n)) or c["plan_id"] != pid):
        return Response("No encontrado", status_code=404)
    x, errores = competencias.validar(pid, {"codigo": codigo, "enunciado": enunciado, "tipo": tipo}, n)
    if errores:
        return modal("Editar competencia" if n else "Agregar competencia", _form(pid, {**x, "id": n}, errores))
    competencias.guardar(pid, x, auth["id"], n)
    return cerrar_modal(), _contenido(pid, True, oob=True)


@rt(f"{BASE}/{{pid}}/competencias/{{cid}}/quitar")
def post(auth, pid: int, cid: int):
    p, error = _editable(auth, pid)
    c = competencias.obtener(cid)
    if error or not c or c["plan_id"] != pid:
        return error or Response("No encontrado", status_code=404)
    competencias.eliminar(cid, auth["id"])
    return _contenido(pid, True)


@rt(f"{BASE}/{{pid}}/competencias/nivel")
def post(auth, sess, pid: int, c: int, a: int, nivel: str = ""):
    p, error = _editable(auth, pid)
    if error:
        return error
    if not competencias.fijar_nivel(pid, c, a, nivel, auth["id"]):
        add_toast(sess, "Esa asignatura o competencia no es de este plan.", "error")
        return Response("No válido", status_code=400)
    return _cobertura(pid)
