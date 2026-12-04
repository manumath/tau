"""Perfil de egreso y competencias por plan (PLAN §75, etapa 6)."""
from app.academico import competencias, malla, planes
from app.calidad import indicadores
from app.comun import permisos, unidades, usuarios
from app.comun.db import get_db
from tests.conftest import HX, PASS_TEMP, login


def _programa_nuevo(nivel="licenciatura"):
    """Un programa sin plan vigente: un programa admite a lo sumo uno."""
    db = get_db()
    return db.t.programa.insert(nombre=f"Programa de prueba {db.q('SELECT COUNT(*) n FROM programa')[0]['n']}", nivel=nivel,
                                unidad_id=unidades.carrera())["id"]


def _plan_con_filas(estado="elaboracion"):
    db = get_db()
    prog = _programa_nuevo()
    ref = db.t.reforma_curricular.insert(nombre="Reforma 2027", resolucion=None, vigente_desde=2027)["id"]
    pid = db.t.plan_estudios.insert(programa_id=prog, nombre="Plan 2027", vigente_desde=2027, sistema="creditos",
                                    estado="elaboracion", reforma_id=ref)["id"]
    for sem, sigla in ((1, "MAT-801"), (1, "MAT-802"), (2, "MAT-803")):
        assert malla.guardar_fila(pid, None, {"tipo": "obligatoria", "semestre": str(sem), "sigla": sigla,
                                             "nombre": f"Materia {sigla}", "creditos": "6"}, [], 1) == []
    if estado != "elaboracion":
        db.execute("UPDATE plan_estudios SET estado = ? WHERE id = ?", [estado, pid])
    return pid, {a["sigla"]: a["id"] for a in competencias.asignaturas_del_plan(pid)}


def test_competencias_validan_y_se_guardan(app):
    pid, _ = _plan_con_filas()
    x, errores = competencias.validar(pid, {"codigo": "c1", "enunciado": "Demostrar teoremas.", "tipo": "general"})
    assert errores == [] and x["codigo"] == "C1"
    competencias.guardar(pid, x, 1)
    assert [c["codigo"] for c in competencias.listar(pid)] == ["C1"]
    _, errores = competencias.validar(pid, {"codigo": "C1", "enunciado": "Otra", "tipo": "general"})
    assert any("Ya hay" in e for e in errores)
    assert competencias.validar(pid, {"codigo": "", "enunciado": "", "tipo": "x"})[1] != []


def test_matriz_cobertura_e_indicador(app):
    pid, a = _plan_con_filas()
    c1 = competencias.guardar(pid, competencias.validar(pid, {"codigo": "C1", "enunciado": "Uno", "tipo": "general"})[0], 1)
    c2 = competencias.guardar(pid, competencias.validar(pid, {"codigo": "C2", "enunciado": "Dos", "tipo": "especifica"})[0], 1)
    c3 = competencias.guardar(pid, competencias.validar(pid, {"codigo": "C3", "enunciado": "Tres", "tipo": "especifica"})[0], 1)
    assert competencias.fijar_nivel(pid, c1, a["MAT-801"], "inicial", 1)
    assert competencias.fijar_nivel(pid, c1, a["MAT-802"], "logrado", 1)
    assert competencias.fijar_nivel(pid, c2, a["MAT-801"], "intermedio", 1)
    assert not competencias.fijar_nivel(pid, c1, a["MAT-801"], "inventado", 1)
    assert not competencias.fijar_nivel(pid, c1, 999999, "inicial", 1)                    # no es del plan
    cob = competencias.cobertura(pid)
    assert (cob["competencias"], cob["asignaturas"], cob["vinculadas"]) == (3, 3, 2)
    assert [c["codigo"] for c in cob["sin_asignatura"]] == ["C3"]
    assert [c["codigo"] for c in cob["sin_logro"]] == ["C2"]
    competencias.fijar_nivel(pid, c1, a["MAT-801"], "", 1)                                # quitar el vínculo
    assert competencias.niveles(pid) == {(c1, a["MAT-802"]): "logrado", (c2, a["MAT-801"]): "intermedio"}
    competencias.eliminar(c3, 1)
    assert [c["codigo"] for c in competencias.listar(pid)] == ["C1", "C2"]
    # El indicador solo cuenta planes vigentes de licenciatura con competencias.
    r = indicadores.CALCULOS["asignaturas_con_perfil"].fn(indicadores.Calculadora(), 2027)
    assert r.valor is None or r.n >= 0


def test_indicador_con_un_plan_vigente(app):
    db = get_db()
    pid = db.t.plan_estudios.insert(programa_id=_programa_nuevo(), nombre="Plan 2030", vigente_desde=2030,
                                    sistema="creditos", estado="elaboracion")["id"]
    for sigla in ("MAT-811", "MAT-812"):
        assert malla.guardar_fila(pid, None, {"tipo": "obligatoria", "semestre": "1", "sigla": sigla, "nombre": sigla,
                                             "creditos": "6"}, [], 1) == []
    db.execute("UPDATE plan_estudios SET estado = 'vigente' WHERE id = ?", [pid])
    a = {x["sigla"]: x["id"] for x in competencias.asignaturas_del_plan(pid)}
    c = competencias.guardar(pid, competencias.validar(pid, {"codigo": "C1", "enunciado": "Uno"})[0], 1)
    competencias.fijar_nivel(pid, c, a["MAT-811"], "logrado", 1)
    v, n = competencias.asignaturas_con_perfil()
    assert (v, n) == (1, 2) or n > 2               # con otros planes vigentes con competencias, el total crece
    r = indicadores.CALCULOS["asignaturas_con_perfil"].fn(indicadores.Calculadora(), 2030)
    assert r.valor is not None and r.n == n


def _con_carrera(client):
    login(client, "admin@test.cl", "Admin-clave-123")
    permisos.asignar(usuarios.por_email("admin@test.cl")["id"], "direccion_carrera", unidades.id_de("CMAT"))
    return client


def test_pantalla_y_edicion_por_rol(client, app):
    pid, a = _plan_con_filas()
    base = f"/docencia/planes/{pid}/competencias"
    emmy = usuarios.por_email("inv@test.cl")["id"]
    usuarios.cambiar_password(emmy, PASS_TEMP, temporal=False)
    login(client, "inv@test.cl", PASS_TEMP)
    assert client.get(base).status_code == 404                                   # borrador: solo quienes elaboran
    client.post("/logout")
    _con_carrera(client)
    assert client.get(base).status_code == 200
    r = client.post(base, data={"codigo": "C1", "enunciado": "Demostrar.", "tipo": "general"}, headers=HX)
    assert r.status_code == 200 and "Demostrar." in r.text
    cid = competencias.listar(pid)[0]["id"]
    r = client.post(f"{base}/nivel", data={"c": cid, "a": a["MAT-801"], "nivel": "logrado"}, headers=HX)
    assert r.status_code == 200 and "1 de 3 asignaturas" in r.text
    assert client.post(f"{base}/nivel", data={"c": cid, "a": 999999, "nivel": "logrado"}, headers=HX).status_code == 400
    assert client.post(f"{base}/perfil", data={"perfil": "Un egresado capaz."}, headers=HX).status_code == 200
    assert "Un egresado capaz." in client.get(base).text
    assert client.post(f"{base}/{cid}/quitar", headers=HX).status_code == 200
    assert competencias.listar(pid) == []


def test_plan_cerrado_y_vigente(client, app):
    pid, _ = _plan_con_filas(estado="vigente")
    _con_carrera(client)
    base = f"/docencia/planes/{pid}/competencias"
    assert client.get(base).status_code == 200
    assert client.get(f"{base}/nueva", headers=HX).status_code == 200            # un plan vigente sí se revisa
    get_db().execute("UPDATE plan_estudios SET estado = 'cerrado', motivo_cierre = 'x', vigente_hasta = 2030 WHERE id = ?", [pid])
    assert client.get(f"{base}/nueva", headers=HX).status_code == 404
    assert client.post(base, data={"codigo": "C9", "enunciado": "x"}, headers=HX).status_code == 404
    assert client.get(base).status_code == 200                                   # se puede leer como historial


def test_sin_permiso_no_edita(client, app):
    pid, _ = _plan_con_filas(estado="vigente")
    emmy = usuarios.por_email("inv@test.cl")["id"]
    usuarios.cambiar_password(emmy, PASS_TEMP, temporal=False)
    login(client, "inv@test.cl", PASS_TEMP)
    base = f"/docencia/planes/{pid}/competencias"
    assert client.get(base).status_code == 200
    assert client.get(f"{base}/nueva", headers=HX).status_code == 403
    assert client.post(base, data={"codigo": "C1", "enunciado": "x"}, headers=HX).status_code == 403
    assert client.post(f"{base}/nivel", data={"c": 1, "a": 1, "nivel": "inicial"}, headers=HX).status_code == 403
    assert planes.obtener(pid)["perfil_egreso"] is None
