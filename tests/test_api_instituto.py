"""API pública del Instituto para la web (PLAN §76, etapa 4): proyectos institucionales y comunicados y eventos."""
from datetime import datetime, timedelta

from starlette.testclient import TestClient

from app.comun.db import get_db
from app.comun.privacidad import TRATAMIENTOS
from app.investigacion import proyectos
from app.servicios import comunicados as com
from tests.test_api_docentes import _apagar
from tests.test_servicios import _como, _publicar, convocatoria, gente  # noqa: F401  (fixtures)


def _asistente(pid, externo_id, hasta=None):
    get_db().t.asistente_investigacion.insert(proyecto_id=pid, externo_id=externo_id, desde="2026-03-01", hasta=hasta)


def test_proyectos_institucionales_sin_monto_ni_estudiantes_sueltos(app, gente):  # noqa: F811
    db = get_db()
    db.execute("UPDATE investigador SET perfil_publico = 1 WHERE usuario_id = ?", [gente["doc1"]["id"]])
    pid = proyectos.crear(dict(nombre="Teoría de grafos", codigo="IIMAT-1", estado="vigente", fecha_inicio="2025-10-01",
                               fuente_financiamiento="IDH", monto=50000, objetivo_general="Estudiar grafos"),
                          gente["doc1"]["id"], gente["dir"]["id"], tipo="institucional")
    proyectos.agregar_objetivo(pid, "Clasificar grafos de Cayley")
    proyectos.agregar_participante(pid, f"i:{gente['doc2']['id']}", "co_investigador", True)
    colega = db.t.persona_externa.insert(nombres="Lucía", apellidos="Colega", institucion="Universidad de Chile")["id"]
    proyectos.agregar_participante(pid, f"e:{colega}", "colaborador", True)
    proyectos.agregar_participante(pid, f"e:{gente['Sofía']['externo']}", "colaborador", True)   # estudiante: no sale
    proyectos.agregar_participante(pid, f"e:{gente['Luis']['externo']}", "tesista", True)        # tesista: no sale
    _asistente(pid, gente["Ana"]["externo"])                                                     # asistente: sí
    db.t.proyecto_contraparte.insert(proyecto_id=pid, institucion="Universidad de Chile", pais="Chile")
    proyectos.crear(dict(nombre="Proyecto individual", estado="vigente"), gente["doc1"]["id"], gente["doc1"]["id"])
    proyectos.crear(dict(nombre="En formulación", estado="formulacion"), gente["doc1"]["id"], gente["dir"]["id"],
                    tipo="institucional")
    c = TestClient(app)
    r = c.get("/api/v1/proyectos")
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == "*"
    assert [p["nombre"] for p in r.json()] == ["Teoría de grafos"]
    ficha = c.get(f"/api/v1/proyectos/{pid}").json()
    assert ficha["fuente_financiamiento"] == "IDH" and "monto" not in ficha and "moneda" not in ficha
    assert ficha["clase"] == "Investigación" and ficha["objetivos_especificos"] == ["Clasificar grafos de Cayley"]
    assert ficha["contrapartes"] == [{"institucion": "Universidad de Chile", "pais": "Chile"}]
    nombres = {(p["nombres"], p["rol"]) for p in ficha["participantes"]}
    assert nombres == {("Doc1", "Responsable"), ("Doc2", "Co-investigador(a)"), ("Lucía", "Colaborador(a)"),
                       ("Ana", "Asistente de investigación")}
    doc1 = next(p for p in ficha["participantes"] if p["nombres"] == "Doc1")
    assert doc1["perfil_investigador"] == f"/api/v1/investigadores/{gente['doc1']['id']}"
    assert all("email" not in p for p in ficha["participantes"])
    lucia = next(p for p in ficha["participantes"] if p["nombres"] == "Lucía")
    assert (doc1["interno"], doc1["institucion"], lucia["interno"], lucia["institucion"]) == (True, None, False,
                                                                                            "Universidad de Chile")
    individual = db.q("SELECT id FROM proyecto WHERE nombre = 'Proyecto individual'")[0]["id"]
    assert c.get(f"/api/v1/proyectos/{individual}").status_code == 404
    assert c.get("/api/v1/proyectos?estado=finalizado").json() == []


def test_lineas_con_sus_integrantes(app, gente):  # noqa: F811
    db = get_db()
    area = db.t.area_investigacion.insert(nombre="Área de prueba TAU")["id"]
    lid = db.t.linea_investigacion.insert(nombre="Grupos finitos", descripcion="Representaciones", area_id=area)["id"]
    cerrada = db.t.linea_investigacion.insert(nombre="Línea antigua", vigente_hasta="2020-12-31")["id"]
    for u in ("doc1", "doc2"):
        db.t.investigador_linea.insert(usuario_id=gente[u]["id"], linea_id=lid)
    db.execute("UPDATE usuario SET activo = 0 WHERE id = ?", [gente["doc2"]["id"]])
    db.execute("UPDATE investigador SET perfil_publico = 1 WHERE usuario_id = ?", [gente["doc1"]["id"]])
    inst = proyectos.crear(dict(nombre="Grafos", estado="vigente"), gente["doc1"]["id"], gente["dir"]["id"], tipo="institucional")
    indiv = proyectos.crear(dict(nombre="Mío", estado="vigente"), gente["doc1"]["id"], gente["doc1"]["id"])
    for pid in (inst, indiv):
        db.t.proyecto_linea.insert(proyecto_id=pid, linea_id=lid)
    c = TestClient(app)
    lista = c.get("/api/v1/lineas").json()
    assert [(x["nombre"], x["area"], x["n_integrantes"]) for x in lista if x["id"] in (lid, cerrada)] == [
        ("Grupos finitos", "Área de prueba TAU", 1)]
    ficha = c.get(f"/api/v1/lineas/{lid}").json()
    assert ficha["integrantes"] == [{"nombres": "Doc1", "apellidos": "Prueba",
                                     "perfil_investigador": f"/api/v1/investigadores/{gente['doc1']['id']}"}]
    assert [p["nombre"] for p in ficha["proyectos"]] == ["Grafos"]
    assert c.get(f"/api/v1/lineas/{cerrada}").status_code == 404


def test_comunicados_solo_con_la_casilla(app, gente):  # noqa: F811
    d = _como(app, "dir@test.cl")
    manana = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
    ids = {}
    for titulo, web in (("Seminario de Análisis", "1"), ("Reunión interna", "")):
        r = d.post("/servicios/comunicados", data={"tipo": "evento", "titulo": titulo, "texto": "Expositor invitado",
                                                   "publica_como": "direccion_carrera", "inicio": manana, "lugar": "Aula 4",
                                                   "web": web}, follow_redirects=False)
        ids[titulo] = int(r.headers["location"].rsplit("/", 1)[1])
        com.fijar_para_todos(ids[titulo], True)
    c = TestClient(app)
    assert c.get("/api/v1/comunicados").json() == []                          # un borrador no sale
    for cid in ids.values():
        assert com.publicar(cid) == []
    datos = c.get("/api/v1/comunicados").json()
    assert [x["titulo"] for x in datos] == ["Seminario de Análisis"]
    assert datos[0] == {"id": ids["Seminario de Análisis"], "tipo": "Evento", "titulo": "Seminario de Análisis",
                        "texto": "Expositor invitado", "publica": "Dirección de Carrera", "publicado_en": datos[0]["publicado_en"],
                        "cancelado": False, "inicio": manana, "lugar": "Aula 4"}
    assert c.get("/api/v1/comunicados?tipo=comunicado").json() == []
    assert c.get(f"/api/v1/comunicados/{ids['Reunión interna']}").status_code == 404
    # Después de publicado se quita (o se pone) desde la ficha; otro docente no puede.
    seminario = ids["Seminario de Análisis"]
    assert "Quitar de la web" in d.get(f"/servicios/comunicados/{seminario}").text
    assert _como(app, "doc1@test.cl").post(f"/servicios/comunicados/{seminario}/web").status_code == 403
    d.post(f"/servicios/comunicados/{seminario}/web")
    assert c.get(f"/api/v1/comunicados/{seminario}").status_code == 404
    d.post(f"/servicios/comunicados/{seminario}/web")
    com.cancelar(seminario)
    assert c.get(f"/api/v1/comunicados/{seminario}").json()["cancelado"] is True


def test_convocatorias_a_auxiliaturas(app, gente, convocatoria):  # noqa: F811
    c = TestClient(app)
    assert c.get("/api/v1/auxiliaturas").json() == []                          # un borrador no sale
    assert c.get(f"/api/v1/auxiliaturas/{convocatoria['cid']}").status_code == 404
    _publicar(gente, convocatoria)
    lista = c.get("/api/v1/auxiliaturas").json()
    assert [(x["titulo"], x["gestion"], x["modalidad"], x["estado"]) for x in lista] == [
        ("Auxiliaturas I-2027", "I-2027", "Docencia", "Recepción abierta")]
    ficha = c.get(f"/api/v1/auxiliaturas/{convocatoria['cid']}").json()
    assert ficha["recepcion_lugar"] == "Secretaría de la Carrera" and ficha["requisitos"]
    assert ficha["items"] == [{"titulo": ficha["items"][0]["titulo"], "plazas": 1, "horas": 40, "fase": "Postulación"}]
    assert ficha["postular"].endswith("/estudiante/auxiliaturas")
    texto = c.get(f"/api/v1/auxiliaturas/{convocatoria['cid']}").text
    assert "tribunal" not in texto and "Doc1" not in texto                    # ni comisión ni postulantes


def test_con_los_modulos_apagados(app, gente):  # noqa: F811
    for clave in ("investigacion", "comunicados", "auxiliaturas"):
        _apagar(clave)
    c = TestClient(app)
    assert c.get("/api/v1/proyectos").status_code == 404
    assert c.get("/api/v1/lineas").status_code == 404
    assert c.get("/api/v1/comunicados").status_code == 404
    assert c.get("/api/v1/auxiliaturas").status_code == 404


def test_privacidad_de_la_web():
    assert "asistentes de investigación" in TRATAMIENTOS["proyectos_web"].datos
    assert "líneas de investigación" in TRATAMIENTOS["proyectos_web"].datos
