"""Líneas de investigación para la web pública: lo que entregan `/api/v1/lineas` (PLAN §76, etapa 5).

Decisión del usuario (15-dic-2026): se publican las líneas **vigentes** con sus integrantes. Integrantes son los
investigadores con la cuenta activa que se adscribieron a la línea en su perfil (`investigador_linea`); de cada uno, solo el
nombre y, si activó su perfil público, el enlace a `/api/v1/investigadores/{id}`. De los proyectos de la línea, solo los
institucionales que publica `/api/v1/proyectos` (no los individuales ni los que están en formulación).
"""
from app.comun.db import get_db
from app.investigacion import lineas
from app.investigacion.proyectos_publico import PUBLICABLE, publicos


def _resumen(x: dict) -> dict:
    return {"id": x["id"], "nombre": x["nombre"], "area": x["area"], "descripcion": x["descripcion"],
            "vigente_desde": x["vigente_desde"]}


def _con_area(filtro: str, args: list) -> list[dict]:
    return get_db().q(f"""SELECT l.*, a.nombre AS area FROM linea_investigacion l
                          LEFT JOIN area_investigacion a ON a.id = l.area_id WHERE {filtro} ORDER BY {lineas.ORDEN}""", args)


def listar() -> list[dict]:
    """Las líneas vigentes hoy, por área y orden, con cuántos integrantes tienen."""
    vigentes = {x["id"] for x in lineas.vigentes()}
    res = []
    for x in _con_area("1 = 1", []):
        if x["id"] in vigentes:
            res.append({**_resumen(x), "n_integrantes": len(lineas.investigadores(x["id"]))})
    return res


def ficha(lid: int) -> dict | None:
    filas = _con_area("l.id = ?", [lid])
    if not filas or not lineas.vigente(filas[0]):
        return None
    con_perfil = publicos()
    integrantes = [{"nombres": i["nombres"], "apellidos": i["apellidos"],
                    "perfil_investigador": f"/api/v1/investigadores/{i['id']}" if i["id"] in con_perfil else None}
                   for i in lineas.investigadores(lid)]
    proyectos = get_db().q(f"""SELECT p.id, p.codigo, p.nombre, p.estado FROM proyecto_linea x JOIN proyecto p ON p.id = x.proyecto_id
                               WHERE x.linea_id = ? AND {PUBLICABLE}
                               ORDER BY p.estado = 'finalizado', p.fecha_inicio DESC, p.nombre""", [lid])
    return {**_resumen(filas[0]), "integrantes": integrantes,
            "proyectos": [{"id": p["id"], "codigo": p["codigo"], "nombre": p["nombre"],
                           "estado": "Vigente" if p["estado"] == "vigente" else "Finalizado",
                           "url": f"/api/v1/proyectos/{p['id']}"} for p in proyectos]}
