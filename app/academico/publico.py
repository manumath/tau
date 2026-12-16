"""Plan de estudios para la web pública: lo que entregan `/api/v1/planes` y `/api/v1/asignaturas` (PLAN §76).

Decisiones del 14-dic-2026:

- Salen solo los planes **vigentes** y **en proceso de cierre**. Nunca un plan en elaboración (borrador, PLAN §65) ni uno
  cerrado.
- Una asignatura sale solo si está en alguno de esos planes, y de ella solo esos planes.
- Su programa analítico es la última versión **publicada** (`programas.vigente`), sin el nombre de quien lo escribió, y
  solo con el módulo de oferta activo (es de ese módulo). Los borradores no salen.
- No salen los recursos (apuntes, exámenes pasados) ni quién dicta cada materia.

Las claves van sin tildes, para que se usen con comodidad desde otro programa; los textos, como en la interfaz.
"""
from app.academico import competencias, docentes_publico, gestiones, menciones, planes, programas
from app.comun import config, modulos
from app.comun.db import get_db

ESTADOS_PUBLICOS = ("vigente", "cierre")


def _url(camino: str) -> str:
    return f"{config.URL_BASE}{camino}"


def _lineas(texto: str | None) -> list[str]:
    return [x.strip() for x in (texto or "").splitlines() if x.strip()]


def _nombre_semestre(n: int) -> str:
    return f"{planes.ORDINALES[n]} semestre" if 0 < n < len(planes.ORDINALES) else f"Semestre {n}"


def plan_publico(pid: int) -> dict | None:
    """El plan, si se publica (vigente o en proceso de cierre)."""
    p = planes.obtener(pid)
    return p if p and p["estado"] in ESTADOS_PUBLICOS else None


def _titulos() -> dict[int, str | None]:
    return {f["id"]: f["titulo"] for f in get_db().q("SELECT id, titulo FROM programa")}


def _resumen(p: dict, titulos: dict) -> dict:
    return {"id": p["id"], "programa": p["programa"], "nivel": p["nivel"], "nivel_texto": planes.NIVELES[p["nivel"]],
            "titulo": titulos.get(p["programa_id"]), "plan": p["nombre"], "resolucion": p["resolucion"],
            "vigente_desde": p["vigente_desde"], "ultimo_ingreso": p["vigente_hasta"], "estado": p["estado"],
            "estado_texto": planes.ESTADOS[p["estado"]], "url": _url(f"/api/v1/planes/{p['id']}")}


def listar() -> list[dict]:
    """Planes publicados, del más reciente al más antiguo y, en cada año, licenciaturas antes que maestrías."""
    titulos = _titulos()
    return [{**_resumen(p, titulos), "asignaturas": p["n_asignaturas"]}
            for p in planes.listar() if p["estado"] in ESTADOS_PUBLICOS]


def _horas(f: dict, plan: dict) -> tuple[dict, int | None]:
    """Horas semanales de la fila y su total en el semestre (horas semanales × semanas, en un plan por horas)."""
    t, p, lab = f["horas_teoricas"], f["horas_practicas"], f["horas_laboratorio"]
    total = (t or 0) + (p or 0) + (lab or 0)
    semanas = plan["semanas_semestre"] if plan["sistema"] == "horas" else None
    return ({"teoria": t, "practica": p, "laboratorio": lab, "total": total or None},
            total * semanas if total and semanas else None)


def _fila(f: dict, plan: dict, niveles: dict, codigos: dict, con_programa: set) -> dict:
    semanales, semestre = _horas(f, plan)
    casilla = f["asignatura_id"] is None
    return {"sigla": f["sigla"], "nombre": f["nombre"] or planes.TIPOS[f["tipo"]], "tipo": f["tipo"],
            "tipo_texto": planes.TIPOS[f["tipo"]], "casilla_electiva": casilla, "semestre": f["semestre"],
            "ciclo": f["ciclo"], "horas_semanales": semanales, "horas_semestre": semestre, "creditos": f["creditos"],
            "requisitos": f["requisitos"], "linea_formativa": f["linea_formativa"],
            "competencias": [{"codigo": codigos[cid], "nivel": nivel} for (cid, aid), nivel in niveles.items()
                             if aid == f["asignatura_id"]],
            "programa_publicado": f["asignatura_id"] in con_programa,
            "url": None if casilla else _url(f"/api/v1/asignaturas/{f['sigla']}")}


def _totales(plan: dict) -> dict:
    """Los totales que declara el documento del plan; si falta alguno, la suma de sus asignaturas."""
    calculados = planes.totales(plan["id"])
    if plan["sistema"] == "creditos":
        declarado, suma = calculados["en créditos"]
        return {"creditos": declarado or suma}
    res = {clave: declarado or suma for clave, (declarado, suma) in
           zip(("horas_teoria", "horas_practica", "horas_laboratorio"), calculados.values())}
    return {**res, "horas_total": sum(v or 0 for v in res.values())}


def _con_programa() -> set[int]:
    return programas.con_programa() if modulos.activo("oferta") else set()


def ficha(pid: int) -> dict | None:
    """Todo el plan: datos, perfil de egreso, ciclos, competencias, menciones, malla por semestre y electivas."""
    plan = plan_publico(pid)
    if not plan:
        return None
    comps = competencias.listar(pid)
    codigos = {c["id"]: c["codigo"] for c in comps}
    niveles = competencias.niveles(pid)
    con_programa = _con_programa()
    semestres: dict[int, dict] = {}
    electivas: dict[str, dict] = {}
    otras = []
    for f in planes.asignaturas(pid):
        fila = _fila(f, plan, niveles, codigos, con_programa)
        if f["semestre"] is not None:
            semestres.setdefault(f["semestre"], {"semestre": f["semestre"], "nombre": _nombre_semestre(f["semestre"]),
                                                 "ciclo": f["ciclo"], "asignaturas": []})["asignaturas"].append(fila)
        elif f["tipo"] in planes.GRUPOS_ELECTIVAS:
            electivas.setdefault(f["tipo"], {"grupo": f["tipo"], "nombre": planes.GRUPOS_ELECTIVAS[f["tipo"]],
                                             "asignaturas": []})["asignaturas"].append(fila)
        else:
            otras.append(fila)
    unidad = "créditos" if plan["sistema"] == "creditos" else "horas"
    return {
        **_resumen(plan, _titulos()),
        "sistema": plan["sistema"], "semanas_por_semestre": plan["semanas_semestre"],
        "horas_por_credito": plan["horas_por_credito"], "duracion_semestres": plan["duracion_semestres"],
        "nota_minima": plan["nota_minima"], "perfil_de_egreso": plan["perfil_egreso"],
        "ciclos": [{"nombre": c["nombre"], "desde": c["semestre_desde"], "hasta": c["semestre_hasta"]}
                   for c in get_db().q("SELECT * FROM plan_ciclo WHERE plan_id = ? ORDER BY semestre_desde", [pid])],
        "competencias": [{"codigo": c["codigo"], "tipo": c["tipo"], "tipo_texto": competencias.TIPOS[c["tipo"]],
                          "enunciado": c["enunciado"]} for c in comps],
        "menciones": [{"nombre": m["nombre"], "descripcion": m["descripcion"], "semestre_eleccion": m["semestre_eleccion"],
                       "minimo_asignaturas": m["minimo_asignaturas"], "minimo": m["minimo_medida"], "unidad_minimo": unidad,
                       "asignaturas": [{"sigla": a["sigla"], "nombre": a["asignatura"], "obligatoria": bool(a["obligatoria"])}
                                       for a in m["asignaturas"]]} for m in menciones.listar(pid)],
        "semestres": [semestres[n] for n in sorted(semestres)],
        "electivas": list(electivas.values()),
        "otras_asignaturas": otras,
        "totales": _totales(plan),
    }


def _programa(aid: int) -> dict | None:
    """Última versión publicada del programa analítico, sin su autor."""
    v = programas.vigente(aid) if modulos.activo("oferta") else None
    if not v:
        return None
    return {"gestion": gestiones.nombre(v), "version": v["version"], "publicado_en": (v["publicado_en"] or "")[:10] or None,
            "objetivos": v["objetivos"], "contenido": _lineas(v["contenido"]), "metodologia": v["metodologia"],
            "evaluacion": v["evaluacion"], "bibliografia": _lineas(v["bibliografia"])}


def asignatura(sigla: str) -> dict | None:
    """La asignatura, si está en algún plan publicado: en qué planes y cómo, y su programa publicado."""
    filas = get_db().q("SELECT * FROM asignatura WHERE sigla = ?", [sigla.strip().upper()])
    if not filas:
        return None
    a = filas[0]
    pids = [f["plan_id"] for f in get_db().q(
        f"""SELECT DISTINCT pa.plan_id FROM plan_asignatura pa JOIN plan_estudios p ON p.id = pa.plan_id
            WHERE pa.asignatura_id = ? AND p.estado IN ({",".join("?" * len(ESTADOS_PUBLICOS))})
            ORDER BY p.vigente_desde DESC, p.id""", [a["id"], *ESTADOS_PUBLICOS])]
    if not pids:
        return None
    titulos, con_programa, en_planes = _titulos(), _con_programa(), []
    for pid in pids:
        plan = planes.obtener(pid)
        comps = competencias.listar(pid)
        codigos = {c["id"]: c["codigo"] for c in comps}
        niveles = competencias.niveles(pid)
        enunciados = {c["codigo"]: c["enunciado"] for c in comps}
        for f in planes.asignaturas(pid):
            if f["asignatura_id"] != a["id"]:
                continue
            fila = _fila(f, plan, niveles, codigos, con_programa)
            for c in fila["competencias"]:
                c["enunciado"] = enunciados[c["codigo"]]
            resumen = _resumen(plan, titulos)
            en_planes.append({"plan": {k: resumen[k] for k in ("id", "programa", "plan", "estado", "url")},
                              **{k: fila[k] for k in ("tipo", "tipo_texto", "semestre", "ciclo", "horas_semanales",
                                                      "horas_semestre", "creditos", "requisitos", "competencias")}})
    gestion, docentes = docentes_publico.de_la_asignatura(a["id"])
    return {"sigla": a["sigla"], "nombre": a["nombre"], "departamento": a["departamento"],
            "de_la_carrera": bool(a["de_la_carrera"]), "linea_formativa": a["linea_formativa"],
            "planes": en_planes, "programa": _programa(a["id"]), "gestion": gestion, "docentes": docentes}
