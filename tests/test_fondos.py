"""Fondos externos y asistentes de investigación (PLAN §75, etapa 11)."""
from datetime import date

from app.calidad import indicadores
from app.comun import permisos, unidades, usuarios
from app.comun.db import get_db
from app.investigacion import fondos
from app.servicios import oportunidades
from tests.conftest import PASS_TEMP, login
from tests.test_portal_estudiante import estudiantes_cargados, sofia  # noqa: F401


def _inv():
    u = usuarios.por_email("inv@test.cl")
    return usuarios.por_id(u["id"])


def test_validacion_y_ciclo(app):
    inv = _inv()
    _, e = fondos.validar({"titulo": "", "entidad": ""}, inv)
    assert len(e) == 2
    _, e = fondos.validar({"titulo": "T", "entidad": "E", "estado": "aprobada", "presentada_en": "2026-03-01"}, inv)
    assert "Indique la fecha del resultado." in e
    _, e = fondos.validar({"titulo": "T", "entidad": "E", "estado": "presentada", "presentada_en": "2026-03-01",
                           "resultado_en": "2026-02-01"}, inv)
    assert e
    _, e = fondos.validar({"titulo": "T", "entidad": "E", "monto": "-4"}, inv)
    assert e
    x, e = fondos.validar({"titulo": "Fondo A", "entidad": "ONG", "monto": "1500,50", "estado": "aprobada",
                           "presentada_en": f"{date.today().year}-01-10", "resultado_en": f"{date.today().year}-02-10"}, inv)
    assert e == [] and x["monto"] == 1500.5
    fid = fondos.crear(x, inv)
    y, _ = fondos.validar({"titulo": "Fondo B", "entidad": "ONG", "estado": "rechazada",
                           "presentada_en": f"{date.today().year}-01-10", "resultado_en": f"{date.today().year}-03-10"}, inv)
    fondos.crear(y, inv)
    assert fondos.resumen(date.today().year) == {"presentadas": 2, "aprobadas": 1, "resueltas": 2}
    r = indicadores.CALCULOS["fondos_aprobados"].fn(indicadores.Calculadora(), date.today().year)
    assert (r.valor, r.n) == (50.0, 2)
    fondos.eliminar(fid, inv)
    assert len(fondos.de(inv["id"])) == 1


def test_asistente_nace_al_seleccionar(sofia):
    from app.investigacion import proyectos
    from tests.test_portal_estudiante import _externo
    from tests.test_servicios_estudiante import _datos
    ext = _externo("1111111")
    emmy = _inv()
    pid = proyectos.crear(dict(nombre="Anillos", estado="vigente", fecha_inicio="2026-01-01"), emmy["id"], emmy["id"])
    oid, e = oportunidades.crear(_datos(tipo="ayudantia", titulo="Ayudante en Anillos", proyecto_id=str(pid)), emmy)
    assert e == []
    oportunidades.cambiar_estado(oid, "publicada", emmy)
    assert oportunidades.postular(oid, ext, "") == []
    [x] = oportunidades.postulaciones(oid)
    assert fondos.asistentes() == []
    assert oportunidades.decidir(x["id"], "seleccionada", "", emmy) == []
    [a] = fondos.asistentes()
    assert (a["nombres"], a["vigente"]) == ("Sofía", 1) and fondos.asistentes_vigentes() == 1
    assert [z["id"] for z in fondos.de_mis_proyectos(emmy)] == [a["id"]]
    r = indicadores.CALCULOS["asistentes_investigacion"].fn(indicadores.Calculadora(), date.today().year)
    assert r.valor == 1
    assert oportunidades.decidir(x["id"], "no_seleccionada", "", emmy) == [] and fondos.asistentes() == []   # cambia la decisión
    oportunidades.decidir(x["id"], "seleccionada", "", emmy)
    otro = usuarios.crear("otro@test.cl", "Otro", "Docente", PASS_TEMP)
    assert fondos.terminar_asistencia(fondos.asistentes()[0]["id"], {**otro, "roles": []}) is False
    assert fondos.terminar_asistencia(fondos.asistentes()[0]["id"], emmy) is True
    assert fondos.asistentes_vigentes() == 0 and fondos.terminar_asistencia(a["id"], emmy) is False


def test_pantallas_por_rol(client, app):
    emmy = usuarios.por_email("inv@test.cl")["id"]
    usuarios.cambiar_password(emmy, PASS_TEMP, temporal=False)
    login(client, "inv@test.cl", PASS_TEMP)
    assert client.get("/investigacion/fondos").status_code == 200
    r = client.post("/investigacion/fondos", data={"titulo": "Fondo Z", "entidad": "ONG", "estado": "preparacion"})
    assert r.status_code in (200, 303)
    fid = get_db().q("SELECT id FROM fondo_externo")[0]["id"]
    assert "Fondo Z" in client.get(f"/investigacion/fondos/{fid}").text
    assert client.get("/investigacion/fondos/todos").status_code == 403
    assert client.get("/investigacion/asistentes").status_code == 200
    client.post(f"/investigacion/fondos/{fid}", data={"titulo": "Fondo Y", "entidad": "ONG", "estado": "preparacion"})
    assert fondos.obtener(fid)["titulo"] == "Fondo Y"
    client.post("/logout")
    otro = usuarios.crear("otro@test.cl", "Otro", "Docente", PASS_TEMP)
    usuarios.cambiar_password(otro["id"], PASS_TEMP, temporal=False)
    login(client, "otro@test.cl", PASS_TEMP)
    assert client.get(f"/investigacion/fondos/{fid}").status_code == 403           # el fondo es de otra persona
    assert client.get("/investigacion/fondos/todos").status_code == 403
    client.post("/logout")
    login(client, "admin@test.cl", "Admin-clave-123")                              # con la Dirección del Instituto
    assert "Fondo Y" in client.get(f"/investigacion/fondos/{fid}").text and "Fondo Y" in client.get("/investigacion/fondos/todos").text
    assert client.post(f"/investigacion/fondos/{fid}/eliminar").status_code == 403    # solo su responsable edita
    assert client.get("/investigacion/asistentes").status_code == 200
    client.post("/logout")
    login(client, "inv@test.cl", PASS_TEMP)
    client.post(f"/investigacion/fondos/{fid}/eliminar")
    assert fondos.obtener(fid) is None
