"""Testimonios de egresados en la web de la Carrera (PLAN §76, etapa 13).

- Aparecer en la web pide un **permiso aparte** del directorio (que es solo dentro del sistema): el egresado lo da en su
  perfil, escribe su testimonio y, si quiere, sube una foto. Sale con su nombre, año de titulación, ocupación e institución
  (de su perfil), el testimonio y la foto; nunca el correo, la ciudad ni lo demás del directorio.
- La **Dirección de Carrera** (quien gestiona egresados) elige a quiénes destacar. Sale solo quien dio el permiso **y** fue
  destacado. Al retirar el permiso se borran la foto y la marca: nadie queda en la web sin su permiso vigente.
"""
from app.comun import estudiantes, fotos
from app.comun.db import AHORA, auditar, get_db, transaccion
from app.egresados import directorio

MAX_TESTIMONIO = 600


def guardar(externo_id: int, d: dict, jpeg: bytes | None = None) -> list[str]:
    """Guarda el permiso, el testimonio y la foto (ya procesada con `fotos.procesar`). `d["quitar_foto"]` la borra."""
    if not estudiantes.es_egresado(externo_id):
        return ["Solo los egresados titulados aparecen en la web."]
    acepta = str(d.get("web") or "") in ("1", "on", "true")
    testimonio = (d.get("testimonio") or "").strip()
    p = directorio.perfil(externo_id)
    errores = []
    if len(testimonio) > MAX_TESTIMONIO:
        errores.append(f"El testimonio admite hasta {MAX_TESTIMONIO} caracteres.")
    if acepta and not testimonio:
        errores.append("Escriba su testimonio para aparecer en la web.")
    if acepta and not (p and p["ocupacion"]):
        errores.append("Cuente primero a qué se dedica hoy, en «Mi perfil de egresado» (arriba), y guárdelo.")
    if errores:
        return errores
    with transaccion():
        if not p:
            get_db().t.perfil_egresado.insert(externo_id=externo_id)
            p = directorio.perfil(externo_id)
        foto = p["foto"]
        if not acepta or d.get("quitar_foto"):
            fotos.borrar(foto, egresados=True)
            foto = None
        if acepta and jpeg:
            foto = fotos.guardar(externo_id, jpeg, foto, egresados=True)
        get_db().execute(
            f"""UPDATE perfil_egresado SET testimonio = ?, foto = ?,
                   web_consentimiento_en = CASE WHEN ? THEN COALESCE(web_consentimiento_en, {AHORA}) END,
                   web_destacado = CASE WHEN ? THEN web_destacado ELSE 0 END WHERE externo_id = ?""",
            [testimonio or None, foto, int(acepta), int(acepta), externo_id])
    auditar(None, "testimonio_egresado", "persona_externa", externo_id, "acepta la web" if acepta else "sin permiso para la web")
    return []


def _consulta(donde: str, params: list) -> list[dict]:
    return get_db().q(
        f"""SELECT p.externo_id AS id, pe.nombres, pe.apellidos, MAX(es.fecha_titulacion) AS fecha_titulacion, p.ocupacion,
                   p.institucion, p.testimonio, p.foto, p.web_destacado, p.web_consentimiento_en
            FROM perfil_egresado p JOIN persona_externa pe ON pe.id = p.externo_id
            JOIN estudiante es ON es.externo_id = pe.id AND es.estado = 'titulado' AND es.fecha_titulacion IS NOT NULL
            WHERE p.web_consentimiento_en IS NOT NULL AND p.testimonio IS NOT NULL {donde}
            GROUP BY p.externo_id ORDER BY MAX(es.fecha_titulacion) DESC, pe.apellidos, pe.nombres""", params)


def con_permiso() -> list[dict]:
    """Los que aceptaron aparecer en la web, destacados o no (para que la Dirección elija)."""
    return _consulta("", [])


def en_la_web(eid: int | None = None) -> list[dict]:
    """Los que salen en la web: con permiso vigente y destacados por la Dirección."""
    return _consulta("AND p.web_destacado = 1 AND (? IS NULL OR p.externo_id = ?)", [eid, eid])


def destacar(externo_id: int, si: bool, uid: int) -> list[str]:
    if not any(t["id"] == externo_id for t in con_permiso()):
        return ["Ese egresado no dio permiso para aparecer en la web."]
    get_db().execute("UPDATE perfil_egresado SET web_destacado = ? WHERE externo_id = ?", [int(si), externo_id])
    auditar(uid, "destacar_testimonio" if si else "quitar_testimonio", "persona_externa", externo_id,
            "en la web" if si else "fuera de la web")
    return []
