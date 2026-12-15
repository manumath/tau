"""API pública del plan de estudios (PLAN §76): qué sale, qué no y con qué forma."""
from itertools import count

from app.academico import competencias, gestiones, malla
from app.comun import modulos, unidades
from app.comun.db import get_db


_numero = count(1)


def _plan(estado="vigente", sistema="horas"):
    """Un programa con un plan de prueba: dos semestres, un requisito, una casilla de electiva y su lista."""
    n = next(_numero)
    db = get_db()
    prog = db.t.programa.insert(nombre=f"Licenciatura de prueba API {n}", nivel="licenciatura",
                                unidad_id=unidades.carrera(), titulo="Licenciado en Pruebas")["id"]
    pid = db.t.plan_estudios.insert(programa_id=prog, nombre="Plan 2030", resolucion="HCU 1/2030", vigente_desde=2030,
                                    sistema=sistema, semanas_semestre=20 if sistema == "horas" else None,
                                    estado="elaboracion", perfil_egreso="Demuestra y modela.")["id"]
    horas = {"horas_teoricas": "4", "horas_practicas": "2"} if sistema == "horas" else {"creditos": "6"}
    s = "AP" + chr(64 + n)   # siglas propias (APA, APB…) de cada plan: el catálogo de asignaturas es común
    for sem, sigla, req in ((1, f"{s}-101", []), (2, f"{s}-201", [f"{s}-101"])):
        assert malla.guardar_fila(pid, None, {"tipo": "obligatoria", "semestre": str(sem), "sigla": sigla,
                                             "nombre": f"Materia {sigla}", **horas}, req, 1) == []
    assert malla.guardar_fila(pid, None, {"tipo": "casilla_electiva_a", "semestre": "2", **horas}, [], 1) == []
    assert malla.guardar_fila(pid, None, {"tipo": "electiva_a", "sigla": f"{s}-301", "nombre": "Topología",
                                         **horas}, [], 1) == []
    c = competencias.guardar(pid, {"codigo": "C1", "enunciado": "Demostrar teoremas.", "tipo": "general"}, 1)
    aid = {a["sigla"]: a["id"] for a in competencias.asignaturas_del_plan(pid)}
    assert competencias.fijar_nivel(pid, c, aid[f"{s}-201"], "logrado", 1)
    mid = db.t.mencion.insert(plan_id=pid, nombre="Mención Álgebra", minimo_asignaturas=1)["id"]
    fila = db.q("SELECT id FROM plan_asignatura WHERE plan_id = ? AND tipo = 'electiva_a'", [pid])[0]["id"]
    db.t.mencion_asignatura.insert(mencion_id=mid, plan_asignatura_id=fila, obligatoria=1)
    db.execute("UPDATE plan_estudios SET estado = ? WHERE id = ?", [estado, pid])
    return pid, s, aid


def _apagar(clave):
    """Apaga el módulo y, antes, los que lo necesitan (y los que necesitan a esos)."""
    for d in modulos.dependientes_activos(clave):
        _apagar(d.clave)
    assert modulos.cambiar(clave, False, None)[0] == []


def test_lista_solo_planes_vigentes_y_en_cierre(client):
    vigente, _, _ = _plan("vigente")
    cierre, _, _ = _plan("cierre")
    borrador, _, _ = _plan("elaboracion")
    cerrado, _, _ = _plan("cerrado")
    r = client.get("/api/v1/planes")
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == "*"
    ids = {p["id"] for p in r.json()}
    assert {vigente, cierre} <= ids and not {borrador, cerrado} & ids
    assert client.get(f"/api/v1/planes/{borrador}").status_code == 404
    assert client.get(f"/api/v1/planes/{cerrado}").json() == {"error": "no encontrado"}
    assert client.get("/api/v1/planes/999999").status_code == 404


def test_ficha_del_plan(client):
    pid, s, _ = _plan()
    d = client.get(f"/api/v1/planes/{pid}").json()
    assert (d["titulo"], d["resolucion"], d["perfil_de_egreso"]) == ("Licenciado en Pruebas", "HCU 1/2030",
                                                                     "Demuestra y modela.")
    assert [x["nombre"] for x in d["semestres"]] == ["Primer semestre", "Segundo semestre"]
    primera, segunda, casilla = d["semestres"][0]["asignaturas"][0], *d["semestres"][1]["asignaturas"]
    assert primera["horas_semanales"] == {"teoria": 4, "practica": 2, "laboratorio": None, "total": 6}
    assert primera["horas_semestre"] == 120                                   # 6 horas × 20 semanas
    assert segunda["requisitos"] == [f"{s}-101"] and segunda["competencias"] == [{"codigo": "C1", "nivel": "logrado"}]
    assert casilla["casilla_electiva"] and casilla["sigla"] is None and casilla["url"] is None
    assert d["electivas"] == [{"grupo": "electiva_a", "nombre": "Electivas A", "asignaturas": [d["electivas"][0]["asignaturas"][0]]}]
    assert d["electivas"][0]["asignaturas"][0]["sigla"] == f"{s}-301"
    assert d["competencias"] == [{"codigo": "C1", "tipo": "general", "tipo_texto": "General", "enunciado": "Demostrar teoremas."}]
    assert d["menciones"][0]["asignaturas"] == [{"sigla": f"{s}-301", "nombre": "Topología", "obligatoria": True}]
    assert d["totales"]["horas_total"] == 3 * 6 * 20                           # tres filas ubicadas en un semestre


def test_plan_por_creditos(client):
    pid, _, _ = _plan(sistema="creditos")
    d = client.get(f"/api/v1/planes/{pid}").json()
    fila = d["semestres"][0]["asignaturas"][0]
    assert fila["creditos"] == 6 and fila["horas_semestre"] is None and d["totales"] == {"creditos": 18}


def test_asignatura_y_su_programa_publicado(client):
    pid, s, aid = _plan()
    db = get_db()
    g, _ = gestiones.crear(2030, "I", 1)
    base = {"asignatura_id": aid[f"{s}-201"], "gestion_id": g["id"], "autor_id": 1, "objetivos": "Aprender.",
            "contenido": "Unidad 1\n\nUnidad 2", "metodologia": "Clases.", "evaluacion": "Exámenes.",
            "bibliografia": "Rudin\nApostol"}
    db.t.programa_analitico.insert(**{**base, "objetivos": "Borrador que no sale."}, estado="borrador")
    db.t.programa_analitico.insert(**base, estado="publicado", version=1, publicado_en="2030-02-01 10:00:00")
    d = client.get(f"/api/v1/asignaturas/{s.lower()}-201").json()          # la sigla, sin importar mayúsculas
    assert d["sigla"] == f"{s}-201" and [p["plan"]["id"] for p in d["planes"]] == [pid]
    assert d["planes"][0]["competencias"] == [{"codigo": "C1", "nivel": "logrado", "enunciado": "Demostrar teoremas."}]
    prog = d["programa"]
    assert prog["objetivos"] == "Aprender." and prog["contenido"] == ["Unidad 1", "Unidad 2"]
    assert prog["bibliografia"] == ["Rudin", "Apostol"] and prog["publicado_en"] == "2030-02-01"
    assert prog["gestion"] == gestiones.nombre(g)
    assert not {"autor_id", "nombres", "apellidos", "autor"} & set(prog)    # sin quién lo escribió
    assert client.get(f"/api/v1/planes/{pid}").json()["semestres"][1]["asignaturas"][0]["programa_publicado"]
    # Con la oferta apagada, el programa (que es de ese módulo) no sale; el resto sí.
    _apagar("oferta")
    d = client.get(f"/api/v1/asignaturas/{s}-201").json()
    assert d["programa"] is None and d["planes"]


def test_asignatura_que_solo_esta_en_un_borrador_no_sale(client):
    _, s, _ = _plan("elaboracion")
    assert client.get(f"/api/v1/asignaturas/{s}-101").status_code == 404
    assert client.get("/api/v1/asignaturas/NO-EXISTE").status_code == 404


def test_con_planes_apagado_la_api_se_cierra(client):
    pid, _, _ = _plan()
    assert client.get(f"/api/v1/planes/{pid}").status_code == 200
    _apagar("planes")
    assert client.get("/api/v1/planes").status_code == 404
