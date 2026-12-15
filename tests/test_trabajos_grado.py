"""Trabajos de grado de licenciatura y maestría (PLAN §76, etapa 3): programa de cada trámite, nombres por nivel, gestión
de la maestría con el Instituto y el producto del tutor ligado al trámite, con sus avisos."""
from datetime import date

import pytest

from app.comun import estudiantes, instancia, notificaciones, trabajos_grado, unidades
from app.comun.db import get_db
from app.servicios import grado
from tests.conftest import HX
from tests.test_servicios import _como, _estudiante, _personal

NOMBRES = {"grado": {"licenciatura": {"proyecto_grado": "Proyecto de Grado"}, "maestria": {"tesis": "Tesis de Maestría"}}}
ASPECTOS = {k: "suficiente" for k in grado.ASPECTOS}


@pytest.fixture
def gente(app, monkeypatch):
    monkeypatch.setattr(instancia, "_datos", lambda: NOMBRES)
    db = get_db()
    progs = {}
    for nombre, nivel in (("Licenciatura de Prueba TG", "licenciatura"), ("Maestría de Prueba TG", "maestria")):
        progs[nivel] = db.t.programa.insert(nombre=nombre, nivel=nivel, unidad_id=unidades.carrera(),
                                            titulo="Licenciado de Prueba" if nivel == "licenciatura" else "Magíster de Prueba")
    g = {"dir": _personal("dir@test.cl", "direccion_carrera"),
         "iimat": _personal("iimat@test.cl", "direccion_instituto", "IIMAT", categoria=None),
         "doc1": _personal("doc1@test.cl"), "doc2": _personal("doc2@test.cl"), "doc3": _personal("doc3@test.cl"),
         "Sofía": _estudiante("Sofía", "sofia@correo.bo", "201"), "Rosa": _estudiante("Rosa", "rosa@correo.bo", "202"),
         "progs": progs}
    db.execute("UPDATE estudiante SET programa = ? WHERE externo_id = ?", [progs["licenciatura"]["nombre"], g["Sofía"]["externo"]])
    # Rosa terminó la licenciatura y cursa la maestría.
    db.execute("UPDATE estudiante SET programa = ?, estado = 'titulado' WHERE externo_id = ?",
               [progs["licenciatura"]["nombre"], g["Rosa"]["externo"]])
    db.t.estudiante.insert(externo_id=g["Rosa"]["externo"], nivel="maestria", desde=2025, programa=progs["maestria"]["nombre"],
                           registro_universitario="202")
    return g


def _hasta_perfil_aprobado(g, estudiante, titulo):
    tid, errores = grado.crear_perfil(g[estudiante]["externo"], {"titulo": titulo, "tutor_id": g["doc1"]["id"]}, [])
    assert errores == []
    t = grado.obtener(tid)
    textos = {k: "Texto." for k in grado.OBLIGATORIAS}
    assert grado.guardar(t, {"titulo": titulo, "modalidad": t["modalidad"], "tutor_id": g["doc1"]["id"]}, textos, []) == []
    assert grado.pedir_visto_bueno(grado.obtener(tid)) == []
    assert grado.responder_tutor(grado.obtener(tid), g["doc1"]["id"], True, "") == []
    assert grado.designar_tribunal(grado.obtener(tid), [g["doc2"]["id"], g["doc3"]["id"]], g["dir"]["id"]) == []
    for m in ("doc2", "doc3"):
        assert grado.enviar_informe(grado.obtener(tid), g[m]["id"], ASPECTOS, "aprobado", "", []) == []
    assert grado.registrar_resolucion(grado.obtener(tid), "Res. 1/2026") == []
    return grado.obtener(tid)


def _defender(g, perfil, notas=("88", "93")):
    fid, errores = grado.iniciar_final(perfil)
    assert errores == []
    # El documento final recorre el mismo flujo que el perfil (lo prueba test_servicios): aquí parte con dictamen favorable.
    get_db().execute("UPDATE tramite_grado SET estado = 'favorable' WHERE id = ?", [fid])
    get_db().t.tribunal_grado.insert(tramite_id=fid, usuario_id=g["doc2"]["id"])
    get_db().t.tribunal_grado.insert(tramite_id=fid, usuario_id=g["doc3"]["id"])
    hoy = date.today().isoformat()
    assert grado.registrar_defensa(grado.obtener(fid), hoy, hoy) == []
    for m, n in zip(("doc2", "doc3"), notas):
        assert grado.calificar_defensa(grado.obtener(fid), g[m]["id"], n) == []
    return grado.obtener(fid)


def test_programa_y_nombre_del_trabajo_por_nivel(gente):
    sofia = grado.obtener(grado.crear_perfil(gente["Sofía"]["externo"], {"titulo": "Grafos"}, [])[0])
    assert (sofia["nivel"], sofia["modalidad"], grado.nombre_trabajo(sofia)) == ("licenciatura", "proyecto_grado",
                                                                                 "Proyecto de Grado")
    assert sofia["grado_titulo"] == "Licenciado de Prueba"
    # Rosa, titulada de la licenciatura, solo puede tramitar en la maestría; la modalidad «tesis» la pone el nivel.
    assert [p["nivel"] for p in grado.programas_de(gente["Rosa"]["externo"])] == ["maestria"]
    rosa = grado.obtener(grado.crear_perfil(gente["Rosa"]["externo"], {"titulo": "Operadores", "modalidad": "proyecto_grado"},
                                            [])[0])
    assert (rosa["nivel"], rosa["modalidad"], grado.nombre_trabajo(rosa)) == ("maestria", "tesis", "Tesis de Maestría")
    assert (rosa["programa"], rosa["grado_titulo"]) == ("Maestría de Prueba TG", "Magíster de Prueba")


def test_quien_cursa_dos_programas_elige(gente):
    get_db().execute("UPDATE estudiante SET estado = 'cursando' WHERE externo_id = ? AND nivel = 'licenciatura'",
                     [gente["Rosa"]["externo"]])
    assert grado.crear_perfil(gente["Rosa"]["externo"], {"titulo": "X"}, [])[1] == ["Elija el programa en que se gradúa."]
    tid, errores = grado.crear_perfil(gente["Rosa"]["externo"],
                                      {"titulo": "X", "programa_id": str(gente["progs"]["maestria"]["id"])}, [])
    assert errores == [] and grado.obtener(tid)["nivel"] == "maestria"
    # Un perfil por programa: el de licenciatura todavía puede empezar.
    assert grado.crear_perfil(gente["Rosa"]["externo"],
                              {"titulo": "Y", "programa_id": str(gente["progs"]["licenciatura"]["id"])}, [])[1] == []


def test_la_maestria_la_gestiona_tambien_el_instituto(app, gente):
    lic = _hasta_perfil_aprobado(gente, "Sofía", "Grafos")
    tid = grado.crear_perfil(gente["Rosa"]["externo"], {"titulo": "Operadores", "tutor_id": gente["doc1"]["id"]}, [])[0]
    grado.guardar(grado.obtener(tid), {"titulo": "Operadores", "modalidad": "tesis", "tutor_id": gente["doc1"]["id"]},
                  {k: "Texto." for k in grado.OBLIGATORIAS}, [])
    grado.pedir_visto_bueno(grado.obtener(tid))
    grado.responder_tutor(grado.obtener(tid), gente["doc1"]["id"], True, "")
    assert any(n["asunto"].startswith("Designar tribunal") for n in notificaciones.todas(gente["iimat"]["id"]))
    iimat = _como(app, "iimat@test.cl")
    pagina = iimat.get("/servicios/grado").text
    assert "Operadores" in pagina and "Grafos" not in pagina
    assert iimat.get(f"/servicios/grado/{lic['id']}").status_code == 403
    assert iimat.get(f"/servicios/grado/{tid}").status_code == 200
    iimat.post(f"/servicios/grado/{tid}/tribunal", data={"miembros": [str(gente["doc2"]["id"]), str(gente["doc3"]["id"])]})
    assert grado.obtener(tid)["estado"] == "en_revision"
    # La Dirección de Carrera sigue gestionando los dos.
    assert "Operadores" in _como(app, "dir@test.cl").get("/servicios/grado").text


def test_el_tutor_registra_y_actualiza_su_producto(app, gente):
    perfil = _hasta_perfil_aprobado(gente, "Rosa", "Operadores compactos")
    doc1 = gente["doc1"]["id"]
    assert any(n["asunto"].startswith("Registre el trabajo de Rosa") for n in notificaciones.todas(doc1))
    assert [t["id"] for t in trabajos_grado.por_registrar(doc1)] == [perfil["id"]]
    tutor = _como(app, "doc1@test.cl")
    assert "Trabajos de grado que dirige" in tutor.get("/productos").text
    form = tutor.get(f"/productos/nuevo?tramite={perfil['id']}").text
    assert "Operadores compactos" in form and "Datos tomados del trámite de grado" in form
    assert _como(app, "doc2@test.cl").get(f"/productos/nuevo?tramite={perfil['id']}").status_code == 403
    tipo = get_db().q("SELECT id FROM tipo_producto WHERE nombre = ?", [estudiantes.TIPO_TESIS_MAESTRIA])[0]["id"]
    tutor.post("/productos", headers=HX, data=dict(
        tipo_id=str(tipo), titulo="Operadores compactos", anio=str(date.today().year), estado_publicacion="en_preparacion",
        revision="sin_arbitraje", medio="Maestría de Prueba TG", tramite=str(perfil["id"]),
        autor=[f"e:{gente['Rosa']['externo']}", f"i:{doc1}"]))
    pid = trabajos_grado.producto_de(perfil["id"])
    assert pid and trabajos_grado.por_registrar(doc1) == [] and trabajos_grado.por_actualizar(doc1) == []
    # Se defiende: aviso y pedido de actualizar.
    _defender(gente, perfil)
    assert any(n["asunto"].startswith("Se defendió el trabajo de Rosa") for n in notificaciones.todas(doc1))
    assert [x["producto_id"] for x in trabajos_grado.por_actualizar(doc1)] == [pid]
    assert 'value="publicado" selected' in tutor.get(f"/productos/{pid}/editar?estado=publicado").text
    get_db().execute("UPDATE producto SET estado_publicacion = 'publicado' WHERE id = ?", [pid])
    assert trabajos_grado.por_actualizar(doc1) == []
    # Y sale en la web, como tesis de maestría.
    assert estudiantes.tesis_dirigidas(doc1) == [{"titulo": "Operadores compactos", "tesista": "Rosa Estudiante",
                                                  "anio": date.today().year, "nivel": "Maestría",
                                                  "programa": "Maestría de Prueba TG"}]


def test_trabajo_reprobado_pide_revisar_el_producto(app, gente):
    perfil = _hasta_perfil_aprobado(gente, "Sofía", "Grafos")
    doc1 = gente["doc1"]["id"]
    datos = trabajos_grado.datos_producto(perfil["id"], doc1)
    assert datos["tipo"] == estudiantes.TIPO_TESIS and datos["estado_publicacion"] == "en_preparacion"
    tipo = get_db().q("SELECT id FROM tipo_producto WHERE nombre = ?", [estudiantes.TIPO_TESIS])[0]["id"]
    pid = get_db().t.producto.insert(tipo_id=tipo, titulo="Grafos", anio=2026, estado_publicacion="en_preparacion",
                                     creado_por=doc1)["id"]
    get_db().t.producto_autor.insert(producto_id=pid, orden=1, externo_id=gente["Sofía"]["externo"])
    get_db().t.producto_autor.insert(producto_id=pid, orden=2, investigador_id=doc1)
    assert trabajos_grado.ligar(pid, perfil["id"], doc1) and not trabajos_grado.ligar(pid, perfil["id"], doc1)
    _defender(gente, perfil, notas=("30", "40"))
    assert [x["estado"] for x in trabajos_grado.por_actualizar(doc1)] == ["no_aprobado"]
    assert any(n["asunto"].startswith("El trabajo de Sofía Estudiante no fue aprobado") for n in notificaciones.todas(doc1))


def test_migracion_separa_las_tesis_de_maestria(app):
    """La 0012 renombra «Tesis dirigida» y pasa al tipo de maestría las de tesistas que cursaban una maestría."""
    db = get_db()
    db.execute("UPDATE tipo_producto SET nombre = 'Tesis dirigida' WHERE nombre = ?", [estudiantes.TIPO_TESIS])
    db.execute("DELETE FROM tipo_producto WHERE nombre = ?", [estudiantes.TIPO_TESIS_MAESTRIA])
    viejo = db.q("SELECT id FROM tipo_producto WHERE nombre = 'Tesis dirigida'")[0]["id"]
    uid = db.q("SELECT id FROM usuario ORDER BY id LIMIT 1")[0]["id"]
    ids = {}
    for nombre, nivel in (("Ana", "maestria"), ("Beto", "licenciatura")):
        ext = db.t.persona_externa.insert(nombres=nombre, apellidos="Tesista")["id"]
        db.t.estudiante.insert(externo_id=ext, nivel=nivel, desde=2020, hasta=2024)
        ids[nombre] = db.t.producto.insert(tipo_id=viejo, titulo=f"Tesis de {nombre}", anio=2023, creado_por=uid)["id"]
        db.t.producto_autor.insert(producto_id=ids[nombre], orden=1, externo_id=ext)
        db.t.producto_autor.insert(producto_id=ids[nombre], orden=2, investigador_id=uid)
    sql = open("migrations/0012-trabajos-de-grado.sql", encoding="utf-8").read()
    sql = sql[:sql.index("ALTER TABLE tramite_grado")]          # las columnas ya existen en la plantilla
    db.conn.execute(sql)
    tipos = {r["id"]: r["tipo"] for r in db.q("""SELECT p.id, t.nombre AS tipo FROM producto p
                                                JOIN tipo_producto t ON t.id = p.tipo_id WHERE p.id IN (?, ?)""",
                                             [ids["Ana"], ids["Beto"]])}
    assert tipos == {ids["Ana"]: estudiantes.TIPO_TESIS_MAESTRIA, ids["Beto"]: estudiantes.TIPO_TESIS}
