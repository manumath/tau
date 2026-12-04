"""Avance de contenidos por paralelo (PLAN §75, etapa 7; plan de mejora, actividad 6.4).

Cada docente titular informa, al cierre del semestre, qué porcentaje del programa dictó en cada uno de sus paralelos. Es
**voluntario con aviso**: desde `DIAS_AVISO` antes de que termine el semestre aparece en «Mis pendientes» lo que falta, y
quienes ven el avance (Dirección de Carrera, Coordinación académica y Comisión de calidad) ven el resumen por paralelo y
quién no ha informado. Solo semestres I y II; los cursos de temporada no se informan.
"""
from datetime import date, timedelta

from app.academico import gestiones
from app.comun.db import auditar, get_db

DIAS_AVISO = 30          # el aviso empieza este número de días antes del fin del semestre
TIPOS = ("I", "II")


def _paralelos_de(uid: int, gid: int) -> list[dict]:
    """Paralelos del semestre en los que `uid` es titular vigente, con su informe (si lo hizo)."""
    return get_db().q(
        """SELECT DISTINCT o.id AS oferta_id, a.sigla, a.nombre, o.paralelo, v.porcentaje, v.observaciones, v.actualizado_en,
                  v.registrado_en FROM oferta_docente d JOIN oferta o ON o.id = d.oferta_id
           JOIN asignatura a ON a.id = o.asignatura_id
           LEFT JOIN avance_contenidos v ON v.oferta_id = o.id AND v.usuario_id = d.usuario_id
           WHERE d.usuario_id = ? AND d.rol = 'titular' AND d.hasta IS NULL AND o.gestion_id = ? AND o.retirada_en IS NULL
           ORDER BY a.sigla, o.paralelo""", [uid, gid])


def gestion_informable(hoy: date | None = None) -> dict | None:
    """El semestre al que se informa: el I o II en curso, o el último que ya empezó (para informar tras el cierre)."""
    h = (hoy or date.today()).isoformat()
    filas = get_db().q(
        """SELECT * FROM gestion_academica WHERE tipo IN ('I', 'II') AND estado <> 'planificacion' AND fecha_inicio <= ?
           ORDER BY fecha_inicio DESC LIMIT 1""", [h])
    return filas[0] if filas else None


def de_docente(uid: int, g: dict) -> list[dict]:
    return _paralelos_de(uid, g["id"])


def obtener(oid: int, uid: int) -> dict | None:
    """El paralelo si `uid` es titular vigente de un semestre I o II que ya empezó (y no está en planificación)."""
    f = get_db().q(
        """SELECT o.id AS oferta_id, a.sigla, a.nombre, o.paralelo, g.id AS gestion_id, v.porcentaje, v.observaciones
           FROM oferta o JOIN asignatura a ON a.id = o.asignatura_id JOIN gestion_academica g ON g.id = o.gestion_id
           JOIN oferta_docente d ON d.oferta_id = o.id AND d.usuario_id = ? AND d.rol = 'titular' AND d.hasta IS NULL
           LEFT JOIN avance_contenidos v ON v.oferta_id = o.id AND v.usuario_id = d.usuario_id
           WHERE o.id = ? AND o.retirada_en IS NULL AND g.tipo IN ('I', 'II') AND g.estado <> 'planificacion'
             AND g.fecha_inicio <= ?""", [uid, oid, date.today().isoformat()])
    return f[0] if f else None


def validar(porcentaje: str, observaciones: str) -> tuple[dict, list[str]]:
    errores = []
    p = (porcentaje or "").strip().rstrip("%").strip()
    if not p.isdigit() or int(p) > 100:
        errores.append("Indique el porcentaje del programa dictado, un número entre 0 y 100.")
    texto = (observaciones or "").strip()[:2000] or None
    return {"porcentaje": int(p) if p.isdigit() and int(p) <= 100 else None, "observaciones": texto}, errores


def guardar(oid: int, uid: int, x: dict):
    db = get_db()
    previo = db.q("SELECT id FROM avance_contenidos WHERE oferta_id = ? AND usuario_id = ?", [oid, uid])
    if previo:
        db.t.avance_contenidos.update({**x, "actualizado_en": date.today().isoformat()}, previo[0]["id"])
    else:
        db.t.avance_contenidos.insert(oferta_id=oid, usuario_id=uid, **x)
    auditar(uid, "informar_avance", "oferta", oid, f"{x['porcentaje']} % del programa")


def pendientes(uid: int, hoy: date) -> list[dict]:
    """Paralelos por informar, si el semestre está por terminar o ya terminó sin concluirse (para «Mis pendientes»)."""
    g = gestion_informable(hoy)
    if not g or hoy < date.fromisoformat(g["fecha_fin"]) - timedelta(days=DIAS_AVISO) or g["estado"] == "concluida":
        return []
    return [{**p, "gestion": g} for p in _paralelos_de(uid, g["id"]) if p["porcentaje"] is None]


def resumen(g: dict) -> dict:
    """Por paralelo del semestre: titulares, si informaron y el porcentaje. {filas, paralelos, informados, promedio}."""
    filas = get_db().q(
        """SELECT o.id AS oferta_id, a.sigla, a.nombre, o.paralelo FROM oferta o JOIN asignatura a ON a.id = o.asignatura_id
           WHERE o.gestion_id = ? AND o.retirada_en IS NULL AND EXISTS (SELECT 1 FROM oferta_docente d WHERE d.oferta_id = o.id
                 AND d.rol = 'titular' AND d.hasta IS NULL) ORDER BY a.sigla, o.paralelo""", [g["id"]])
    informes = {}
    for f in get_db().q(
            """SELECT v.oferta_id, v.porcentaje, v.observaciones, u.nombres, u.apellidos FROM avance_contenidos v
               JOIN usuario u ON u.id = v.usuario_id JOIN oferta o ON o.id = v.oferta_id WHERE o.gestion_id = ?""", [g["id"]]):
        informes.setdefault(f["oferta_id"], []).append(f)
    for f in filas:
        f["titulares"] = [f"{t['nombres']} {t['apellidos']}" for t in get_db().q(
            """SELECT u.nombres, u.apellidos FROM oferta_docente d JOIN usuario u ON u.id = d.usuario_id
               WHERE d.oferta_id = ? AND d.rol = 'titular' AND d.hasta IS NULL ORDER BY u.apellidos""", [f["oferta_id"]])]
        f["informes"] = informes.get(f["oferta_id"], [])
        f["porcentaje"] = max((i["porcentaje"] for i in f["informes"]), default=None)
    hechos = [f for f in filas if f["informes"]]
    return {"filas": filas, "paralelos": len(filas), "informados": len(hechos),
            "promedio": sum(f["porcentaje"] for f in hechos) / len(hechos) if hechos else None}


def paralelos_con_informe(anio: int) -> tuple[int, int]:
    """(con informe, paralelos con docente titular) de los semestres I y II del año."""
    informados = paralelos = 0
    for g in get_db().q("SELECT * FROM gestion_academica WHERE anio = ? AND tipo IN ('I', 'II') "
                        "AND estado <> 'planificacion'", [anio]):
        r = resumen(g)
        informados += r["informados"]
        paralelos += r["paralelos"]
    return informados, paralelos


def codigo(g: dict) -> str:
    return gestiones.codigo(g)
