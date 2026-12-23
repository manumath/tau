"""«Mi plan de estudios» del estudiante (PLAN §67, etapa 1): la malla de su plan, con lo que marcó como aprobado, solo como
ayuda personal. Solo ve y marca lo suyo: la ficha sale de su cuenta, nunca de la dirección."""
import fasthtml.common as fh
from fasthtml.common import APIRouter, Div, Li, P, Response, Span, Ul
from monsterui.all import H2, H3, Button, ButtonT, Card, Progress, TextPresets, UkIcon

from app.academico import planes, programas
from app.comun.componentes.layout import pagina
from app.comun.db import get_db
from app.comun.componentes.registros import insignia
from app.estudiantil import mi_plan
from app.estudiantil.rutas.estudiante import _requiere

rt = APIRouter()
BASE = "/estudiante/plan"
ID = "mi-plan"
ESTADOS = {"aprobada": ("verde", "Aprobada", "check"), "disponible": ("azul", "Puede cursarla", "arrow-right"),
           "bloqueada": ("gris", "Le falta un requisito", "lock")}


def _horas(f, sistema):
    if sistema == "creditos":
        return f"{f['creditos']} créditos" if f["creditos"] else ""
    h = [f["horas_teoricas"], f["horas_practicas"], f["horas_laboratorio"]]
    return " + ".join(str(x) for x in h if x) + " h/sem" if any(h) else ""


def _fila(f, plan, con_programa=frozenset()):
    if f["asignatura_id"] is None:
        return Li(Span(planes.TIPOS[f["tipo"]], cls="italic text-sm"), Span(" · se llena con una electiva",
                                                                              cls=TextPresets.muted_sm),
                  cls="py-2")
    tono, texto, icono = ESTADOS[f["estado"]]
    marca = Button(UkIcon("circle-check" if f["estado"] == "aprobada" else "circle", height=18, width=18),
                   type="button", id=f"marca-{f['asignatura_id']}",       # con id, htmx le devuelve el foco
                   cls=(ButtonT.ghost, ButtonT.icon), role="switch",
                   aria_checked="true" if f["estado"] == "aprobada" else "false",
                   aria_label=f"Aprobada: {f['sigla']} {f['nombre']}", hx_post=f"{BASE}/marca/{f['asignatura_id']}",
                   hx_target=f"#{ID}", hx_swap="outerHTML")
    req = f"Requisitos: {', '.join(f['requisitos'])}" if f["requisitos"] else ""
    return Li(marca, Div(Div(Span(f["sigla"], cls="font-mono text-sm"), Span(f["nombre"], cls="text-sm font-medium")
                             , cls="flex flex-wrap gap-x-2"),
                         Div(" · ".join(x for x in (_horas(f, plan["sistema"]), req) if x), cls=TextPresets.muted_sm),
                         fh.A("Ver el programa", href=f"/estudiante/programa/{f['asignatura_id']}",
                              cls="text-xs text-primary hover:underline") if f["asignatura_id"] in con_programa else "",
                         cls="min-w-0 flex-1"),
              insignia(texto, tono, icono=icono), cls="flex items-center gap-2 py-1.5")


def _bloque(clave, titulo, filas, cuerpo, abierto):
    """Un semestre (o las electivas) plegable, con su avance en el encabezado. El que la persona abra o cierre queda así al
    marcar una materia (`data-recordar`, static/js/acciones.js)."""
    con_marca = [f for f in filas if f["asignatura_id"]]
    hechas = sum(f["estado"] == "aprobada" for f in con_marca)
    completo = bool(con_marca) and hechas == len(con_marca)
    return Card(fh.Details(
        fh.Summary(UkIcon("chevron-right", height=16, width=16, cls="plegable-icono shrink-0 text-muted-foreground"),
                   H3(titulo, cls="flex-1 text-base font-semibold"),
                   insignia("Completo", "verde", icono="check") if completo else
                   Span(f"{hechas} de {len(con_marca)}", cls=(TextPresets.muted_sm, "tabular-nums whitespace-nowrap")),
                   cls="flex cursor-pointer items-center gap-2"),
        *cuerpo, id=f"plan-{clave}", data_recordar=True, open=abierto or None))


def _por_abrir(semestres) -> int | None:
    """El semestre en que va: el primero con algo que puede cursar. Es el único que empieza abierto."""
    return next((s["semestre"] for s in semestres if any(f["estado"] == "disponible" for f in s["filas"])), None)


def contenido(externo, plan):
    av = mi_plan.avance(externo, plan)
    compartido = mi_plan.comparte(externo)
    con_programa = programas.con_programa()
    actual = _por_abrir(av["semestres"])

    def semestre(s):
        faltan = [f for f in s["filas"] if f["asignatura_id"] and f["estado"] != "aprobada"]
        todas = Button(UkIcon("check-check", height=14, width=14), "Aprobé todo este semestre", type="button",
                       id=f"todas-{s['semestre']}", cls=(ButtonT.default, ButtonT.sm, "mt-3"), hx_post=f"{BASE}/semestre/{s['semestre']}",
                       hx_target=f"#{ID}", hx_swap="outerHTML") if len(faltan) > 1 else ""
        return _bloque(s["semestre"], f"{planes.ORDINALES[s['semestre']]} semestre" + (f" · ciclo {s['ciclo']}" if s["ciclo"] else ""),
                       s["filas"], (todas, Ul(*[_fila(f, plan, con_programa) for f in s["filas"]], cls="mt-2 divide-y divide-border")),
                       s["semestre"] == actual)
    electivas = [_bloque("electivas", "Asignaturas electivas", av["electivas"],
                         (P("Marque las que aprobó.", cls=(TextPresets.muted_sm, "mt-2")),
                          Ul(*[_fila(f, plan, con_programa) for f in av["electivas"]], cls="divide-y divide-border")), False)
                 ] if av["electivas"] else []
    return Div(
        Card(Div(Span(f"{av['hechas']} de {av['obligatorias']} obligatorias aprobadas", cls="font-medium"),
                 Span(f"{av['pct']} %", cls="text-2xl font-semibold tabular-nums"),
                 cls="flex items-baseline justify-between gap-2"),
             Progress(value=av["hechas"], max=max(av["obligatorias"], 1), aria_label="Avance en las obligatorias",
                      cls="my-2"),
             P(f"Electivas aprobadas: {av['electivas_aprobadas']}.", cls=TextPresets.muted_sm),
             Div(H3("Puede cursar ahora", cls="text-sm font-semibold mt-3 mb-2"),
                 Ul(*[Li(Span(f["sigla"], cls="font-mono"), f["nombre"],
                         cls="inline-flex items-center gap-1.5 rounded-md bg-primary/10 px-2 py-1 text-xs")
                      for f in av["disponibles"][:12]],
                    Li(f"y {len(av['disponibles']) - 12} más", cls="px-2 py-1 text-xs") if len(av["disponibles"]) > 12 else "",
                    cls="flex flex-wrap gap-2")) if av["disponibles"] else ""),
        *[semestre(s) for s in av["semestres"]], *electivas,
        Card(fh.Form(
            fh.Label(fh.Input(type="checkbox", name="comparte", value="1", id="comparte", checked=compartido or None, cls="uk-checkbox"),
                     Span("Compartir mi avance con mi tutor(a)", cls="text-sm font-medium"), cls="flex items-center gap-2"),
            P("Si lo activa, su tutor(a) ve cuántas obligatorias aprobó y cuáles puede cursar, en las reuniones de tutoría. "
              "Nadie más lo ve, nunca. Se guarda al marcarlo.", cls=TextPresets.muted_sm),
            hx_post=f"{BASE}/compartir", hx_trigger="change", hx_target=f"#{ID}", hx_swap="outerHTML", data_sin_envio=True,
            cls="space-y-2")),
        id=ID, cls="space-y-3")


@rt(BASE)
def get(auth):
    externo, error = _requiere(auth)
    if error:
        return error
    plan = mi_plan.plan_de(externo)
    return pagina(
        "Mi plan de estudios",
        H2("Mi plan de estudios"),
        P("Marque lo que aprobó para ver su avance y qué puede cursar. Es una ayuda personal: solo usted la ve (y su "
          "tutor(a), si usted lo decide), y lo oficial lo emite Kardex.",
          cls=(TextPresets.muted_sm, "mb-4 max-w-3xl")),
        P(f"{plan['programa']} · {plan['nombre']}" + (f" · {plan['resolucion']}" if plan["resolucion"] else ""),
          cls="font-medium mb-4") if plan else "",
        contenido(externo, plan) if plan else Card(P("Su plan de estudios todavía no está registrado en TAU. Avise a la "
                                                      "Dirección de Carrera para que lo registre.", cls="text-sm")),
        usuario=auth)


@rt(f"{BASE}/marca/{{aid}}")
def post(auth, aid: int):
    externo, error = _requiere(auth)
    if error:
        return error
    plan = mi_plan.plan_de(externo)
    if not plan or mi_plan.marcar(externo, aid, plan["id"]) is None:
        return Response("No encontrado", status_code=404)
    return contenido(externo, plan)


@rt(f"{BASE}/semestre/{{semestre}}")
def post(auth, semestre: int):
    """Marca como aprobadas todas las materias de un semestre: quien va avanzado no tiene que tocarlas una por una."""
    externo, error = _requiere(auth)
    if error:
        return error
    plan = mi_plan.plan_de(externo)
    if not plan or mi_plan.marcar_semestre(externo, semestre, plan["id"]) is None:
        return Response("No encontrado", status_code=404)
    return contenido(externo, plan)


@rt(f"{BASE}/compartir")
def post(auth, comparte: str = ""):
    externo, error = _requiere(auth)
    if error:
        return error
    plan = mi_plan.plan_de(externo)
    mi_plan.fijar_comparte(externo, comparte == "1")
    return contenido(externo, plan) if plan else Response("No encontrado", status_code=404)


@rt("/estudiante/programa/{aid}")
def get(auth, aid: int):
    """El programa analítico vigente de una asignatura (información pública de la materia, no personal)."""
    from app.academico.rutas.programas import lectura
    externo, error = _requiere(auth)
    if error:
        return error
    p = programas.vigente(aid)
    a = get_db().q("SELECT sigla, nombre FROM asignatura WHERE id = ?", [aid])
    if not p or not a:
        return Response("Esta materia aún no tiene un programa publicado.", status_code=404)
    return pagina(f"Programa de {a[0]['sigla']}", Div(fh.A(UkIcon("arrow-left", height=14, width=14), "Mi plan de estudios", href=BASE,
                                                       cls="inline-flex items-center gap-1 text-sm text-primary hover:underline mb-4")),
                  H2(f"{a[0]['sigla']} · {a[0]['nombre']}"),
                  P(f"Programa de la gestión {p['tipo']}-{p['anio']}, versión {p['version']}, de {p['nombres']} {p['apellidos']}.",
                    cls=(TextPresets.muted_sm, "mb-4")), lectura(p), usuario=auth)
