"""Equidad de género en el cuerpo académico, los proyectos y la producción (PLAN §75, etapa 8; plan de mejora, actividad
10.1). Solo cifras agregadas, con el número de personas con el dato: el sexo de cada persona lo ven solo ella y la
Administración del sistema. Quien no tiene el dato registrado no entra en el cálculo (se informa cuántos faltan)."""
from app.comun.db import get_db

META_MUJERES = 35        # % de mujeres que se busca al 2030 (política de equidad de género del plan de mejora)


def _sexos(ids: list[int]) -> dict[int, str]:
    if not ids:
        return {}
    marcas = ",".join("?" * len(ids))
    return {f["usuario_id"]: f["sexo"] for f in get_db().q(
        f"SELECT usuario_id, sexo FROM datos_personales WHERE sexo IS NOT NULL AND usuario_id IN ({marcas})", ids)}


def cuerpo(personas: list[dict]) -> tuple[int, int, int]:
    """(mujeres, personas con el dato, personas) del cuerpo académico."""
    s = _sexos([p["id"] for p in personas])
    return sum(v == "mujer" for v in s.values()), len(s), len(personas)


def proyectos_dirigidos(proyectos: list[dict]) -> tuple[int, int, int]:
    """(proyectos con responsable mujer, proyectos cuyo responsable tiene el dato, proyectos). Un proyecto cuenta como
    dirigido por una mujer si alguno de sus responsables o co-responsables lo es."""
    ids = [p["id"] for p in proyectos]
    if not ids:
        return 0, 0, 0
    marcas = ",".join("?" * len(ids))
    resp = get_db().q(f"""SELECT proyecto_id, investigador_id FROM proyecto_participante
                          WHERE rol IN ('responsable', 'co_responsable') AND proyecto_id IN ({marcas})""", ids)
    s = _sexos(sorted({r["investigador_id"] for r in resp}))
    por_proyecto: dict[int, list[str]] = {}
    for r in resp:
        if r["investigador_id"] in s:
            por_proyecto.setdefault(r["proyecto_id"], []).append(s[r["investigador_id"]])
    return sum("mujer" in v for v in por_proyecto.values()), len(por_proyecto), len(ids)


def autoria(anio: int) -> tuple[int, int, int]:
    """(autorías de mujeres, autorías de personas de la Carrera con el dato, autorías de personas de la Carrera) en los
    productos del año."""
    filas = get_db().q("""SELECT pa.investigador_id AS uid FROM producto_autor pa JOIN producto p ON p.id = pa.producto_id
                          WHERE pa.investigador_id IS NOT NULL AND p.anio = ?""", [anio])
    s = _sexos(sorted({f["uid"] for f in filas}))
    con_dato = [f for f in filas if f["uid"] in s]
    return sum(s[f["uid"]] == "mujer" for f in con_dato), len(con_dato), len(filas)


def tiempo_horario(personas: list[dict], con_proyecto) -> tuple[int, int]:
    """(con proyecto vigente, personas) entre los académicos de tiempo horario: carga contratada de hasta
    `HORAS_HORARIO` h/mes."""
    h = [p for p in personas if p.get("jornada") and p["jornada"] <= HORAS_HORARIO]
    return sum(con_proyecto(p["id"]) for p in h), len(h)


HORAS_HORARIO = 64       # carga contratada máxima (h/mes) de un académico «a tiempo horario» (menos de medio tiempo)
