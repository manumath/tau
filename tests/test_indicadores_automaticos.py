"""Indicadores del plan de mejora que antes se escribían a mano y ahora se calculan (PLAN §75, etapa 2): satisfacción de
los estudiantes por tema, movilidad estudiantil verificada y titulados localizados."""
from datetime import date
from types import SimpleNamespace

from app.calidad import indicadores
from app.comun.db import get_db
from app.estudiantil import encuestas

ANIO = date.today().year


def _responder(eid: int, valores_por_clave: dict[str, int], veces: int):
    """Respuestas anónimas directas: cada pregunta de escala con clave toma el valor indicado."""
    qs = [(q["clave"], q["id"]) for q in encuestas.preguntas(eid) if q["clave"] and q["tipo"] == "escala"]
    for _ in range(veces):
        rid = get_db().t.respuesta.insert(encuesta_id=eid, enviada_en=f"{ANIO}-05-01")["id"]
        for clave, pid in qs:
            get_db().execute("INSERT INTO respuesta_item (respuesta_id, pregunta_id, valor) VALUES (?, ?, ?)",
                             [rid, pid, str(valores_por_clave[clave])])


def test_las_plantillas_de_satisfaccion_y_bienestar_traen_claves(app):
    s = encuestas.preguntas(encuestas.crear_desde_plantilla("satisfaccion", 1))
    assert [q["clave"] for q in s if q["clave"]] == ["docencia", "docencia", "docencia", "infraestructura"]
    b = encuestas.preguntas(encuestas.crear_desde_plantilla("bienestar", 1))
    assert [q["clave"] for q in b if q["clave"]] == ["bienestar"] * 4


def test_satisfaccion_por_tema(app):
    eid = encuestas.crear_desde_plantilla("satisfaccion", 1)
    get_db().execute("UPDATE encuesta SET estado = 'abierta', abierta_en = ? WHERE id = ?", [f"{ANIO}-04-01", eid])
    qs = {q["clave"]: q["id"] for q in encuestas.preguntas(eid) if q["clave"]}
    # 5 respuestas (el mínimo de una anónima): docencia de acuerdo (4); infraestructura en desacuerdo (2).
    _responder(eid, {"docencia": 4, "infraestructura": 2}, 5)
    c = indicadores.Calculadora()
    doc = indicadores.CALCULOS["satisfaccion_docencia"].fn(c, ANIO)
    infra = indicadores.CALCULOS["satisfaccion_infraestructura"].fn(c, ANIO)
    assert qs and (doc.valor, doc.n) == (100.0, 5 * 3)   # 3 preguntas de docencia por respuesta
    assert (infra.valor, infra.n) == (0.0, 5)


def test_una_encuesta_anonima_con_pocas_respuestas_no_cuenta(app):
    eid = encuestas.crear_desde_plantilla("bienestar", 1)
    get_db().execute("UPDATE encuesta SET estado = 'abierta', abierta_en = ? WHERE id = ?", [f"{ANIO}-04-01", eid])
    _responder(eid, {"bienestar": 5}, encuestas.MIN_ANONIMO - 1)
    r = indicadores.CALCULOS["satisfaccion_bienestar"].fn(indicadores.Calculadora(), ANIO)
    assert r.valor is None and "menos de" in r.detalle


def test_movilidad_estudiantil_solo_verificada(app):
    ext = get_db().t.persona_externa.insert(nombres="Ana", apellidos="Pérez")["id"]
    for estado in ("verificada", "pendiente"):
        get_db().execute(
            "INSERT INTO actividad_estudiantil (externo_id, tipo, titulo, fecha_inicio, estado) VALUES (?, 'movilidad', 'Intercambio', ?, ?)",
            [ext, f"{ANIO}-03-01", estado])
    assert indicadores.CALCULOS["movilidad_estudiantes"].fn(indicadores.Calculadora(), ANIO).valor == 1


def test_titulados_localizados():
    gente = [{"externo_id": i, "fecha_titulacion": f"{ANIO - 1}-06-01"} for i in range(1, 5)]
    gente.append({"externo_id": 9, "fecha_titulacion": f"{ANIO - 20}-06-01"})          # fuera de la ventana
    c = SimpleNamespace(ventana=5, egresados=(gente, {1: {"situacion": "x"}, 2: {}, 9: {"situacion": "x"}}))
    r = indicadores._titulados_localizados(c, ANIO)
    assert (r.valor, r.n) == (50.0, 4)          # 2 de 4 respondieron; el de hace 20 años no cuenta
