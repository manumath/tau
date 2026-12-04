"""Reclamos y sugerencias del personal con respuesta trazable (PLAN §75, prioridad 3; plan de mejora, actividad 15.3).

Una segunda vía del buzón, **no anónima**: los docentes e investigadores envían un reclamo o una sugerencia con su cuenta;
cada uno recibe un número de caso (R-AAAA-NNN), tiene un responsable y un historial, y su autor ve la respuesta. Lo atienden
quienes tienen `gestionar_reclamos`. Las notas internas solo las ven quienes atienden. El buzón de los estudiantes
(`consulta`, con su opción anónima) no cambia (PLAN §67).
"""
from datetime import date, datetime

from app.comun import notificaciones, permisos, usuarios
from app.comun.db import auditar, get_db, transaccion

TIPOS = {"reclamo": "Reclamo", "sugerencia": "Sugerencia"}
ESTADOS = {"recibido": "Recibido", "en_atencion": "En atención", "respondido": "Respondido", "cerrado": "Cerrado"}
EVENTOS = {"recibido": "Recibido", "asignado": "Asignado", "nota": "Nota", "respondido": "Respondido", "cerrado": "Cerrado"}
ABIERTOS = ("recibido", "en_atencion")


def puede_gestionar(auth: dict | None) -> bool:
    return bool(auth) and permisos.puede(auth, "gestionar_reclamos")


def puede_enviar(auth: dict | None) -> bool:
    """Cualquier cuenta del personal (no las de estudiante, que tienen su buzón)."""
    return bool(auth) and not auth.get("solo_estudiante")


def gestores() -> list[dict]:
    res = []
    for u in usuarios.listar():
        completo = usuarios.por_id(u["id"])
        if u["activo"] and permisos.puede(completo, "gestionar_reclamos"):
            res.append(completo)
    return res


def _evento(rid: int, uid: int | None, evento: str, detalle: str | None = None, visible: int = 1):
    get_db().t.reclamo_evento.insert(reclamo_id=rid, usuario_id=uid, evento=evento, detalle=detalle, visible=visible)


def _numero(anio: int) -> str:
    n = get_db().q("SELECT COUNT(*) AS n FROM reclamo WHERE numero LIKE ?", [f"R-{anio}-%"])[0]["n"]
    return f"R-{anio}-{n + 1:03d}"


def enviar(uid: int, tipo: str, asunto: str, texto: str) -> tuple[int | None, list[str]]:
    asunto, texto = (asunto or "").strip(), (texto or "").strip()
    if tipo not in TIPOS:
        return None, ["Elija si es un reclamo o una sugerencia."]
    if not asunto or len(asunto) > 150:
        return None, ["Escriba el asunto (hasta 150 caracteres)."]
    if len(texto) < 10 or len(texto) > 4000:
        return None, ["Cuente su caso con un poco más de detalle (de 10 a 4.000 caracteres)."]
    with transaccion():
        rid = get_db().t.reclamo.insert(numero=_numero(date.today().year), usuario_id=uid, tipo=tipo, asunto=asunto,
                                        texto=texto)["id"]
        _evento(rid, uid, "recibido")
    r = obtener(rid)
    auditar(uid, "enviar_reclamo", "reclamo", rid, f"{r['numero']} ({TIPOS[tipo].lower()})")
    for g in gestores():
        notificaciones.avisar(g, f"{TIPOS[tipo]} nuevo del personal: {r['numero']}", asunto, f"/servicios/reclamos/{rid}")
    return rid, []


def obtener(rid: int) -> dict | None:
    f = get_db().q("""SELECT r.*, u.nombres, u.apellidos, g.nombres AS resp_nombres, g.apellidos AS resp_apellidos
                      FROM reclamo r JOIN usuario u ON u.id = r.usuario_id LEFT JOIN usuario g ON g.id = r.responsable_id
                      WHERE r.id = ?""", [rid])
    return f[0] if f else None


def puede_ver(auth: dict | None, r: dict) -> bool:
    return bool(auth) and (r["usuario_id"] == auth["id"] or puede_gestionar(auth))


def mios(uid: int) -> list[dict]:
    return get_db().q("SELECT * FROM reclamo WHERE usuario_id = ? ORDER BY id DESC", [uid])


def listar(estado: str = "") -> list[dict]:
    return get_db().q(
        """SELECT r.*, u.nombres, u.apellidos, g.apellidos AS resp_apellidos FROM reclamo r JOIN usuario u ON u.id = r.usuario_id
           LEFT JOIN usuario g ON g.id = r.responsable_id WHERE (:e = '' OR r.estado = :e)
           ORDER BY r.estado IN ('respondido', 'cerrado'), r.creado_en DESC, r.id DESC""", {"e": estado})


def historial(rid: int, interno: bool) -> list[dict]:
    return get_db().q(
        """SELECT e.*, u.nombres, u.apellidos FROM reclamo_evento e LEFT JOIN usuario u ON u.id = e.usuario_id
           WHERE e.reclamo_id = ? AND (? OR e.visible = 1) ORDER BY e.id""", [rid, int(interno)])


def asignar(rid: int, responsable_id: int, auth: dict) -> list[str]:
    r = obtener(rid)
    if not r or not puede_gestionar(auth) or r["estado"] not in ABIERTOS:
        return ["No puede asignar ese caso."]
    if responsable_id not in {g["id"] for g in gestores()}:
        return ["Elija a alguien que atienda reclamos."]
    with transaccion():
        get_db().execute("UPDATE reclamo SET responsable_id = ?, estado = 'en_atencion' WHERE id = ?", [responsable_id, rid])
        quien = usuarios.por_id(responsable_id)
        _evento(rid, auth["id"], "asignado", f"{quien['nombres']} {quien['apellidos']}")
    auditar(auth["id"], "asignar_reclamo", "reclamo", rid, r["numero"])
    notificaciones.avisar(usuarios.por_id(responsable_id), f"Le asignaron el caso {r['numero']}", r["asunto"],
                          f"/servicios/reclamos/{rid}")
    return []


def anotar(rid: int, texto: str, auth: dict, interna: bool) -> list[str]:
    r = obtener(rid)
    texto = (texto or "").strip()
    if not r or not puede_gestionar(auth):
        return ["No puede anotar en ese caso."]
    if not texto or len(texto) > 2000:
        return ["Escriba la nota (hasta 2.000 caracteres)."]
    _evento(rid, auth["id"], "nota", texto, 0 if interna else 1)
    return []


def responder(rid: int, respuesta: str, auth: dict) -> list[str]:
    r = obtener(rid)
    if not r or not puede_gestionar(auth) or r["estado"] not in ABIERTOS:
        return ["No puede responder ese caso."]
    respuesta = (respuesta or "").strip()
    if not respuesta or len(respuesta) > 5000:
        return ["Escriba la respuesta (hasta 5.000 caracteres)."]
    with transaccion():
        get_db().execute("""UPDATE reclamo SET estado = 'respondido', respuesta = ?, respondido_por = ?, respondido_en = datetime('now'),
                            responsable_id = COALESCE(responsable_id, ?) WHERE id = ?""", [respuesta, auth["id"], auth["id"], rid])
        _evento(rid, auth["id"], "respondido")
    auditar(auth["id"], "responder_reclamo", "reclamo", rid, r["numero"])
    notificaciones.avisar(usuarios.por_id(r["usuario_id"]), f"Respondieron su caso {r['numero']}", respuesta[:200],
                          f"/servicios/reclamos/{rid}")
    return []


def cerrar(rid: int, auth: dict) -> list[str]:
    r = obtener(rid)
    if not r or not puede_gestionar(auth) or r["estado"] == "cerrado":
        return ["No puede cerrar ese caso."]
    if r["estado"] != "respondido":
        return ["Responda el caso antes de cerrarlo."]
    get_db().execute("UPDATE reclamo SET estado = 'cerrado' WHERE id = ?", [rid])
    _evento(rid, auth["id"], "cerrado")
    return []


def atendidos(anio: int) -> tuple[int, int, float | None]:
    """(respondidos o cerrados, recibidos, días promedio hasta la respuesta) de los reclamos y sugerencias del año."""
    filas = get_db().q("SELECT estado, creado_en, respondido_en FROM reclamo WHERE substr(creado_en, 1, 4) = ?", [str(anio)])
    resp = [f for f in filas if f["respondido_en"]]
    dias = [(datetime.fromisoformat(f["respondido_en"]) - datetime.fromisoformat(f["creado_en"])).total_seconds() / 86400
            for f in resp]
    return len(resp), len(filas), (sum(dias) / len(dias) if dias else None)
