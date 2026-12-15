"""Trabajos de grado dirigidos: el puente entre el trámite de grado (Servicios) y los productos del tutor (Investigación),
PLAN §76, etapa 3.

- Cuando se aprueba el perfil de un trabajo, su tutor recibe un aviso para registrarlo como producto («Trabajo de Grado
  dirigido» o «Tesis de Maestría dirigida», según el nivel del programa). El formulario llega lleno con el trámite y el
  producto queda ligado a él (`producto.tramite_id`, siempre el id del **perfil**, que es la raíz del trabajo).
- Cuando el trabajo se defiende (o no se aprueba), el tutor recibe otro aviso para actualizar el estado del producto.
  TAU no lo cambia solo: el producto es del docente y él lo confirma.

Lee las tablas de los dos módulos y no importa de ninguno de los dos paquetes: cada lado llama a este archivo. Con el
módulo de investigación o el de grado apagado, no hay nada que registrar ni avisos.
"""
from app.comun import modulos, notificaciones, usuarios
from app.comun.db import get_db
from app.comun.estudiantes import TIPO_TESIS, TIPO_TESIS_MAESTRIA

TIPO_POR_NIVEL = {"licenciatura": TIPO_TESIS, "maestria": TIPO_TESIS_MAESTRIA}
URL = "/productos"          # «Mis productos»: ahí están los trabajos por registrar o actualizar


def activo() -> bool:
    return modulos.activo("investigacion") and modulos.activo("grado")


def _perfil(perfil_id: int) -> dict | None:
    filas = get_db().q("""SELECT t.id, t.titulo, t.tutor_id, t.externo_id, t.estado, t.creado_en,
                                 pe.nombres, pe.apellidos, pr.nombre AS programa, COALESCE(pr.nivel, 'licenciatura') AS nivel
                          FROM tramite_grado t JOIN persona_externa pe ON pe.id = t.externo_id
                          LEFT JOIN programa pr ON pr.id = t.programa_id
                          WHERE t.id = ? AND t.tipo = 'perfil'""", [perfil_id])
    return filas[0] if filas else None


def estado(perfil_id: int) -> tuple[str, str | None]:
    """→ ('en_curso' | 'defendido' | 'no_aprobado', fecha de la defensa). Lo decide el último documento final."""
    finales = get_db().q("""SELECT estado, defensa_en FROM tramite_grado WHERE perfil_id = ? AND tipo = 'final'
                            ORDER BY id DESC""", [perfil_id])
    defendido = next((f for f in finales if f["estado"] == "defendido"), None)
    if defendido:
        return "defendido", defendido["defensa_en"]
    if finales and finales[0]["estado"] in ("reprobado", "rechazado"):
        return "no_aprobado", None
    return "en_curso", None


def producto_de(perfil_id: int) -> int | None:
    filas = get_db().q("SELECT id FROM producto WHERE tramite_id = ?", [perfil_id])
    return filas[0]["id"] if filas else None


def por_registrar(uid: int) -> list[dict]:
    """Trabajos con el perfil aprobado que la persona tutora y aún no registró como producto."""
    if not activo():
        return []
    filas = get_db().q("""SELECT t.id FROM tramite_grado t WHERE t.tipo = 'perfil' AND t.estado = 'aprobado'
                            AND t.tutor_id = ? AND NOT EXISTS (SELECT 1 FROM producto p WHERE p.tramite_id = t.id)
                          ORDER BY t.id DESC""", [uid])
    return [_perfil(f["id"]) for f in filas]


def por_actualizar(uid: int) -> list[dict]:
    """Productos de la persona ligados a un trabajo cuyo estado ya no coincide: defendido pero el producto sigue «en
    preparación», o no aprobado. Cada uno: producto_id, titulo, estado del trabajo y fecha de la defensa."""
    if not activo():
        return []
    res = []
    for f in get_db().q("""SELECT p.id, p.titulo, p.estado_publicacion, p.tramite_id FROM producto p
                           JOIN producto_autor pa ON pa.producto_id = p.id AND pa.investigador_id = ?
                           WHERE p.tramite_id IS NOT NULL ORDER BY p.id DESC""", [uid]):
        e, defensa = estado(f["tramite_id"])
        if (e == "defendido" and f["estado_publicacion"] != "publicado") or e == "no_aprobado":
            res.append({"producto_id": f["id"], "titulo": f["titulo"], "estado": e, "defensa_en": defensa})
    return res


def datos_producto(perfil_id: int, uid: int) -> dict | None:
    """Lo que llena el formulario del producto: tipo (por nombre), título, año, estado, programa y autores (primero el
    tesista, luego quien dirige). None si el trabajo no es de esa persona o ya tiene producto."""
    t = _perfil(perfil_id)
    if not t or t["tutor_id"] != uid or t["estado"] != "aprobado" or producto_de(perfil_id):
        return None
    e, defensa = estado(perfil_id)
    return {"tipo": TIPO_POR_NIVEL.get(t["nivel"], TIPO_TESIS), "titulo": t["titulo"],
            "anio": int((defensa or t["creado_en"])[:4]),
            "estado_publicacion": "publicado" if e == "defendido" else "en_preparacion",
            "medio": t["programa"], "autores": [f"e:{t['externo_id']}", f"i:{uid}"]}


def ligar(pid: int, perfil_id: int, uid: int) -> bool:
    """Liga el producto recién creado con su trabajo, si es de quien lo registra y aún no tiene producto."""
    t = _perfil(perfil_id)
    if not t or t["tutor_id"] != uid or producto_de(perfil_id):
        return False
    get_db().execute("UPDATE producto SET tramite_id = ? WHERE id = ?", [perfil_id, pid])
    return True


def avisar_tutor(perfil_id: int | None):
    """Avisa al tutor lo que corresponde según el estado del trabajo: registrarlo (perfil aprobado, sin producto) o
    actualizar su producto (defendido o no aprobado). Lo llama el trámite de grado al cambiar de estado."""
    t = _perfil(perfil_id) if perfil_id else None
    if not t or not t["tutor_id"] or not activo():
        return
    tutor, quien, pid = usuarios.por_id(t["tutor_id"]), f"{t['nombres']} {t['apellidos']}", producto_de(perfil_id)
    e, _ = estado(perfil_id)
    if not pid:
        if t["estado"] == "aprobado" and e != "no_aprobado":
            notificaciones.avisar(tutor, f"Registre el trabajo de {quien} en sus productos",
                                  f"«{t['titulo']}». En «Mis productos» lo encuentra listo para registrar.", URL)
    elif e == "defendido":
        notificaciones.avisar(tutor, f"Se defendió el trabajo de {quien}",
                              f"«{t['titulo']}». Actualice su producto a «Publicado» (defendido) en «Mis productos».", URL)
    elif e == "no_aprobado":
        notificaciones.avisar(tutor, f"El trabajo de {quien} no fue aprobado",
                              f"«{t['titulo']}». Revise en «Mis productos» si corresponde mantener el producto.", URL)
