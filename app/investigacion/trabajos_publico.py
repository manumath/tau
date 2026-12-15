"""Repositorio público de trabajos de grado defendidos: lo que entrega `/api/v1/trabajos-grado` (PLAN §76, etapa 8).

Sale de los productos «Trabajo de Grado dirigido» y «Tesis de Maestría dirigida» **publicados** (defendidos), la misma
fuente que `tesis_dirigidas` en la ficha de cada docente (decisión del 15-dic-2026: título, tesista, año, nivel y programa).
Se agregan quienes lo dirigieron (los autores después del tesista; enlace a su perfil si lo hizo público), el resumen y el
enlace al documento si el director los registró. Nunca un trabajo en curso.
"""
from app.comun import estudiantes
from app.comun.db import get_db
from app.investigacion.proyectos_publico import publicos

_TIPOS = ", ".join(f"'{t}'" for t in estudiantes.TIPOS_TESIS)


def _personas(pid: int) -> list[dict]:
    return get_db().q("""SELECT pa.orden, pa.investigador_id, COALESCE(e.nombres, u.nombres) AS nombres,
                                COALESCE(e.apellidos, u.apellidos) AS apellidos
                         FROM producto_autor pa LEFT JOIN persona_externa e ON e.id = pa.externo_id
                         LEFT JOIN usuario u ON u.id = pa.investigador_id
                         WHERE pa.producto_id = ? ORDER BY pa.orden""", [pid])


def listar(anio: int | None = None, nivel: str = "") -> list[dict]:
    """Del más reciente al más antiguo. `nivel`: «licenciatura» o «maestria»."""
    tipo = {"licenciatura": estudiantes.TIPO_TESIS, "maestria": estudiantes.TIPO_TESIS_MAESTRIA}.get(nivel)
    filas = get_db().q(f"""SELECT p.*, t.nombre AS tipo FROM producto p JOIN tipo_producto t ON t.id = p.tipo_id
                           WHERE t.nombre IN ({_TIPOS}) AND p.estado_publicacion = 'publicado'
                             AND (:a IS NULL OR p.anio = :a) AND (:t IS NULL OR t.nombre = :t)
                           ORDER BY p.anio DESC, p.titulo""", {"a": anio, "t": tipo})
    con_perfil = publicos()
    res = []
    for p in filas:
        gente = _personas(p["id"])
        if len(gente) < 2:
            continue                                   # sin tesista o sin director no es un trabajo dirigido completo
        tesista, directores = gente[0], gente[1:]
        res.append({
            "id": p["id"], "titulo": p["titulo"], "anio": p["anio"],
            "nivel": estudiantes.NIVELES["maestria" if p["tipo"] == estudiantes.TIPO_TESIS_MAESTRIA else "licenciatura"],
            "programa": p["medio"], "tesista": f"{tesista['nombres']} {tesista['apellidos']}",
            "directores": [{"nombres": d["nombres"], "apellidos": d["apellidos"],
                            "perfil_investigador": f"/api/v1/investigadores/{d['investigador_id']}"
                            if d["investigador_id"] in con_perfil else None} for d in directores],
            "resumen": p["resumen"], "url": p["url"]})
    return res
