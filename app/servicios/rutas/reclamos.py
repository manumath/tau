"""Reclamos y sugerencias del personal con respuesta trazable (PLAN §75, prioridad 3). Cada quien ve los suyos; quienes
tienen `gestionar_reclamos` ven y atienden todos. No es anónimo: para eso está el buzón de los estudiantes."""
import fasthtml.common as fh
from fasthtml.common import A, APIRouter, Div, Input, Li, Option, P, Redirect, Select, Span, Textarea, Ul
from fasthtml.toaster import add_toast
from monsterui.all import H2, H3, Button, ButtonT, Card, TextPresets, UkIcon

from app.comun import formato
from app.comun.componentes.layout import aviso_privacidad, campo, mensaje_error, pagina
from app.comun.componentes.registros import insignia
from app.servicios import reclamos as rec
from app.servicios.rutas.comun import no_autorizado, no_encontrado

rt = APIRouter()
BASE = "/servicios/reclamos"
TONO = {"recibido": "gris", "en_atencion": "ambar", "respondido": "verde", "cerrado": "azul"}


def _caso(auth, rid):
    r = rec.obtener(rid)
    if r is None:
        return None, no_encontrado()
    return r, (None if rec.puede_ver(auth, r) else no_autorizado())


def _form(errores=(), d=None):
    d = d or {}
    return Card(fh.Form(
        mensaje_error(*errores),
        Div(campo("Tipo", Select(*[Option(t, value=k, selected=k == d.get("tipo")) for k, t in rec.TIPOS.items()],
                                 name="tipo", cls="uk-select")),
            campo("Asunto", Input(name="asunto", value=d.get("asunto") or "", required=True, maxlength="150", cls="uk-input")),
            cls="grid grid-cols-1 sm:grid-cols-2 gap-3"),
        campo("Mensaje", Textarea(d.get("texto") or "", name="texto", rows=6, required=True, minlength="10", maxlength="4000",
                                  cls="uk-textarea")),
        aviso_privacidad("reclamos"),
        Button("Enviar", type="submit", cls=ButtonT.primary), method="post", action=BASE, cls="space-y-3"))


def _lista(casos, vacio):
    return Ul(*[Li(A(Span(c["numero"], cls="font-mono text-sm"), Span(f" {c['asunto']}", cls="font-medium text-sm"),
                     href=f"{BASE}/{c['id']}", cls="hover:underline"),
                   insignia(rec.TIPOS[c["tipo"]], "azul"), insignia(rec.ESTADOS[c["estado"]], TONO[c["estado"]]),
                   Span(formato.fecha_hora(c["creado_en"]), cls=TextPresets.muted_sm),
                   cls="flex flex-wrap items-center gap-2 py-2") for c in casos], cls="divide-y divide-border") \
        if casos else P(vacio, cls=TextPresets.muted_sm)


@rt(BASE)
def get(auth):
    if not rec.puede_enviar(auth):
        return no_autorizado()
    return pagina(
        "Reclamos y sugerencias", H2("Reclamos y sugerencias del personal"),
        P("Cuéntenos un reclamo o una sugerencia sobre la Carrera. Lo atienden la Dirección de Carrera y la Coordinación "
          "académica: recibirá un número de caso, podrá ver cómo avanza y su respuesta le llegará aquí y en sus avisos. "
          "Este envío lleva su nombre; no es anónimo.", cls=(TextPresets.muted_sm, "mb-4 max-w-3xl")),
        A(UkIcon("inbox", height=14, width=14), "Todos los casos", href=f"{BASE}/casos",
          cls="uk-btn uk-btn-default uk-btn-sm inline-flex items-center gap-1 mb-4") if rec.puede_gestionar(auth) else "",
        _form(), Card(H3("Mis casos", cls="text-base font-semibold mb-1"),
                      _lista(rec.mios(auth["id"]), "Aún no ha enviado ningún caso."), cls="mt-4"), usuario=auth)


@rt(BASE)
def post(auth, sess, tipo: str = "", asunto: str = "", texto: str = ""):
    if not rec.puede_enviar(auth):
        return no_autorizado()
    rid, errores = rec.enviar(auth["id"], tipo, asunto, texto)
    if errores:
        return pagina("Reclamos y sugerencias", H2("Reclamos y sugerencias del personal"),
                      _form(errores, {"tipo": tipo, "asunto": asunto, "texto": texto}), usuario=auth)
    add_toast(sess, f"Recibido: caso {rec.obtener(rid)['numero']}.", "success")
    return Redirect(f"{BASE}/{rid}")


@rt(f"{BASE}/casos")
def get(auth, estado: str = ""):
    if not rec.puede_gestionar(auth):
        return no_autorizado()
    return pagina(
        "Casos del personal",
        A(UkIcon("arrow-left", height=14, width=14), "Reclamos y sugerencias", href=BASE,
          cls="inline-flex items-center gap-1 text-sm text-primary mb-4"),
        H2("Reclamos y sugerencias del personal: todos los casos"),
        fh.Form(Select(Option("Todos", value=""), *[Option(t, value=k, selected=k == estado) for k, t in rec.ESTADOS.items()],
                       name="estado", cls="uk-select w-48", aria_label="Estado"),
                Button("Filtrar", type="submit", cls=(ButtonT.default, ButtonT.sm)), method="get", action=f"{BASE}/casos",
                cls="flex items-center gap-2 my-3"),
        Card(_lista(rec.listar(estado if estado in rec.ESTADOS else ""), "No hay casos.")), usuario=auth)


@rt(f"{BASE}/{{rid}}")
def get(auth, rid: int):
    r, error = _caso(auth, rid)
    if error:
        return error
    gestiona = rec.puede_gestionar(auth)
    historial = [Li(Span(formato.fecha_hora(e["creado_en"]), cls=(TextPresets.muted_sm, "w-36 shrink-0")),
                    Span(rec.EVENTOS[e["evento"]], cls="text-sm font-medium w-24 shrink-0"),
                    Span((f"{e['nombres']} {e['apellidos']}: " if e["nombres"] and e["evento"] != "recibido" else "")
                         + (e["detalle"] or ""), cls="text-sm"),
                    insignia("Interna", "gris") if not e["visible"] else "", cls="flex flex-wrap items-baseline gap-2 py-1")
                 for e in rec.historial(rid, gestiona)]
    atencion = ""
    if gestiona:
        abierto = r["estado"] in rec.ABIERTOS
        atencion = Card(
            H3("Atención", cls="text-base font-semibold mb-2"),
            fh.Form(Select(*[Option(f"{g['apellidos']}, {g['nombres']}", value=str(g["id"]),
                                    selected=g["id"] == r["responsable_id"]) for g in rec.gestores()],
                           name="responsable_id", cls="uk-select w-64", aria_label="Responsable"),
                    Button("Asignar", type="submit", cls=(ButtonT.default, ButtonT.sm)), method="post",
                    action=f"{BASE}/{rid}/asignar", cls="flex items-center gap-2 mb-3") if abierto else "",
            fh.Form(campo("Nota", Textarea("", name="texto", rows=2, maxlength="2000", cls="uk-textarea")),
                    fh.Label(Input(type="checkbox", name="interna", value="1", checked=True),
                             Span("Nota interna (solo la ven quienes atienden)", cls="text-sm"), cls="flex items-center gap-2"),
                    Button("Anotar", type="submit", cls=(ButtonT.default, ButtonT.sm, "mt-2")), method="post",
                    action=f"{BASE}/{rid}/nota", cls="mb-3"),
            fh.Form(campo("Respuesta al autor", Textarea("", name="respuesta", rows=4, maxlength="5000", cls="uk-textarea")),
                    Button("Responder", type="submit", cls=(ButtonT.primary, ButtonT.sm, "mt-2")), method="post",
                    action=f"{BASE}/{rid}/responder") if abierto else "",
            fh.Form(Button("Cerrar el caso", type="submit", cls=(ButtonT.default, ButtonT.sm)), method="post",
                    action=f"{BASE}/{rid}/cerrar") if r["estado"] == "respondido" else "", cls="mt-4")
    return pagina(
        f"Caso {r['numero']}",
        A(UkIcon("arrow-left", height=14, width=14), "Casos" if gestiona else "Reclamos y sugerencias",
          href=f"{BASE}/casos" if gestiona else BASE, cls="inline-flex items-center gap-1 text-sm text-primary mb-4"),
        H2(f"Caso {r['numero']}: {r['asunto']}"),
        Div(insignia(rec.TIPOS[r["tipo"]], "azul"), insignia(rec.ESTADOS[r["estado"]], TONO[r["estado"]]),
            Span(f"Enviado por {r['nombres']} {r['apellidos']}" if gestiona else "", cls="text-sm"),
            Span(f"Responsable: {r['resp_nombres']} {r['resp_apellidos']}" if r["responsable_id"] else "Sin responsable asignado",
                 cls=TextPresets.muted_sm), cls="flex flex-wrap items-center gap-2 my-3"),
        Card(P(r["texto"], cls="text-sm whitespace-pre-line")),
        Card(H3("Respuesta", cls="text-base font-semibold mb-1"), P(r["respuesta"], cls="text-sm whitespace-pre-line"),
             cls="mt-4") if r["respuesta"] else "",
        Card(H3("Historial", cls="text-base font-semibold mb-1"), Ul(*historial, cls="divide-y divide-border"), cls="mt-4"),
        atencion, usuario=auth)


def _hecho(sess, errores, ok, rid):
    add_toast(sess, errores[0] if errores else ok, "error" if errores else "success")
    return Redirect(f"{BASE}/{rid}")


@rt(f"{BASE}/{{rid}}/asignar")
def post(auth, sess, rid: int, responsable_id: str = ""):
    r, error = _caso(auth, rid)
    if error or not rec.puede_gestionar(auth):
        return error or no_autorizado()
    return _hecho(sess, rec.asignar(rid, int(responsable_id) if responsable_id.isdigit() else 0, auth), "Caso asignado.", rid)


@rt(f"{BASE}/{{rid}}/nota")
def post(auth, sess, rid: int, texto: str = "", interna: str = ""):
    r, error = _caso(auth, rid)
    if error or not rec.puede_gestionar(auth):
        return error or no_autorizado()
    return _hecho(sess, rec.anotar(rid, texto, auth, bool(interna)), "Nota registrada.", rid)


@rt(f"{BASE}/{{rid}}/responder")
def post(auth, sess, rid: int, respuesta: str = ""):
    r, error = _caso(auth, rid)
    if error or not rec.puede_gestionar(auth):
        return error or no_autorizado()
    return _hecho(sess, rec.responder(rid, respuesta, auth), "Respuesta enviada.", rid)


@rt(f"{BASE}/{{rid}}/cerrar")
def post(auth, sess, rid: int):
    r, error = _caso(auth, rid)
    if error or not rec.puede_gestionar(auth):
        return error or no_autorizado()
    return _hecho(sess, rec.cerrar(rid, auth), "Caso cerrado.", rid)
