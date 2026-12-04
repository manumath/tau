"""Gestión del plan de mejora: ejecución de la bolsa por fuente y año, compromisos de unidades externas e informe anual
(PLAN §75, prioridad 3; plan de mejora, actividades 9.3 y 14.1).

- **Ejecución:** cada actividad tiene un presupuesto y una fuente (`actividad_mejora`); lo ejecutado se registra en
  `gasto_mejora`. El tablero compara lo previsto con lo ejecutado por fuente y por año, contra la bolsa total del plan.
- **Compromisos:** las unidades externas que figuran como responsables de actividades (DEAGEC, DTIC…) deben comprometer su
  apoyo. Se registra la nota enviada y la respuesta; una actividad abierta que depende de una unidad sin compromiso se
  señala como «sin apoyo comprometido».
"""
import re
from datetime import date

from app.calidad import actividades_mejora, mejora
from app.comun import unidades
from app.comun.db import auditar, get_db

ESTADOS_COMPROMISO = {"sin_nota": "Sin nota enviada", "nota_enviada": "Nota enviada, sin respuesta",
                      "comprometido": "Comprometido", "rechazado": "No compromete"}
SIN_FUENTE = "Sin fuente"
_SIGLA = re.compile(r"\b[A-ZÁÉÍÓÚÑ]{3,8}\b")


def _fuente(texto) -> str:
    return (texto or "").strip() or SIN_FUENTE


def _fecha(v, errores, campo, obligatoria=True):
    v = (v or "").strip()
    if not v:
        if obligatoria:
            errores.append(f"Indique {campo}.")
        return None
    try:
        return date.fromisoformat(v).isoformat()
    except ValueError:
        errores.append(f"Revise {campo}.")
        return None


# --- Bolsa y gastos -----------------------------------------------------------------------------------------------------

def bolsa(mid: int) -> float | None:
    f = get_db().q("SELECT bolsa_mejora FROM marco_calidad WHERE id = ?", [mid])
    return f[0]["bolsa_mejora"] if f else None


def fijar_bolsa(mid: int, texto: str, uid: int) -> list[str]:
    errores: list[str] = []
    monto = actividades_mejora._numero(texto, "La bolsa", errores)
    if not errores and monto is not None and monto < 0:
        errores.append("La bolsa no puede ser negativa.")
    if errores:
        return errores
    get_db().execute("UPDATE marco_calidad SET bolsa_mejora = ? WHERE id = ?", [monto, mid])
    auditar(uid, "bolsa_mejora", "marco_calidad", mid, "bolsa del plan fijada")
    return []


def gastos(mid: int, actividad_id: int | None = None) -> list[dict]:
    donde, args = ("AND g.actividad_id = ?", [actividad_id]) if actividad_id else ("", [])
    return get_db().q(
        f"""SELECT g.*, t.codigo AS actividad_codigo, t.descripcion AS actividad FROM gasto_mejora g
            JOIN actividad_mejora t ON t.id = g.actividad_id JOIN accion_mejora a ON a.id = t.accion_id
            WHERE a.marco_id = ? {donde} ORDER BY g.fecha DESC, g.id DESC""", [mid, *args])


def validar_gasto(d: dict, evidencias_validas: set[int]) -> tuple[dict, list[str]]:
    errores: list[str] = []
    x = {"concepto": (d.get("concepto") or "").strip()[:300], "fuente": (d.get("fuente") or "").strip()[:100] or None}
    if not x["concepto"]:
        errores.append("Escriba en qué se gastó.")
    x["monto"] = actividades_mejora._numero(d.get("monto"), "El monto", errores)
    if x["monto"] is None and not errores:
        errores.append("Indique el monto en bolivianos.")
    elif x["monto"] is not None and x["monto"] <= 0:
        errores.append("El monto debe ser mayor que cero.")
    x["fecha"] = _fecha(d.get("fecha"), errores, "la fecha del gasto")
    if x["fecha"] and x["fecha"] > date.today().isoformat():
        errores.append("La fecha del gasto no puede ser futura.")
    e = str(d.get("evidencia_id") or "").strip()
    x["evidencia_id"] = int(e) if e.isdigit() and int(e) in evidencias_validas else None
    if e and x["evidencia_id"] is None:
        errores.append("Elija una evidencia del repositorio.")
    return x, errores


def registrar_gasto(t: dict, x: dict, uid: int) -> int:
    gid = get_db().t.gasto_mejora.insert(actividad_id=t["id"], registrado_por=uid, **x)["id"]
    auditar(uid, "gasto_mejora", "actividad_mejora", t["id"], f"Bs {x['monto']:.2f}")
    return gid


def quitar_gasto(mid: int, gid: int, uid: int) -> bool:
    if not any(g["id"] == gid for g in gastos(mid)):
        return False
    get_db().execute("DELETE FROM gasto_mejora WHERE id = ?", [gid])
    auditar(uid, "gasto_mejora_quitar", "gasto_mejora", gid, "gasto quitado")
    return True


def ejecucion(mid: int) -> dict:
    """{bolsa, previsto, ejecutado, saldo, por_fuente, por_anio, actividades}: por fuente, lo previsto y lo ejecutado; por
    año, lo ejecutado; por actividad (solo las que tienen presupuesto o gastos), previsto y ejecutado."""
    acts = actividades_mejora.de_marco(mid)
    gs = gastos(mid)
    por_fuente: dict[str, dict] = {}
    for t in acts:
        if t["presupuesto"] and t["estado"] != "cancelada":
            f = por_fuente.setdefault(_fuente(t["fuente"]), {"previsto": 0.0, "ejecutado": 0.0})
            f["previsto"] += t["presupuesto"]
    por_anio: dict[str, float] = {}
    ejec_act: dict[int, float] = {}
    for g in gs:
        f = por_fuente.setdefault(_fuente(g["fuente"]), {"previsto": 0.0, "ejecutado": 0.0})
        f["ejecutado"] += g["monto"]
        por_anio[g["fecha"][:4]] = por_anio.get(g["fecha"][:4], 0.0) + g["monto"]
        ejec_act[g["actividad_id"]] = ejec_act.get(g["actividad_id"], 0.0) + g["monto"]
    filas = [{**t, "ejecutado": ejec_act.get(t["id"], 0.0)} for t in acts if t["presupuesto"] or t["id"] in ejec_act]
    previsto = sum(f["previsto"] for f in por_fuente.values())
    ejecutado = sum(f["ejecutado"] for f in por_fuente.values())
    b = bolsa(mid)
    return {"bolsa": b, "previsto": previsto, "ejecutado": ejecutado, "saldo": None if b is None else b - ejecutado,
            "por_fuente": dict(sorted(por_fuente.items())), "por_anio": dict(sorted(por_anio.items())),
            "actividades": filas, "excede": [f for f in filas if f["presupuesto"] and f["ejecutado"] > f["presupuesto"]]}


# --- Compromisos de unidades externas -----------------------------------------------------------------------------------

def _propias() -> set[str]:
    """Siglas de las unidades de la propia universidad (no son «externas»), y de los órganos de decisión."""
    return {u["sigla"] for u in unidades.todas() if u["sigla"]} | {"HCC", "HCF", "HCU", "SIAC"}


def unidades_de(t: dict, propias: set[str] | None = None) -> set[str]:
    """Siglas de las unidades externas que figuran como responsables de la actividad."""
    propias = _propias() if propias is None else propias
    return {s for s in _SIGLA.findall(t.get("unidad_responsable") or "") if s not in propias}


def compromisos(mid: int) -> list[dict]:
    """Una fila por unidad citada en el plan o con registro propio, con su estado y las actividades que dependen de ella."""
    propias = _propias()
    acts = actividades_mejora.de_marco(mid)
    citadas: dict[str, list[dict]] = {}
    for t in acts:
        if t["estado"] != "cancelada":
            for u in unidades_de(t, propias):
                citadas.setdefault(u, []).append(t)
    reg = {f["unidad"]: f for f in get_db().q("SELECT * FROM compromiso_unidad WHERE marco_id = ?", [mid])}
    filas = []
    for u in sorted(set(citadas) | set(reg)):
        f = reg.get(u) or {"id": None, "unidad": u, "estado": "sin_nota", "nota_enviada_en": None, "respuesta_en": None,
                           "detalle": None, "evidencia_id": None}
        filas.append({**f, "actividades": citadas.get(u, [])})
    return filas


def sin_apoyo(mid: int) -> dict[int, list[str]]:
    """{actividad_id: unidades sin compromiso} de las actividades abiertas que dependen de una unidad que no comprometió."""
    pendientes = {c["unidad"] for c in compromisos(mid) if c["estado"] != "comprometido"}
    res = {}
    for t in actividades_mejora.de_marco(mid):
        if t["estado"] in mejora.ABIERTAS:
            falta = sorted(unidades_de(t) & pendientes)
            if falta:
                res[t["id"]] = falta
    return res


def guardar_compromiso(mid: int, unidad: str, d: dict, evidencias_validas: set[int], uid: int) -> list[str]:
    errores: list[str] = []
    unidad = (unidad or "").strip().upper()
    if not _SIGLA.fullmatch(unidad):
        return ["La unidad se indica con su sigla (DEAGEC, DTIC…)."]
    estado = d.get("estado") or ""
    if estado not in ESTADOS_COMPROMISO:
        errores.append("Elija el estado del compromiso.")
    enviada = _fecha(d.get("nota_enviada_en"), errores, "la fecha de la nota", obligatoria=estado != "sin_nota")
    respuesta = _fecha(d.get("respuesta_en"), errores, "la fecha de la respuesta",
                       obligatoria=estado in ("comprometido", "rechazado"))
    if enviada and respuesta and respuesta < enviada:
        errores.append("La respuesta no puede ser anterior a la nota.")
    e = str(d.get("evidencia_id") or "").strip()
    evidencia = int(e) if e.isdigit() and int(e) in evidencias_validas else None
    if e and evidencia is None:
        errores.append("Elija una evidencia del repositorio.")
    if errores:
        return errores
    if estado == "sin_nota":
        enviada = respuesta = None
    elif estado == "nota_enviada":
        respuesta = None
    get_db().execute(
        """INSERT INTO compromiso_unidad (marco_id, unidad, estado, nota_enviada_en, respuesta_en, detalle, evidencia_id,
                                          actualizado_por, actualizado_en)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
           ON CONFLICT (marco_id, unidad) DO UPDATE SET estado = excluded.estado, nota_enviada_en = excluded.nota_enviada_en,
               respuesta_en = excluded.respuesta_en, detalle = excluded.detalle, evidencia_id = excluded.evidencia_id,
               actualizado_por = excluded.actualizado_por, actualizado_en = excluded.actualizado_en""",
        [mid, unidad, estado, enviada, respuesta, (d.get("detalle") or "").strip()[:1000] or None, evidencia, uid])
    auditar(uid, "compromiso_unidad", "marco_calidad", mid, f"{unidad}: {estado}")
    return []


# --- Informe anual ------------------------------------------------------------------------------------------------------

def reprogramaciones_del_anio(mid: int, anio: int) -> list[dict]:
    return get_db().q(
        """SELECT r.*, t.codigo AS actividad_codigo, t.descripcion AS actividad FROM reprogramacion_mejora r
           JOIN actividad_mejora t ON t.id = r.actividad_id JOIN accion_mejora a ON a.id = t.accion_id
           WHERE a.marco_id = ? AND r.estado = 'aprobada' AND substr(r.resuelta_en, 1, 4) = ? ORDER BY r.resuelta_en""",
        [mid, str(anio)])


def informe_anual(mid: int, anio: int) -> dict:
    """Avance por acción, reprogramaciones aprobadas del año, ejecución y compromisos: base del informe para el HCC."""
    tablero = [a for a in actividades_mejora.tablero(mid) if str(anio) in a["anios"] or a["estado"] == "cumplida"]
    e = ejecucion(mid)
    del_anio = [g for g in gastos(mid) if g["fecha"][:4] == str(anio)]
    return {"anio": anio, "acciones": tablero, "reprogramaciones": reprogramaciones_del_anio(mid, anio),
            "ejecucion": e, "ejecutado_anio": sum(g["monto"] for g in del_anio), "compromisos": compromisos(mid),
            "sin_apoyo": len(sin_apoyo(mid))}
