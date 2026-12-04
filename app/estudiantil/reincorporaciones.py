"""Reincorporaciones de estudiantes y causas del retiro (PLAN §75, etapa 5; plan de mejora, actividad 4.1).

Un estudiante retirado o congelado que vuelve a la Carrera queda otra vez «cursando» y su paso queda en `reincorporacion`
(con el estado, el último ciclo y la causa que tenía), para el historial y el indicador. Entra por la carga del CSV de
Seguimiento Académico: una fila con estado «cursando» de quien estaba retirado o congelado es una reincorporación, con su
fecha (columna `reincorporacion`; si falta, la de hoy).
"""
from datetime import date

from app.comun.db import get_db

CAUSAS = {"economico": "Económica", "laboral": "Laboral", "vocacional": "Vocacional", "salud": "Salud",
          "familiar": "Familiar", "traslado": "Traslado a otra carrera o universidad", "academico": "Rendimiento académico",
          "otro": "Otra"}


def motivo_de(causa: str | None) -> str | None:
    """La causa fina define el motivo grueso (académico o no) que usan los informes de deserción."""
    if not causa:
        return None
    return "academico" if causa == "academico" else "no_academico"


def registrar(periodo: dict, fecha: str | None, uid: int) -> int:
    """Anota que el periodo de estudios `periodo` (con su estado anterior) se reincorpora. → id."""
    return get_db().t.reincorporacion.insert(
        estudiante_id=periodo["id"], fecha=fecha or date.today().isoformat(), estado_previo=periodo["estado"],
        ultimo_anio_previo=periodo.get("ultimo_anio"), ultimo_ciclo_previo=periodo.get("ultimo_ciclo"),
        motivo_previo=periodo.get("motivo_retiro"), motivo_detalle_previo=periodo.get("motivo_detalle"),
        registrado_por=uid)["id"]


def del_estudiante(estudiante_id: int) -> list[dict]:
    return get_db().q("SELECT * FROM reincorporacion WHERE estudiante_id = ? ORDER BY fecha", [estudiante_id])


def resumen(anio: int | None = None) -> dict:
    """Reincorporaciones (todas o de un año) frente a quienes interrumpieron sus estudios: retirados o congelados hoy más
    quienes ya volvieron. → {reincorporaciones, personas, interrumpieron}."""
    db = get_db()
    donde, args = ("WHERE substr(r.fecha, 1, 4) = ?", [str(anio)]) if anio else ("", [])
    r = db.q(f"""SELECT COUNT(*) AS n, COUNT(DISTINCT r.estudiante_id) AS personas FROM reincorporacion r
                 JOIN estudiante e ON e.id = r.estudiante_id AND e.del_programa = 1 {donde}""", args)[0]
    fuera = db.q("""SELECT COUNT(*) AS n FROM estudiante WHERE del_programa = 1 AND nivel = 'licenciatura'
                    AND estado IN ('retirado', 'congelado')""")[0]["n"]
    todos = db.q("SELECT COUNT(DISTINCT estudiante_id) AS n FROM reincorporacion")[0]["n"]
    return {"reincorporaciones": r["n"], "personas": r["personas"], "interrumpieron": fuera + todos}


def causas() -> dict[str, int]:
    """Retirados por causa (los que tienen la causa registrada), para el tablero."""
    filas = get_db().q("""SELECT motivo_detalle, COUNT(*) AS n FROM estudiante WHERE del_programa = 1 AND estado = 'retirado'
                          AND motivo_detalle IS NOT NULL GROUP BY motivo_detalle""")
    return {f["motivo_detalle"]: f["n"] for f in filas}
