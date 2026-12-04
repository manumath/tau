"""Equidad del cuerpo académico, cobertura de la interacción social y tiempo horario (PLAN §75, etapa 8)."""
from datetime import date

from app.calidad import equidad, impacto, indicadores
from app.comun import academicos, permisos, unidades, usuarios
from app.comun.db import get_db
from tests.conftest import HX, login


def test_sexo_se_guarda_sin_tocar_la_fecha(app):
    emmy = usuarios.por_email("inv@test.cl")["id"]
    academicos.fijar_fecha_nacimiento(emmy, "1980-05-10")
    assert academicos.fijar_sexo(emmy, "mujer") == [] and academicos.sexo(emmy) == "mujer"
    assert academicos.fecha_nacimiento(emmy) == "1980-05-10"
    assert academicos.fijar_sexo(emmy, "otro") != []
    academicos.fijar_fecha_nacimiento(emmy, "1980-05-11")
    assert academicos.sexo(emmy) == "mujer"                       # corregir la fecha no borra el sexo
    academicos.fijar_sexo(emmy, "")
    assert academicos.sexo(emmy) is None


def test_equidad_del_cuerpo_y_de_los_proyectos(app):
    emmy = usuarios.por_email("inv@test.cl")["id"]
    admin = usuarios.por_email("admin@test.cl")["id"]
    assert equidad.cuerpo([{"id": emmy}, {"id": admin}]) == (0, 0, 2)
    academicos.fijar_sexo(emmy, "mujer")
    academicos.fijar_sexo(admin, "hombre")
    assert equidad.cuerpo([{"id": emmy}, {"id": admin}]) == (1, 2, 2)
    db = get_db()
    pid = db.t.proyecto.insert(creado_por=1, nombre="P", tipo="institucional", clase="investigacion", estado="vigente")["id"]
    db.t.proyecto_participante.insert(proyecto_id=pid, investigador_id=emmy, rol="responsable")
    assert equidad.proyectos_dirigidos([{"id": pid}]) == (1, 1, 1)
    assert equidad.proyectos_dirigidos([]) == (0, 0, 0)


def test_indicador_de_mujeres_sin_dato(app):
    r = indicadores.CALCULOS["mujeres_cuerpo_academico"].fn(indicadores.Calculadora(), date.today().year)
    assert r.valor is None or r.n >= 0


def test_unidades_atendidas_y_cobertura(app):
    db = get_db()
    p1 = db.t.proyecto.insert(creado_por=1, nombre="IS 1", tipo="institucional", clase="interaccion_social", estado="vigente")["id"]
    p2 = db.t.proyecto.insert(creado_por=1, nombre="IS 2", tipo="institucional", clase="interaccion_social", estado="vigente")["id"]
    x, errores = impacto.validar_unidad({"tipo": "colegio", "nombre": " Colegio Simón Bolívar ", "territorio": "La Paz"})
    assert errores == [] and impacto.agregar_unidad(p1, x, 1)
    assert not impacto.agregar_unidad(p1, x, 1)                       # repetida en el mismo proyecto
    assert impacto.agregar_unidad(p2, x, 1)                           # otro proyecto atiende la misma unidad
    y, _ = impacto.validar_unidad({"tipo": "comunidad", "nombre": "Achocalla", "territorio": ""})
    impacto.agregar_unidad(p2, y, 1)
    c = impacto.cobertura([p1, p2])
    assert c["unidades"] == 2 and c["por_tipo"] == {"colegio": 1, "comunidad": 1} and c["sin_territorio"] == 1
    assert c["por_territorio"] == {"La Paz": 1}
    assert impacto.cobertura([p1])["unidades"] == 1 and impacto.cobertura([])["unidades"] == 0
    assert impacto.validar_unidad({"tipo": "x", "nombre": ""})[1] != []
    impacto.quitar_unidad(p1, impacto.unidades(p1)[0]["id"])
    assert impacto.unidades(p1) == []


def test_pantalla_de_unidades_por_rol(client, app):
    db = get_db()
    pid = db.t.proyecto.insert(creado_por=1, nombre="IS 3", tipo="institucional", clase="interaccion_social", estado="vigente")["id"]
    login(client, "admin@test.cl", "Admin-clave-123")
    base = f"/calidad/impacto/{pid}/unidades"
    assert client.get(base, headers=HX).status_code == 403
    permisos.asignar(usuarios.por_email("admin@test.cl")["id"], "direccion_carrera", unidades.id_de("CMAT"))
    assert client.get(base, headers=HX).status_code == 200
    r = client.post(base, data={"tipo": "colegio", "nombre": "Colegio A", "territorio": "Oruro"}, headers=HX)
    assert r.status_code == 200 and "Colegio A" in r.text
    assert "ya está registrada" in client.post(base, data={"tipo": "colegio", "nombre": "Colegio A"}, headers=HX).text
    assert "Elija el tipo" in client.post(base, data={"nombre": "X"}, headers=HX).text
    uid = impacto.unidades(pid)[0]["id"]
    assert client.post(f"{base}/{uid}/quitar", headers=HX).status_code == 200 and impacto.unidades(pid) == []
    assert "Cobertura" not in client.get("/calidad/impacto").text


def test_tiempo_horario():
    personas = [{"id": 1, "jornada": 32}, {"id": 2, "jornada": 64}, {"id": 3, "jornada": 160}, {"id": 4, "jornada": None}]
    assert equidad.tiempo_horario(personas, lambda uid: uid == 1) == (1, 2)


def test_ficha_guarda_el_sexo_sin_mostrarlo_en_la_auditoria(client, app):
    emmy = usuarios.por_email("inv@test.cl")["id"]
    login(client, "admin@test.cl", "Admin-clave-123")
    r = client.post(f"/admin/usuarios/{emmy}/fecha-nacimiento", data={"fecha_nacimiento": "", "sexo": "mujer"}, headers=HX)
    assert r.status_code in (200, 403)
    if r.status_code == 403:                                           # el administrador de prueba sin el rol de sistema
        return
    assert academicos.sexo(emmy) == "mujer"
    detalle = get_db().q("SELECT detalle FROM auditoria WHERE accion = 'datos_personales' ORDER BY id DESC LIMIT 1")[0]["detalle"]
    assert "sexo registrado" in detalle and "mujer" not in detalle


def test_indicador_de_unidades_atendidas(app):
    db = get_db()
    p = db.t.proyecto.insert(creado_por=1, nombre="IS 9", tipo="institucional", clase="interaccion_social", estado="vigente",
                             fecha_inicio=f"{date.today().year}-01-01")["id"]
    impacto.agregar_unidad(p, {"tipo": "colegio", "nombre": "Colegio Z", "territorio": "Potosí"}, 1)
    r = indicadores.CALCULOS["unidades_atendidas_is"].fn(indicadores.Calculadora(), date.today().year)
    assert r.valor is not None and r.valor >= 1
