"""Gestión del plan de mejora (PLAN §75, prioridad 3): ejecución de la bolsa por fuente y año, compromisos de las unidades
externas e informe anual para el HCC. Lo ven quienes ven el plan; registran gastos el responsable de la actividad y quien
gestiona el plan; la bolsa, los compromisos y quitar gastos son de quien gestiona el plan."""
from datetime import date

import fasthtml.common as fh
from fasthtml.common import A, APIRouter, Div, H1, H2, Input, P, Redirect, Span, Textarea
from fasthtml.toaster import add_toast
from monsterui.all import H3, Button, ButtonT, Card, Form, LabelInput, TextPresets, UkIcon

from app.calidad import actividades_mejora as am
from app.calidad import evidencias, gestion_plan as gp
from app.calidad.rutas.mejora import (BASE, _botones_modal, _gestiona, _marco, _no_autorizado, _no_encontrado, _select,
                                      _ve_todo, insignia_semaforo)
from app.comun import formato
from app.comun.componentes.informe import ESTILO_IMPRESION, barra, hoja
from app.comun.componentes.layout import ID_MODAL, campo, mensaje_error, modal, pagina
from app.comun.componentes.registros import insignia

rt = APIRouter()
URL_EJEC = f"{BASE}/ejecucion"
URL_COMP = f"{BASE}/compromisos"
URL_INFORME = f"{BASE}/informe"
TONO_COMPROMISO = {"sin_nota": "gris", "nota_enviada": "ambar", "comprometido": "verde", "rechazado": "rojo"}


def bs(v) -> str:
    return "—" if v is None else f"Bs {formato.numero(float(v), 2)}"


def _evs(m):
    return [(e["id"], e["titulo"]) for e in evidencias.listar(m["id"])]


# --- Ejecución ----------------------------------------------------------------------------------------------------------

def _tabla(cabeza, filas, **kw):
    return Div(fh.Table(fh.Thead(fh.Tr(*[fh.Th(c, cls=("text-right" if i else "")) for i, c in enumerate(cabeza)])),
                        fh.Tbody(*filas), cls="uk-table uk-table-divider uk-table-small text-sm", **kw), cls="overflow-x-auto")


@rt(URL_EJEC)
def get(auth):
    m = _marco()
    if not _ve_todo(auth, m):
        return _no_autorizado()
    e = gp.ejecucion(m["id"])
    gestiona = _gestiona(auth, m)
    pct = f"{100 * e['ejecutado'] / e['bolsa']:.0f} %" if e["bolsa"] else None
    resumen = Div(*[Div(Div(v, cls="text-xl font-semibold tabular-nums"), Div(t, cls="text-xs text-muted-foreground"),
                        cls="rounded-md border border-border p-3 text-center")
                    for t, v in (("Bolsa del plan", bs(e["bolsa"])), ("Previsto en actividades", bs(e["previsto"])),
                                 ("Ejecutado", bs(e["ejecutado"]) + (f" ({pct})" if pct else "")),
                                 ("Saldo de la bolsa", bs(e["saldo"])))], cls="grid grid-cols-2 md:grid-cols-4 gap-3")
    fuentes = _tabla(["Fuente", "Previsto", "Ejecutado", "Saldo"],
                     [fh.Tr(fh.Td(f), fh.Td(bs(v["previsto"]), cls="text-right"), fh.Td(bs(v["ejecutado"]), cls="text-right"),
                            fh.Td(bs(v["previsto"] - v["ejecutado"]), cls="text-right")) for f, v in e["por_fuente"].items()]) \
        if e["por_fuente"] else P("Aún no hay presupuestos ni gastos.", cls=TextPresets.muted_sm)
    anios = _tabla(["Año", "Ejecutado"], [fh.Tr(fh.Td(a), fh.Td(bs(v), cls="text-right")) for a, v in e["por_anio"].items()]) \
        if e["por_anio"] else P("Aún no hay gastos registrados.", cls=TextPresets.muted_sm)
    acts = _tabla(
        ["Actividad", "Previsto", "Ejecutado", ""],
        [fh.Tr(fh.Td(A(f"{t['codigo'] or ''} {t['descripcion'][:90]}", href=f"{BASE}/actividades/{t['id']}",
                       cls="hover:underline"),
                     insignia("Excede lo previsto", "rojo") if t in e["excede"] else ""),
               fh.Td(bs(t["presupuesto"]), cls="text-right"), fh.Td(bs(t["ejecutado"]), cls="text-right"),
               fh.Td(Button(UkIcon("plus", height=12, width=12), "Gasto", cls=(ButtonT.ghost, ButtonT.xs),
                            hx_get=f"{BASE}/actividades/{t['id']}/gasto", hx_target=f"#{ID_MODAL}")
                     if am.puede_avanzar(auth, t) else "", cls="text-right")) for t in e["actividades"]]) \
        if e["actividades"] else P("Ninguna actividad tiene presupuesto.", cls=TextPresets.muted_sm)
    gastos = gp.gastos(m["id"])
    lista = _tabla(
        ["Fecha / concepto", "Monto", ""],
        [fh.Tr(fh.Td(Span(formato.fecha(g["fecha"]), cls="font-medium"), Span(f" · {g['concepto']}"),
                     Span(f" · {g['fuente']}", cls=TextPresets.muted_sm) if g["fuente"] else "",
                     Div(f"Actividad {g['actividad_codigo'] or ''}", cls=TextPresets.muted_sm)),
               fh.Td(bs(g["monto"]), cls="text-right"),
               fh.Td(Button(UkIcon("trash-2", height=12, width=12), cls=(ButtonT.ghost, ButtonT.xs, "text-destructive"),
                            hx_post=f"{URL_EJEC}/gasto/{g['id']}/quitar", hx_confirm="¿Quitar este gasto?",
                            hx_target="body", hx_swap="outerHTML", aria_label="Quitar el gasto")
                     if gestiona else "", cls="text-right")) for g in gastos[:50]]) \
        if gastos else P("Aún no hay gastos registrados.", cls=TextPresets.muted_sm)
    return pagina(
        "Ejecución de la bolsa",
        A(UkIcon("arrow-left", height=14, width=14), "Plan de mejora", href=BASE,
          cls="inline-flex items-center gap-1 text-sm text-primary mb-4"),
        Div(H2("Ejecución de la bolsa del plan"),
            Button(UkIcon("wallet", height=14, width=14), "Fijar la bolsa", cls=(ButtonT.default, ButtonT.sm),
                   hx_get=f"{URL_EJEC}/bolsa", hx_target=f"#{ID_MODAL}") if gestiona else "",
            cls="flex items-center justify-between gap-4 mb-4"),
        Div(resumen, Card(H3("Por fuente", cls="text-base font-semibold mb-2"), fuentes),
            Card(H3("Por año", cls="text-base font-semibold mb-2"), anios),
            Card(H3("Por actividad", cls="text-base font-semibold mb-2"), acts),
            Card(H3("Gastos registrados", cls="text-base font-semibold mb-2"), lista), cls="space-y-4"),
        usuario=auth)


@rt(f"{URL_EJEC}/bolsa")
def get(auth):
    m = _marco()
    if not _gestiona(auth, m):
        return _no_autorizado()
    b = gp.bolsa(m["id"])
    return modal("Bolsa del plan", Form(
        mensaje_error(), LabelInput("Monto total de la bolsa (Bs)", id="bolsa", value="" if b is None else str(b),
                                    inputmode="decimal"), _botones_modal(), hx_post=f"{URL_EJEC}/bolsa",
        hx_target=f"#{ID_MODAL}", cls="space-y-4"))


@rt(f"{URL_EJEC}/bolsa")
def post(auth, sess, bolsa: str = ""):
    m = _marco()
    if not _gestiona(auth, m):
        return _no_autorizado()
    errores = gp.fijar_bolsa(m["id"], bolsa, auth["id"])
    if errores:
        return modal("Bolsa del plan", Form(mensaje_error(*errores), LabelInput("Monto total de la bolsa (Bs)", id="bolsa",
                                                                                 value=bolsa), _botones_modal(),
                                            hx_post=f"{URL_EJEC}/bolsa", hx_target=f"#{ID_MODAL}", cls="space-y-4"))
    add_toast(sess, "Bolsa guardada.", "success")
    return Redirect(URL_EJEC)


def _form_gasto(auth, t, d=None, errores=()):
    d = d or {}
    return modal("Registrar un gasto", Form(
        mensaje_error(*errores), P(f"{t['codigo'] or ''} {t['descripcion'][:120]}", cls="text-sm font-medium"),
        LabelInput("Concepto", id="concepto", value=d.get("concepto") or "", required=True),
        Div(LabelInput("Monto (Bs)", id="monto", value=str(d.get("monto") or ""), inputmode="decimal", required=True),
            LabelInput("Fecha", id="fecha", type="date", value=d.get("fecha") or date.today().isoformat(), required=True),
            LabelInput("Fuente", id="fuente", value=d.get("fuente") or t["fuente"] or "", placeholder="Recursos Propios, TGN…"),
            cls="grid grid-cols-1 sm:grid-cols-3 gap-4"),
        _select("Respaldo (evidencia)", "evidencia_id", [(e["id"], e["titulo"]) for e in am.evidencias_elegibles(auth, t)],
                d.get("evidencia_id"), "—"),
        _botones_modal(), hx_post=f"{BASE}/actividades/{t['id']}/gasto", hx_target=f"#{ID_MODAL}", cls="space-y-4"),
        ancho="max-w-2xl")


def _actividad_avanzable(auth, tid):
    t = am.obtener(tid)
    if t is None:
        return None, None, _no_encontrado()
    m = _marco()
    return t, m, (None if am.puede_avanzar(auth, t) else _no_autorizado())


@rt(f"{BASE}/actividades/{{tid}}/gasto")
def get(auth, tid: int):
    t, m, error = _actividad_avanzable(auth, tid)
    return error or _form_gasto(auth, t)


@rt(f"{BASE}/actividades/{{tid}}/gasto")
def post(auth, sess, tid: int, concepto: str = "", monto: str = "", fecha: str = "", fuente: str = "", evidencia_id: str = ""):
    t, m, error = _actividad_avanzable(auth, tid)
    if error:
        return error
    elegibles = {e["id"] for e in am.evidencias_elegibles(auth, t)}
    x, errores = gp.validar_gasto({"concepto": concepto, "monto": monto, "fecha": fecha, "fuente": fuente,
                                   "evidencia_id": evidencia_id}, elegibles)
    if errores:
        return _form_gasto(auth, t, {"concepto": concepto, "monto": monto, "fecha": fecha, "fuente": fuente,
                                  "evidencia_id": evidencia_id}, errores)
    gp.registrar_gasto(t, x, auth["id"])
    add_toast(sess, "Gasto registrado.", "success")
    return Redirect(URL_EJEC)


@rt(f"{URL_EJEC}/gasto/{{gid}}/quitar")
def post(auth, gid: int):
    m = _marco()
    if not _gestiona(auth, m):
        return _no_autorizado()
    if not gp.quitar_gasto(m["id"], gid, auth["id"]):
        return _no_encontrado()
    return Redirect(URL_EJEC)


# --- Compromisos ----------------------------------------------------------------------------------------------------------

@rt(URL_COMP)
def get(auth):
    m = _marco()
    if not _ve_todo(auth, m):
        return _no_autorizado()
    gestiona = _gestiona(auth, m)
    filas = gp.compromisos(m["id"])
    abiertas = gp.sin_apoyo(m["id"])
    cuerpo = _tabla(
        ["Unidad", "Estado", "Fechas", "Actividades que dependen", ""],
        [fh.Tr(fh.Td(c["unidad"], cls="font-medium"),
               fh.Td(insignia(gp.ESTADOS_COMPROMISO[c["estado"]], TONO_COMPROMISO[c["estado"]])),
               fh.Td(" · ".join(x for x in (f"Nota {formato.fecha(c['nota_enviada_en'])}" if c["nota_enviada_en"] else "",
                                            f"Respuesta {formato.fecha(c['respuesta_en'])}" if c["respuesta_en"] else "") if x)
                     or "—", cls="text-xs"),
               fh.Td(", ".join(sorted({t["codigo"] or str(t["id"]) for t in c["actividades"]})) or "—", cls="text-xs"),
               fh.Td(Button(UkIcon("pencil", height=12, width=12), "Registrar", cls=(ButtonT.ghost, ButtonT.xs),
                            hx_get=f"{URL_COMP}/{c['unidad']}", hx_target=f"#{ID_MODAL}") if gestiona else "",
                     cls="text-right")) for c in filas]) if filas else \
        P("Ninguna actividad del plan depende de una unidad externa.", cls=TextPresets.muted_sm)
    return pagina(
        "Compromisos de unidades",
        A(UkIcon("arrow-left", height=14, width=14), "Plan de mejora", href=BASE,
          cls="inline-flex items-center gap-1 text-sm text-primary mb-4"),
        H2("Compromisos de las unidades externas"),
        P("Las unidades que figuran como responsables de actividades (DEAGEC, DTIC…) deben comprometer su apoyo. Aquí se "
          "anota la nota enviada y su respuesta; una actividad abierta que depende de una unidad sin compromiso se señala.",
          cls=(TextPresets.muted_sm, "max-w-3xl my-3")),
        insignia(f"{len(abiertas)} actividades abiertas sin apoyo comprometido", "ambar", icono="triangle-alert")
        if abiertas else "", Card(cuerpo, cls="mt-4"), usuario=auth)


def _form_compromiso(m, c, d=None, errores=()):
    d = d or c
    return modal(f"Compromiso de {c['unidad']}", Form(
        mensaje_error(*errores),
        _select("Estado", "estado", list(gp.ESTADOS_COMPROMISO.items()), d.get("estado")),
        Div(LabelInput("Nota enviada el", id="nota_enviada_en", type="date", value=d.get("nota_enviada_en") or ""),
            LabelInput("Respuesta el", id="respuesta_en", type="date", value=d.get("respuesta_en") or ""),
            cls="grid grid-cols-2 gap-4"),
        campo("Qué se comprometió o por qué no", Textarea(d.get("detalle") or "", name="detalle", rows=3, maxlength="1000",
                                                          cls="uk-textarea")),
        _select("Nota o respuesta (evidencia)", "evidencia_id", _evs(m), d.get("evidencia_id"), "—"),
        _botones_modal(), hx_post=f"{URL_COMP}/{c['unidad']}", hx_target=f"#{ID_MODAL}", cls="space-y-4"))


@rt(f"{URL_COMP}/{{unidad}}")
def get(auth, unidad: str):
    m = _marco()
    if not _gestiona(auth, m):
        return _no_autorizado()
    c = next((x for x in gp.compromisos(m["id"]) if x["unidad"] == unidad), None)
    return _form_compromiso(m, c) if c else _no_encontrado()


@rt(f"{URL_COMP}/{{unidad}}")
def post(auth, sess, unidad: str, estado: str = "", nota_enviada_en: str = "", respuesta_en: str = "", detalle: str = "",
         evidencia_id: str = ""):
    m = _marco()
    if not _gestiona(auth, m):
        return _no_autorizado()
    c = next((x for x in gp.compromisos(m["id"]) if x["unidad"] == unidad), None)
    if c is None:
        return _no_encontrado()
    d = {"estado": estado, "nota_enviada_en": nota_enviada_en, "respuesta_en": respuesta_en, "detalle": detalle,
         "evidencia_id": evidencia_id}
    errores = gp.guardar_compromiso(m["id"], unidad, d, {e["id"] for e in evidencias.listar(m["id"])}, auth["id"])
    if errores:
        return _form_compromiso(m, c, d, errores)
    add_toast(sess, "Compromiso registrado.", "success")
    return Redirect(URL_COMP)


# --- Informe anual ---------------------------------------------------------------------------------------------------------

@rt(URL_INFORME)
def get(auth, anio: str = ""):
    m = _marco()
    if not _ve_todo(auth, m):
        return _no_autorizado()
    a = int(anio) if anio.isdigit() else date.today().year
    r = gp.informe_anual(m["id"], a)
    e = r["ejecucion"]
    acciones = _tabla(
        ["Acción", "Avance", "Estado"],
        [fh.Tr(fh.Td(f"{x['codigo'] or ''} {x['titulo']}"), fh.Td(f"{x['avance'] if x['avance'] is not None else '—'} %",
                                                                    cls="text-right"),
               fh.Td(insignia_semaforo(x["semaforo"]) if x["semaforo"] else "—", cls="text-right")) for x in r["acciones"]]) \
        if r["acciones"] else P("Sin acciones con plazo en el año.", cls="apagado text-sm")
    repro = _tabla(["Actividad", "Plazo anterior", "Plazo nuevo"],
                   [fh.Tr(fh.Td(f"{x['actividad_codigo'] or ''} {x['actividad'][:80]}"),
                          fh.Td(formato.fecha(x["plazo_anterior"]), cls="text-right"),
                          fh.Td(formato.fecha(x["plazo_nuevo"]), cls="text-right")) for x in r["reprogramaciones"]]) \
        if r["reprogramaciones"] else P("Sin reprogramaciones aprobadas en el año.", cls="apagado text-sm")
    fuentes = _tabla(["Fuente", "Previsto", "Ejecutado"],
                     [fh.Tr(fh.Td(f), fh.Td(bs(v["previsto"]), cls="text-right"), fh.Td(bs(v["ejecutado"]), cls="text-right"))
                      for f, v in e["por_fuente"].items()]) if e["por_fuente"] else P("Sin presupuesto.", cls="apagado text-sm")
    comp = _tabla(["Unidad", "Estado"], [fh.Tr(fh.Td(c["unidad"]), fh.Td(gp.ESTADOS_COMPROMISO[c["estado"]], cls="text-right"))
                                         for c in r["compromisos"]]) if r["compromisos"] else \
        P("Ninguna actividad depende de una unidad externa.", cls="apagado text-sm")
    return pagina(
        f"Informe anual del plan de mejora {a}", ESTILO_IMPRESION,
        barra(filtros=[fh.Label(Span("Año", cls="text-sm"), Input(name="anio", value=str(a), inputmode="numeric",
                                                                  cls="uk-input w-24"), cls="flex items-center gap-2")]),
        hoja(H1(f"Informe anual de seguimiento del plan de mejora · {a}", cls="text-xl font-bold mb-2"),
             P("Avance por acción, reprogramaciones aprobadas, ejecución de la bolsa y compromisos de las unidades externas.",
               cls="apagado text-sm mb-4"),
             H2("Avance por acción", cls="text-lg font-semibold mt-4 mb-1"), acciones,
             H2("Reprogramaciones aprobadas", cls="text-lg font-semibold mt-4 mb-1"), repro,
             H2("Ejecución de la bolsa", cls="text-lg font-semibold mt-4 mb-1"),
             P(f"Bolsa: {bs(e['bolsa'])} · previsto en actividades: {bs(e['previsto'])} · ejecutado en {a}: "
               f"{bs(r['ejecutado_anio'])} · ejecutado en total: {bs(e['ejecutado'])} · saldo: {bs(e['saldo'])}.",
               cls="text-sm mb-1"), fuentes,
             H2("Compromisos de unidades externas", cls="text-lg font-semibold mt-4 mb-1"),
             P(f"{r['sin_apoyo']} actividades abiertas dependen de una unidad sin compromiso.", cls="text-sm mb-1")
             if r["sin_apoyo"] else "", comp, titulo=f"Informe anual del plan de mejora {a}"),
        usuario=auth)
