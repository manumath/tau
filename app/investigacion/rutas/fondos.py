"""Fondos externos y asistentes de investigación (PLAN §75, etapa 11). Cada investigador ve y edita solo sus postulaciones;
quienes tienen `ver_fondos` ven todas (solo lectura) y los asistentes de todos los proyectos; el responsable de un proyecto
ve y da por terminados a los asistentes del suyo."""
import fasthtml.common as fh
from fasthtml.common import A, APIRouter, Div, Input, Li, Option, P, Redirect, Response, Select, Span, Textarea, Ul
from fasthtml.toaster import add_toast
from monsterui.all import H2, H3, Button, ButtonT, Card, TextPresets, UkIcon

from app.comun import formato
from app.comun.componentes.layout import campo, mensaje_error, pagina
from app.comun.componentes.registros import insignia
from app.investigacion import fondos, proyectos

rt = APIRouter()
BASE = "/investigacion/fondos"
ASISTENTES = "/investigacion/asistentes"
TONO = {"preparacion": "gris", "presentada": "azul", "aprobada": "verde", "rechazada": "rojo", "retirada": "gris"}


def _403():
    return Response("No autorizado", status_code=403)


def _form(auth, v=None, errores=(), fid=None):
    v = v or {}
    mios = proyectos.de_investigador(auth["id"])
    return Card(fh.Form(
        mensaje_error(*errores),
        campo("Título de la postulación", Input(name="titulo", value=v.get("titulo") or "", required=True, maxlength="250", cls="uk-input")),
        Div(campo("Entidad que financia", Input(name="entidad", value=v.get("entidad") or "", required=True, maxlength="150", cls="uk-input")),
            campo("Convocatoria", Input(name="convocatoria", value=v.get("convocatoria") or "", maxlength="150", cls="uk-input")),
            cls="grid grid-cols-1 sm:grid-cols-2 gap-3"),
        Div(campo("Monto", Input(name="monto", value=v.get("monto") if v.get("monto") is not None else "", inputmode="decimal", cls="uk-input")),
            campo("Moneda", Select(*[Option(t, value=k, selected=k == (v.get("moneda") or "BOB")) for k, t in fondos.MONEDAS.items()],
                                   name="moneda", cls="uk-select")),
            campo("Estado", Select(*[Option(t, value=k, selected=k == (v.get("estado") or "preparacion")) for k, t in fondos.ESTADOS.items()],
                                   name="estado", cls="uk-select")),
            cls="grid grid-cols-1 sm:grid-cols-3 gap-3"),
        Div(campo("Presentada el", Input(name="presentada_en", type="date", value=v.get("presentada_en") or "", cls="uk-input")),
            campo("Resultado el", Input(name="resultado_en", type="date", value=v.get("resultado_en") or "", cls="uk-input")),
            campo("Proyecto relacionado", Select(Option("Ninguno", value=""),
                                                 *[Option(p["nombre"], value=str(p["id"]), selected=p["id"] == v.get("proyecto_id")) for p in mios],
                                                 name="proyecto_id", cls="uk-select")),
            cls="grid grid-cols-1 sm:grid-cols-3 gap-3"),
        campo("Nota", Textarea(v.get("nota") or "", name="nota", rows=2, maxlength="1000", cls="uk-textarea")),
        Button("Guardar", type="submit", cls=ButtonT.primary), method="post", action=f"{BASE}/{fid}" if fid else BASE,
        cls="space-y-3"))


def _lista(filas, con_responsable=False):
    if not filas:
        return P("No hay postulaciones registradas.", cls=TextPresets.muted_sm)
    return Ul(*[Li(A(f["titulo"], href=f"{BASE}/{f['id']}", cls="font-medium text-sm hover:underline"),
                   Span(f"{f['entidad']}" + (f" · {f['responsable']}" if con_responsable else ""), cls=TextPresets.muted_sm),
                   insignia(fondos.ESTADOS[f["estado"]], TONO[f["estado"]]),
                   Span(f"{fondos.MONEDAS[f['moneda']]} {formato.numero(f['monto'])}" if f["monto"] is not None else "",
                        cls=TextPresets.muted_sm),
                   cls="flex flex-wrap items-center gap-2 py-2") for f in filas], cls="divide-y divide-border")


@rt(BASE)
def get(auth):
    if not fondos.puede_registrar(auth):
        return Redirect(f"{BASE}/todos") if fondos.puede_ver_todo(auth) else _403()
    return pagina(
        "Fondos externos", H2("Fondos externos"),
        P("Registre sus postulaciones a fondos de entidades ajenas a la universidad y su resultado. Solo usted y las direcciones "
          "las ven; con ellas se calcula la tasa de éxito de la Carrera.", cls=(TextPresets.muted_sm, "mb-4 max-w-3xl")),
        Div(A(UkIcon("list", height=14, width=14), "Todas las postulaciones", href=f"{BASE}/todos",
              cls="uk-btn uk-btn-default uk-btn-sm inline-flex items-center gap-1") if fondos.puede_ver_todo(auth) else "",
            A(UkIcon("graduation-cap", height=14, width=14), "Asistentes de investigación", href=ASISTENTES,
              cls="uk-btn uk-btn-default uk-btn-sm inline-flex items-center gap-1"), cls="flex gap-2 mb-4"),
        Card(H3("Mis postulaciones", cls="text-base font-semibold mb-1"), _lista(fondos.de(auth["id"]))),
        Card(H3("Nueva postulación", cls="text-base font-semibold mb-2"), _form(auth), cls="mt-4"), usuario=auth)


@rt(BASE)
def post(auth, sess, titulo: str = "", entidad: str = "", convocatoria: str = "", monto: str = "",
         moneda: str = "BOB", estado: str = "preparacion", presentada_en: str = "", resultado_en: str = "",
         proyecto_id: str = "", nota: str = ""):
    if not fondos.puede_registrar(auth):
        return _403()
    datos = dict(titulo=titulo, entidad=entidad, convocatoria=convocatoria, monto=monto, moneda=moneda, estado=estado,
                 presentada_en=presentada_en, resultado_en=resultado_en, proyecto_id=proyecto_id, nota=nota)
    x, errores = fondos.validar(datos, auth)
    if errores:
        return pagina("Fondos externos", H2("Fondos externos"), _form(auth, datos, errores), usuario=auth)
    fondos.crear(x, auth)
    add_toast(sess, "Postulación registrada.", "success")
    return Redirect(BASE)


@rt(f"{BASE}/todos")
def get(auth, estado: str = ""):
    if not fondos.puede_ver_todo(auth):
        return _403()
    r = fondos.resumen()
    return pagina(
        "Fondos externos de la Carrera",
        A(UkIcon("arrow-left", height=14, width=14), "Fondos externos", href=BASE,
          cls="inline-flex items-center gap-1 text-sm text-primary mb-4") if fondos.puede_registrar(auth) else "",
        H2("Fondos externos: todas las postulaciones"),
        P(f"{r['presentadas']} presentadas, {r['aprobadas']} aprobadas.", cls=(TextPresets.muted_sm, "my-2")),
        fh.Form(Select(Option("Todos los estados", value=""),
                       *[Option(t, value=k, selected=k == estado) for k, t in fondos.ESTADOS.items()],
                       name="estado", cls="uk-select w-56", aria_label="Estado"),
                Button("Filtrar", type="submit", cls=(ButtonT.default, ButtonT.sm)), method="get", action=f"{BASE}/todos",
                cls="flex items-center gap-2 mb-3"),
        Card(_lista(fondos.todos(estado), True)), usuario=auth)


def _propia(auth, fid):
    f = fondos.obtener(fid)
    if f is None:
        return None, Response("No encontrado", status_code=404)
    return f, (None if fondos.puede_ver(auth, f) else _403())


@rt(f"{BASE}/{{fid}}")
def get(auth, fid: int):
    f, error = _propia(auth, fid)
    if error:
        return error
    if not fondos.puede_editar(auth, f):
        return pagina(f["titulo"], A("Todas las postulaciones", href=f"{BASE}/todos", cls="text-sm text-primary"), H2(f["titulo"]),
                      Card(P(f"{f['responsable']} · {f['entidad']} · {fondos.ESTADOS[f['estado']]}", cls="text-sm"),
                           P(f["nota"] or "", cls="text-sm whitespace-pre-line")), usuario=auth)
    return pagina(f["titulo"], A("Fondos externos", href=BASE, cls="text-sm text-primary"), H2(f["titulo"]), _form(auth, f, fid=fid),
                  fh.Form(Button("Eliminar la postulación", type="submit", cls=(ButtonT.ghost, ButtonT.sm, "text-destructive")),
                          method="post", action=f"{BASE}/{fid}/eliminar", cls="mt-3",
                          hx_confirm="¿Eliminar esta postulación? No se puede deshacer."), usuario=auth)


@rt(f"{BASE}/{{fid}}")
def post(auth, sess, fid: int, titulo: str = "", entidad: str = "", convocatoria: str = "", monto: str = "",
         moneda: str = "BOB", estado: str = "preparacion", presentada_en: str = "", resultado_en: str = "",
         proyecto_id: str = "", nota: str = ""):
    f, error = _propia(auth, fid)
    if error or not fondos.puede_editar(auth, f):
        return error or _403()
    datos = dict(titulo=titulo, entidad=entidad, convocatoria=convocatoria, monto=monto, moneda=moneda, estado=estado,
                 presentada_en=presentada_en, resultado_en=resultado_en, proyecto_id=proyecto_id, nota=nota)
    x, errores = fondos.validar(datos, auth)
    if errores:
        return pagina(f["titulo"], H2(f["titulo"]), _form(auth, datos, errores, fid), usuario=auth)
    fondos.actualizar(fid, x, auth)
    add_toast(sess, "Postulación actualizada.", "success")
    return Redirect(BASE)


@rt(f"{BASE}/{{fid}}/eliminar")
def post(auth, sess, fid: int):
    f, error = _propia(auth, fid)
    if error or not fondos.puede_editar(auth, f):
        return error or _403()
    fondos.eliminar(fid, auth)
    add_toast(sess, "Postulación eliminada.", "success")
    return Redirect(BASE)


# --- Asistentes de investigación -----------------------------------------------------------------------------------------------

@rt(ASISTENTES)
def get(auth):
    todos = fondos.puede_ver_todo(auth)
    if not todos and not fondos.puede_registrar(auth):
        return _403()
    filas = fondos.asistentes() if todos else fondos.de_mis_proyectos(auth)
    return pagina(
        "Asistentes de investigación", H2("Asistentes de investigación"),
        P("Estudiantes seleccionados en una ayudantía de investigación ligada a un proyecto (Servicios → Oportunidades). Aparecen "
          "aquí al seleccionarlos; usted los da por terminados cuando acaba su participación.",
          cls=(TextPresets.muted_sm, "mb-4 max-w-3xl")),
        Card(Ul(*[Li(Span(f"{a['nombres']} {a['apellidos']}", cls="font-medium text-sm"), Span(a["proyecto"], cls=TextPresets.muted_sm),
                     Span(f"desde {formato.fecha(a['desde'])}" + (f" hasta {formato.fecha(a['hasta'])}" if a["hasta"] else ""),
                          cls=TextPresets.muted_sm),
                     fh.Form(Button("Dar por terminada", type="submit", cls=(ButtonT.default, ButtonT.sm)), method="post",
                             action=f"{ASISTENTES}/{a['id']}/terminar") if a["vigente"] else insignia("Terminada", "gris"),
                     cls="flex flex-wrap items-center gap-2 py-2") for a in filas], cls="divide-y divide-border")
             if filas else P("Aún no hay asistentes registrados.", cls=TextPresets.muted_sm)), usuario=auth)


@rt(f"{ASISTENTES}/{{aid}}/terminar")
def post(auth, sess, aid: int):
    if not fondos.terminar_asistencia(aid, auth):
        return _403()
    add_toast(sess, "Participación terminada.", "success")
    return Redirect(ASISTENTES)
