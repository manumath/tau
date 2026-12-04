"""Avance de contenidos por paralelo (PLAN §75, etapa 7). Cada docente titular informa lo suyo (siempre `auth["id"]`); el
resumen de la Carrera lo ve quien tiene `ver_avance_contenidos`. Es voluntario: el sistema avisa en «Mis pendientes»."""
import fasthtml.common as fh
from fasthtml.common import A, APIRouter, Div, Input, Option, P, Redirect, Response, Select, Textarea
from fasthtml.toaster import add_toast
from monsterui.all import H2, H3, Button, ButtonT, Card, TextPresets, UkIcon

from app.academico import avance, gestiones
from app.comun import permisos
from app.comun.componentes.layout import campo, mensaje_error, pagina
from app.comun.componentes.registros import insignia

rt = APIRouter()
BASE = "/docencia/avance"


def _pct(v):
    return "—" if v is None else f"{v} %"


def _mis_paralelos(uid, g):
    filas = avance.de_docente(uid, g)
    if not filas:
        return P("No es titular de ningún paralelo en este semestre.", cls=(TextPresets.muted_sm, "mt-2"))
    return Div(fh.Table(
        fh.Thead(fh.Tr(fh.Th("Sigla"), fh.Th("Asignatura"), fh.Th("Paralelo"), fh.Th("Avance informado"), fh.Th(""))),
        fh.Tbody(*[fh.Tr(
            fh.Td(f["sigla"], cls="font-mono text-sm whitespace-nowrap"), fh.Td(f["nombre"], cls="text-sm"),
            fh.Td(f["paralelo"], cls="text-sm"),
            fh.Td(insignia(_pct(f["porcentaje"]), "verde", icono="check") if f["porcentaje"] is not None
                  else insignia("Pendiente", "ambar")),
            fh.Td(A("Editar" if f["porcentaje"] is not None else "Informar", href=f"{BASE}/{f['oferta_id']}",
                    cls="uk-btn uk-btn-default uk-btn-small"), cls="text-right")) for f in filas]),
        cls="uk-table uk-table-divider uk-table-small"), cls="overflow-x-auto mt-2")


def _resumen(g):
    r = avance.resumen(g)
    cabeza = Div(insignia(f"{r['informados']} de {r['paralelos']} paralelos informados", "azul", icono="clipboard-check"),
                 insignia(f"Promedio {r['promedio']:.0f} %", "gris") if r["promedio"] is not None else "",
                 cls="flex flex-wrap gap-2 my-2")
    if not r["filas"]:
        return Div(cabeza, P("No hay paralelos con docente titular en este semestre.", cls=TextPresets.muted_sm))
    filas = [fh.Tr(fh.Td(f["sigla"], cls="font-mono text-sm whitespace-nowrap"),
                   fh.Td(f["nombre"], Div(f["informes"][0]["observaciones"], cls=TextPresets.muted_sm)
                         if f["informes"] and f["informes"][0]["observaciones"] else "", cls="text-sm"),
                   fh.Td(f["paralelo"], cls="text-sm"), fh.Td(", ".join(f["titulares"]), cls="text-sm"),
                   fh.Td(insignia(_pct(f["porcentaje"]), "verde", icono="check") if f["informes"]
                         else insignia("Sin informe", "ambar"))) for f in r["filas"]]
    return Div(cabeza, Div(fh.Table(fh.Thead(fh.Tr(fh.Th("Sigla"), fh.Th("Asignatura"), fh.Th("Paralelo"),
                                                    fh.Th("Titulares"), fh.Th("Avance"))), fh.Tbody(*filas),
                                    cls="uk-table uk-table-divider uk-table-small"), cls="overflow-x-auto"))


@rt(BASE)
def get(auth, gestion: str = ""):
    uid = auth["id"]
    ve = permisos.puede(auth, "ver_avance_contenidos")
    g = avance.gestion_informable()
    secciones = []
    if g:
        secciones.append(Card(H3(f"Mis paralelos · {gestiones.codigo(g)}", cls="text-base font-semibold"),
                              P("Informe, si lo desea, qué porcentaje del programa dictó en cada paralelo. Es voluntario; "
                                "el sistema se lo recuerda cuando el semestre está por terminar.",
                                cls=(TextPresets.muted_sm, "mt-1")), _mis_paralelos(uid, g)))
    else:
        secciones.append(Card(P("Aún no hay un semestre en curso para informar.", cls=TextPresets.muted_sm)))
    if ve:
        todas = [x for x in gestiones.listar() if x["tipo"] in avance.TIPOS and x["estado"] != "planificacion"]
        elegida = next((x for x in todas if str(x["id"]) == gestion), g if g and g in todas else (todas[0] if todas else None))
        secciones.append(Card(
            Div(H3("Avance de la Carrera", cls="text-base font-semibold"),
                fh.Form(Select(*[Option(gestiones.codigo(x), value=str(x["id"]), selected=x["id"] == elegida["id"])
                                 for x in todas], name="gestion", cls="uk-select w-32", aria_label="Semestre",
                                ),
                        Button("Ver", type="submit", cls=(ButtonT.default, ButtonT.sm)), method="get", action=BASE,
                        cls="flex items-center gap-2") if todas else "", cls="flex items-center justify-between"),
            _resumen(elegida) if elegida else P("Aún no hay semestres iniciados.", cls=TextPresets.muted_sm)))
    return pagina("Avance de contenidos", H2("Avance de contenidos"), Div(*secciones, cls="space-y-4"),
                  usuario=auth, seccion="docencia")


def _form(p, errores=(), v=None):
    v = v or {"porcentaje": p["porcentaje"], "observaciones": p["observaciones"]}
    return Card(
        H3(f"{p['sigla']} · {p['nombre']} · paralelo {p['paralelo']}", cls="text-base font-semibold"),
        fh.Form(mensaje_error(*errores),
                campo("Porcentaje del programa dictado (0 a 100)",
                      Input(name="porcentaje", value="" if v["porcentaje"] is None else str(v["porcentaje"]),
                            inputmode="numeric", maxlength="3", cls="uk-input w-32")),
                campo("Observaciones (dificultades, ajustes al programa)",
                      Textarea(v["observaciones"] or "", name="observaciones", rows="5", maxlength="2000", cls="uk-textarea")),
                Div(Button("Guardar", type="submit", cls=ButtonT.primary),
                    A("Cancelar", href=BASE, cls="uk-btn uk-btn-default"), cls="flex gap-2 mt-4"),
                method="post", action=f"{BASE}/{p['oferta_id']}", cls="mt-3"), cls="max-w-2xl")


@rt(f"{BASE}/{{oid}}")
def get(auth, oid: int):
    p = avance.obtener(oid, auth["id"])
    if not p:
        return Response("No encontrado", status_code=404)
    return pagina("Informar avance", A(UkIcon("arrow-left", height=14, width=14), "Avance de contenidos", href=BASE,
                                       cls="inline-flex items-center gap-1 text-sm text-primary hover:underline mb-4"),
                  H2("Informar el avance de contenidos"), _form(p), usuario=auth, seccion="docencia")


@rt(f"{BASE}/{{oid}}")
def post(auth, sess, oid: int, porcentaje: str = "", observaciones: str = ""):
    p = avance.obtener(oid, auth["id"])
    if not p:
        return Response("No encontrado", status_code=404)
    x, errores = avance.validar(porcentaje, observaciones)
    if errores:
        return pagina("Informar avance", H2("Informar el avance de contenidos"),
                      _form(p, errores, {"porcentaje": porcentaje, "observaciones": observaciones}),
                      usuario=auth, seccion="docencia")
    avance.guardar(oid, auth["id"], x)
    add_toast(sess, "Avance registrado.", "success")
    return Redirect(BASE)
