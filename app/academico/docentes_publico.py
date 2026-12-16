"""Perfiles de docentes para la web pública: lo que entregan `/api/v1/docentes` (PLAN §76, etapa 2).

Decisiones del 15-dic-2026:

- Salen todos los que tienen **vínculo vigente con la Carrera** (titulares, contratados, interinos e invitados; no los
  externos), con la cuenta activa. No sale su categoría ni su carga: son datos del contrato.
- De cada uno salen sus datos institucionales: nombre, cargo, grados académicos, las materias que dicta en la **gestión en
  curso** (sin historial) y las tesis **defendidas** que dirigió, con el nombre del tesista.
- Lo personal (foto, resumen, identificadores, publicaciones) sale solo si la persona activó su perfil público: entonces
  se da el enlace a `/api/v1/investigadores/{id}`, que ya lo entrega.
- Nunca: correo, fecha de nacimiento, documento ni el vínculo mismo.
"""
from app.academico import gestiones, oferta
from app.comun import academicos, adscripcion, config, estudiantes, modulos, vinculos
from app.comun.db import get_db


def _hoy() -> str:
    return vinculos.hoy().isoformat()


def ids_vigentes() -> list[int]:
    """Personas activas con un vínculo vigente con la Carrera hoy, por apellido."""
    filas = get_db().q(
        """SELECT DISTINCT u.id, u.apellidos, u.nombres FROM usuario u JOIN vinculo v ON v.usuario_id = u.id
           WHERE u.activo = 1 AND v.unidad_id = ? AND v.categoria <> 'externo'
             AND COALESCE(v.fecha_inicio, ?) <= ? AND COALESCE(v.fecha_fin, ?) >= ?
           ORDER BY u.apellidos, u.nombres""",
        [vinculos.carrera(), vinculos.INICIO_DESCONOCIDO, _hoy(), vinculos.SIN_FIN, _hoy()])
    return [f["id"] for f in filas]


def _perfil_publico(uid: int) -> dict | None:
    """Si la persona publica su perfil de investigador (y el módulo está activo), sus datos de ese perfil."""
    if not modulos.activo("investigacion"):
        return None
    filas = get_db().q("SELECT foto FROM investigador WHERE usuario_id = ? AND perfil_publico = 1", [uid])
    return filas[0] if filas else None


def gestion_en_curso() -> dict | None:
    """La gestión que se dicta hoy, o None. Una gestión en planificación no sale: su asignación de docentes todavía
    puede cambiar."""
    if not modulos.activo("oferta"):
        return None
    filas = get_db().q("""SELECT * FROM gestion_academica WHERE fecha_inicio <= ? AND fecha_fin >= ?
                          AND estado <> 'planificacion' ORDER BY fecha_inicio DESC LIMIT 1""", [_hoy(), _hoy()])
    return filas[0] if filas else None


def _materias(uid: int, g: dict | None) -> list[dict]:
    if not g:
        return []
    return [{"sigla": m["sigla"], "nombre": m["nombre"], "paralelo": m["paralelo"], "rol": m["rol"]}
            for m in oferta.materias_de(uid, g["id"], solo_titular=False)]


def de_la_asignatura(aid: int) -> tuple[dict | None, list[dict]]:
    """Quién dicta la asignatura en la gestión en curso (PLAN §76, etapa 14): (gestión, docentes por paralelo). Solo
    quienes salen en `/api/v1/docentes` (vínculo vigente con la Carrera): un auxiliar estudiante no sale."""
    g = gestion_en_curso()
    if not g:
        return None, []
    vigentes = set(ids_vigentes())
    filas = [f for f in get_db().q(
        """SELECT d.usuario_id, o.paralelo, d.rol FROM oferta_docente d JOIN oferta o ON o.id = d.oferta_id
           WHERE o.asignatura_id = ? AND o.gestion_id = ? AND o.retirada_en IS NULL AND d.hasta IS NULL
           ORDER BY o.paralelo, d.rol <> 'titular', d.id""", [aid, g["id"]]) if f["usuario_id"] in vigentes]
    usuarios = _usuarios(sorted({f["usuario_id"] for f in filas}))
    gestion = {"codigo": gestiones.codigo(g), "nombre": gestiones.nombre(g)}
    return gestion, [{"paralelo": f["paralelo"], "rol": f["rol"], "id": f["usuario_id"],
                      "nombres": usuarios[f["usuario_id"]]["nombres"], "apellidos": usuarios[f["usuario_id"]]["apellidos"],
                      "grado": usuarios[f["usuario_id"]]["grado"],
                      "url": f"{config.URL_BASE}/api/v1/docentes/{f['usuario_id']}"} for f in filas]


def _grado(g: dict) -> dict:
    return {"nivel": g["nivel_texto"], "titulo": g["titulo"], "institucion": g["institucion"], "pais": g["pais"],
            "anio": g["anio"]}


def _resumen(u: dict, publico: dict | None) -> dict:
    return {"id": u["id"], "nombres": u["nombres"], "apellidos": u["apellidos"],
            "grado": u["grado"], "cargo": adscripcion.cargo(u["id"]),
            "perfil_investigador": f"{config.URL_BASE}/api/v1/investigadores/{u['id']}" if publico is not None else None}


def _usuarios(ids: list[int]) -> dict[int, dict]:
    if not ids:
        return {}
    filas = get_db().q(f"""SELECT u.id, u.nombres, u.apellidos, {academicos.sql_grado_principal('u')} AS grado
                           FROM usuario u WHERE u.id IN ({",".join("?" * len(ids))})""", ids)
    return {f["id"]: f for f in filas}


def listar() -> list[dict]:
    ids = ids_vigentes()
    usuarios = _usuarios(ids)
    return [_resumen(usuarios[i], _perfil_publico(i)) for i in ids]


def ficha(uid: int) -> dict | None:
    if uid not in ids_vigentes():
        return None
    u, publico, g = _usuarios([uid])[uid], _perfil_publico(uid), gestion_en_curso()
    return {**_resumen(u, publico),
            "foto": f"{config.URL_BASE}/publico/fotos/{uid}" if publico and publico["foto"] else None,
            "grados": [_grado(x) for x in academicos.grados(uid)],
            "gestion": {"codigo": gestiones.codigo(g), "nombre": gestiones.nombre(g)} if g else None,
            "materias": _materias(uid, g),
            "tesis_dirigidas": estudiantes.tesis_dirigidas(uid)}
