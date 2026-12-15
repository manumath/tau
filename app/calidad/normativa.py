"""Normativa y sesiones de la Carrera (PLAN §75, etapa 3; plan de mejora, actividades 1.1, 2.1, 3.3, 6.2 y 7.5).

Dos registros pequeños que antes vivían solo como evidencias sueltas:
- **Normativa:** resoluciones, reglamentos y políticas con su órgano, número, fecha, estado y archivo.
- **Sesiones:** reuniones de la Comisión de Autoevaluación, del Consejo de Carrera, de la Asamblea Docente Estudiantil y de
  otras instancias, con asistentes por estamento (solo cantidades, nunca nombres), acuerdos y acta.
El indicador «Sesiones del Consejo de Carrera con representación docente y estudiantil» sale de las sesiones del Consejo.
"""
from datetime import date

from app.comun.db import get_db

ORGANOS = {"hcu": "Consejo Universitario (HCU)", "hcf": "Consejo Facultativo (HCF)", "hcc": "Consejo de Carrera (HCC)",
           "direccion": "Dirección de Carrera", "otro": "Otro"}
TIPOS = {"resolucion": "Resolución", "reglamento": "Reglamento", "politica": "Política", "otra": "Otra"}
ESTADOS = {"vigente": "Vigente", "derogada": "Derogada"}
INSTANCIAS = {"comision": "Comisión de Autoevaluación y Acreditación", "hcc": "Consejo de Carrera",
              "asamblea": "Asamblea Docente Estudiantil", "otra": "Otra"}
ESTAMENTOS = {"docentes": "Docentes", "estudiantes": "Estudiantes", "titulados": "Titulados",
              "administrativos": "Administrativos"}


def _texto(v, largo=2000):
    return (v or "").strip()[:largo] or None


def _fecha(v, campo, errores, obligatoria=False):
    v = (v or "").strip()
    if not v:
        if obligatoria:
            errores.append(f"Indique {campo}.")
        return None
    try:
        return date.fromisoformat(v).isoformat()
    except ValueError:
        errores.append(f"Revise {campo}.")
        return v


def _evidencia(d, validas, errores):
    e = str(d.get("evidencia_id") or "").strip()
    if not e:
        return None
    if e.isdigit() and int(e) in validas:
        return int(e)
    errores.append("Elija una evidencia del repositorio.")
    return None


# --- Normativa --------------------------------------------------------------------------------------------------------

CAMPOS_NORMA = ("organo", "tipo", "numero", "titulo", "fecha", "estado", "nota", "evidencia_id", "verificada_en", "web")


def normas(organo: str = "", estado: str = "", texto: str = "") -> list[dict]:
    donde, args = ["1 = 1"], []
    if organo in ORGANOS:
        donde.append("n.organo = ?")
        args.append(organo)
    if estado in ESTADOS:
        donde.append("n.estado = ?")
        args.append(estado)
    if texto.strip():
        donde.append("(n.titulo LIKE ? OR n.numero LIKE ?)")
        args += [f"%{texto.strip()}%"] * 2
    return get_db().q(
        f"""SELECT n.*, e.titulo AS evidencia_titulo FROM norma n LEFT JOIN evidencia_calidad e ON e.id = n.evidencia_id
            WHERE {' AND '.join(donde)} ORDER BY n.fecha DESC, n.id DESC""", args)


def norma(nid: int) -> dict | None:
    f = get_db().q("SELECT * FROM norma WHERE id = ?", [nid])
    return f[0] if f else None


def validar_norma(d: dict, evidencias_validas: set[int]) -> tuple[dict, list[str]]:
    errores: list[str] = []
    x = {"organo": d.get("organo") or "", "tipo": d.get("tipo") or "", "numero": _texto(d.get("numero"), 60),
         "titulo": _texto(d.get("titulo"), 400), "estado": d.get("estado") or "vigente", "nota": _texto(d.get("nota"))}
    if x["organo"] not in ORGANOS:
        errores.append("Elija el órgano que la emitió.")
    if x["tipo"] not in TIPOS:
        errores.append("Elija el tipo de documento.")
    if x["estado"] not in ESTADOS:
        errores.append("Elija el estado.")
    if not x["titulo"]:
        errores.append("Escriba el título o el asunto.")
    x["fecha"] = _fecha(d.get("fecha"), "la fecha del documento", errores, obligatoria=True)
    x["verificada_en"] = _fecha(d.get("verificada_en"), "la fecha de verificación", errores)
    if not errores and x["fecha"] > date.today().isoformat():
        errores.append("La fecha del documento no puede ser futura.")
    x["evidencia_id"] = _evidencia(d, evidencias_validas, errores)
    x["web"] = 1 if str(d.get("web") or "") in ("1", "on") else 0
    return x, errores


def crear_norma(x: dict, uid: int) -> int:
    return get_db().t.norma.insert(registrado_por=uid, **{k: x[k] for k in CAMPOS_NORMA})["id"]


def actualizar_norma(nid: int, x: dict):
    get_db().t.norma.update({k: x[k] for k in CAMPOS_NORMA}, nid)


def eliminar_norma(nid: int):
    get_db().execute("DELETE FROM norma WHERE id = ?", [nid])


def en_la_web(nid: int | None = None) -> list[dict]:
    """La normativa marcada «Publicar en la web» (PLAN §76, etapa 10), vigente primero y luego por fecha. El documento sale
    si su evidencia es un archivo (`archivo`) o un enlace (`url`); un informe del sistema no sale."""
    return get_db().q(
        """SELECT n.id, n.organo, n.tipo, n.numero, n.titulo, n.fecha, n.estado, e.tipo AS evidencia_tipo, e.url,
                  e.archivo, e.nombre_archivo, e.mime, e.id AS evidencia_id
           FROM norma n LEFT JOIN evidencia_calidad e ON e.id = n.evidencia_id
           WHERE n.web = 1 AND (:n IS NULL OR n.id = :n) ORDER BY n.estado = 'derogada', n.fecha DESC, n.id DESC""",
        {"n": nid})


def resumen_normas() -> dict:
    f = get_db().q("""SELECT COUNT(*) AS n, COALESCE(SUM(estado = 'vigente'), 0) AS vigentes,
                             COALESCE(SUM(evidencia_id IS NOT NULL), 0) AS con_archivo,
                             COALESCE(SUM(verificada_en IS NOT NULL), 0) AS verificadas FROM norma""")[0]
    return f


# --- Sesiones ---------------------------------------------------------------------------------------------------------

CAMPOS_SESION = ("instancia", "fecha", "tema", *ESTAMENTOS, "acuerdos", "evidencia_id")


def sesiones(instancia: str = "", anio: str = "") -> list[dict]:
    donde, args = ["1 = 1"], []
    if instancia in INSTANCIAS:
        donde.append("s.instancia = ?")
        args.append(instancia)
    if anio.isdigit():
        donde.append("substr(s.fecha, 1, 4) = ?")
        args.append(anio)
    return get_db().q(
        f"""SELECT s.*, e.titulo AS evidencia_titulo FROM sesion_calidad s
            LEFT JOIN evidencia_calidad e ON e.id = s.evidencia_id
            WHERE {' AND '.join(donde)} ORDER BY s.fecha DESC, s.id DESC""", args)


def sesion(sid: int) -> dict | None:
    f = get_db().q("SELECT * FROM sesion_calidad WHERE id = ?", [sid])
    return f[0] if f else None


def validar_sesion(d: dict, evidencias_validas: set[int]) -> tuple[dict, list[str]]:
    errores: list[str] = []
    x = {"instancia": d.get("instancia") or "", "tema": _texto(d.get("tema"), 400), "acuerdos": _texto(d.get("acuerdos"), 4000)}
    if x["instancia"] not in INSTANCIAS:
        errores.append("Elija la instancia.")
    if not x["tema"]:
        errores.append("Escriba el tema o el orden del día.")
    x["fecha"] = _fecha(d.get("fecha"), "la fecha de la sesión", errores, obligatoria=True)
    if not errores and x["fecha"] > date.today().isoformat():
        errores.append("Registre la sesión cuando se haya realizado.")
    for k, nombre in ESTAMENTOS.items():
        v = str(d.get(k) or "0").strip() or "0"
        if v.isdigit() and int(v) <= 1000:
            x[k] = int(v)
        else:
            x[k] = 0
            errores.append(f"Revise el número de asistentes: {nombre.lower()}.")
    x["evidencia_id"] = _evidencia(d, evidencias_validas, errores)
    return x, errores


def crear_sesion(x: dict, uid: int) -> int:
    return get_db().t.sesion_calidad.insert(registrado_por=uid, **{k: x[k] for k in CAMPOS_SESION})["id"]


def actualizar_sesion(sid: int, x: dict):
    get_db().t.sesion_calidad.update({k: x[k] for k in CAMPOS_SESION}, sid)


def eliminar_sesion(sid: int):
    get_db().execute("DELETE FROM sesion_calidad WHERE id = ?", [sid])


def con_representacion(s: dict) -> bool:
    """Una sesión tiene representación docente y estudiantil cuando asistió al menos una persona de cada estamento."""
    return s["docentes"] > 0 and s["estudiantes"] > 0


def sesiones_con_representacion(anio: int) -> tuple[int, int]:
    """(con representación docente y estudiantil, sesiones) del Consejo de Carrera en el año."""
    filas = get_db().q("SELECT docentes, estudiantes FROM sesion_calidad WHERE instancia = 'hcc' AND substr(fecha, 1, 4) = ?",
                       [str(anio)])
    return sum(con_representacion(f) for f in filas), len(filas)
