"""Capacitación del personal de la Carrera (PLAN §57, etapa 8; Política de Calidad de la UMSA, objetivo 4): cursos,
talleres, diplomados y pasantías de formación que concluyó cada académico. Una capacitación cuenta en el año en que
concluyó; el indicador «Personal capacitado» (`auto:personal_capacitado`) divide entre los académicos vinculados.

Cada académico registra las suyas, que quedan «pendientes» hasta que quien registra la capacitación (Dirección de Carrera o
Gestión de datos) las aprueba o las rechaza. Solo las aprobadas cuentan en cifras, listados e informes."""
from datetime import date

from app.calidad import evidencias
from app.informes import anexo
from app.comun import notificaciones, usuarios, vinculos
from app.comun.db import AHORA, get_db

AREAS = {"disciplinar": "Disciplinar (matemática)", "pedagogica": "Pedagógica o didáctica", "investigacion": "Investigación",
         "gestion": "Gestión", "ia_digital": "IA y competencias digitales", "otra": "Otra"}   # ia_digital: PLAN §59


ESTADOS = {"pendiente": "Por revisar", "aprobada": "Aprobada", "rechazada": "Rechazada"}
MIA = "/mis-capacitaciones"


def _texto(v, largo=300):
    return (v or "").strip()[:largo] or None


def personas() -> list[dict]:
    """Quienes tuvieron vínculo con la Carrera alguna vez (pueden tener capacitaciones de años anteriores)."""
    return vinculos.personas_en_rango("0000-01-01", date.today().isoformat())


def listar(anio: int | None = None, usuario: int | None = None, estado: str | None = "aprobada") -> list[dict]:
    """Por omisión, solo las aprobadas (las que cuentan); con `estado=None`, todas."""
    return get_db().q(
        """SELECT c.*, u.nombres, u.apellidos, e.titulo AS evidencia_titulo FROM capacitacion c
           JOIN usuario u ON u.id = c.usuario_id LEFT JOIN evidencia_calidad e ON e.id = c.evidencia_id
           WHERE (:a IS NULL OR substr(c.fecha_fin, 1, 4) = :a) AND (:u IS NULL OR c.usuario_id = :u)
             AND (:e IS NULL OR c.estado = :e)
           ORDER BY c.fecha_fin DESC, u.apellidos""", {"a": str(anio) if anio else None, "u": usuario, "e": estado})


def obtener(cid: int) -> dict | None:
    f = get_db().q("SELECT * FROM capacitacion WHERE id = ?", [cid])
    return f[0] if f else None


def resumen(anio: int) -> dict:
    """Académicos vinculados en el año, cuántos concluyeron alguna capacitación y las horas en total."""
    gente = anexo.cuerpo_academico(anio, date.today().isoformat())["personas"]
    del_anio = listar(anio)
    con = {c["usuario_id"] for c in del_anio}
    return {"vinculados": len(gente), "capacitados": sum(p["id"] in con for p in gente), "cursos": len(del_anio),
            "horas": sum(c["horas"] or 0 for c in del_anio)}


def validar(d: dict, evidencias_validas: set[int], propia: int | None = None) -> tuple[dict, list[str]]:
    """Con `propia`, la registra la misma persona: no elige a quién y no necesita vínculo previo."""
    errores: list[str] = []
    x = {"titulo": _texto(d.get("titulo")), "institucion": _texto(d.get("institucion")), "area": d.get("area") or ""}
    if not x["titulo"]:
        errores.append("Indique el nombre de la capacitación.")
    if x["area"] not in AREAS:
        errores.append("Elija el área.")
    u = str(d.get("usuario_id") or "")
    x["usuario_id"] = propia or (int(u) if u.isdigit() and int(u) in {p["id"] for p in personas()} else None)
    if x["usuario_id"] is None:
        errores.append("Elija a la persona.")
    for k, campo in (("fecha_inicio", "la fecha de inicio"), ("fecha_fin", "la fecha en que concluyó")):
        v = (d.get(k) or "").strip()
        try:
            x[k] = date.fromisoformat(v).isoformat()
        except ValueError:
            x[k] = v or None
            errores.append(f"Indique {campo}.")
    if x.get("fecha_inicio") and x.get("fecha_fin") and x["fecha_fin"] < x["fecha_inicio"] and not errores:
        errores.append("La fecha en que concluyó no puede ser anterior a la de inicio.")
    if x.get("fecha_fin") and x["fecha_fin"] > date.today().isoformat() and not errores:
        errores.append("Registre la capacitación cuando haya concluido.")
    h = str(d.get("horas") or "").strip()
    x["horas"] = int(h) if h.isdigit() and 1 <= int(h) <= 2000 else None
    if h and x["horas"] is None:
        errores.append("Las horas van de 1 a 2000.")
    e = str(d.get("evidencia_id") or "").strip()
    x["evidencia_id"] = int(e) if e.isdigit() and int(e) in evidencias_validas else None
    if e and x["evidencia_id"] is None:
        errores.append("Elija una evidencia del repositorio.")
    return x, errores


CAMPOS = ("usuario_id", "titulo", "institucion", "area", "horas", "fecha_inicio", "fecha_fin", "evidencia_id")


def crear(x: dict, uid: int, estado: str = "aprobada") -> int:
    return get_db().t.capacitacion.insert(registrado_por=uid, estado=estado, **{k: x[k] for k in CAMPOS})["id"]


def actualizar(cid: int, x: dict):
    get_db().t.capacitacion.update({k: x[k] for k in CAMPOS}, cid)


def reenviar(cid: int, x: dict):
    """La persona corrige la suya (pendiente o rechazada): vuelve a quedar por revisar."""
    actualizar(cid, x)
    get_db().execute("UPDATE capacitacion SET estado = 'pendiente', motivo = NULL, resuelta_por = NULL, resuelta_en = NULL "
                     "WHERE id = ?", [cid])


# --- Certificado que adjunta la propia persona ----------------------------------------------------------------------

_CERTIFICADO = "Certificado: "


def adjuntar_certificado(c: dict, mid: int, nombre: str, contenido: bytes):
    """Lo guarda como evidencia del marco (la persona no entra al repositorio) y reemplaza el que hubiera."""
    u = usuarios.por_id(c["usuario_id"])
    x = {"titulo": f"{_CERTIFICADO}{c['titulo']} ({u['apellidos']}, {u['nombres']})"[:300], "descripcion": None,
         "fecha": c["fecha_fin"], "vigente_hasta": None, "url": None, "criterios": []}
    eid = evidencias.crear(mid, "documento", x, c["usuario_id"], nombre, contenido)
    get_db().execute("UPDATE capacitacion SET evidencia_id = ? WHERE id = ?", [eid, c["id"]])
    quitar_certificado(c)


def quitar_certificado(c: dict):
    """Borra el certificado que subió la persona. No toca una evidencia del repositorio que otro enlazó, ni una que ya
    se use en un criterio o en otra capacitación."""
    e = evidencias.obtener(c["evidencia_id"]) if c["evidencia_id"] else None
    if (e and e["registrado_por"] == c["usuario_id"] and e["titulo"].startswith(_CERTIFICADO) and not e["criterios"]
            and not get_db().q("SELECT 1 FROM capacitacion WHERE evidencia_id = ? AND id <> ?", [e["id"], c["id"]])):
        evidencias.eliminar(e)


def resolver(c: dict, aprobar: bool, uid: int, motivo: str = "") -> list[str]:
    """Aprueba o rechaza (con motivo) una capacitación pendiente y avisa a la persona. → errores"""
    motivo = _texto(motivo, 500)
    if c["estado"] != "pendiente":
        return ["Esa capacitación ya se revisó."]
    if not aprobar and not motivo:
        return ["Indique el motivo del rechazo."]
    estado = "aprobada" if aprobar else "rechazada"
    get_db().execute(f"UPDATE capacitacion SET estado = ?, motivo = ?, resuelta_por = ?, resuelta_en = {AHORA} WHERE id = ?",
                     [estado, None if aprobar else motivo, uid, c["id"]])
    notificaciones.avisar(usuarios.por_id(c["usuario_id"]), f"Capacitación {ESTADOS[estado].lower()}",
                          c["titulo"] + ("" if aprobar else f". Motivo: {motivo}"), MIA)
    return []


def eliminar(cid: int):
    get_db().execute("DELETE FROM capacitacion WHERE id = ?", [cid])
