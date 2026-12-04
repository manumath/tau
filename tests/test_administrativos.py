"""Personal administrativo y encuestas a administrativos (PLAN §75, etapa 4): registro con permisos, invitaciones solo a los
activos y las plantillas nuevas."""
import pytest

from app.calidad import administrativos
from app.comun import permisos, unidades, usuarios
from app.comun.db import get_db
from app.estudiantil import encuestas
from app.estudiantil.plantillas_encuesta import PLANTILLAS
from tests.conftest import HX, login

CLAVE = "Clave-administrativos-1"


def _datos(i=1, **c):
    return {"nombres": f"Persona{i}", "apellidos": f"Apoyo{i}", "email": f"apoyo{i}@ej.test", "cargo": "Secretaría", **c}


def test_validar():
    x, e = administrativos.validar(_datos())
    assert not e and x["email"] == "apoyo1@ej.test"
    _, e = administrativos.validar(_datos(email="no-es-correo", nombres=""))
    assert len(e) == 2


def test_registro_y_estado(carrera):
    assert carrera.post("/calidad/administrativos", headers=HX, data=_datos()).status_code == 200
    r = carrera.post("/calidad/administrativos", headers=HX, data=_datos(nombres="Otra"))
    assert "Ya hay una persona" in r.text and len(administrativos.listar()) == 1
    a = administrativos.listar()[0]
    carrera.put(f"/calidad/administrativos/{a['id']}", headers=HX, data=_datos(cargo="Kardex"))
    assert administrativos.obtener(a["id"])["cargo"] == "Kardex"
    carrera.post(f"/calidad/administrativos/{a['id']}/activo", headers=HX)
    assert administrativos.listar(activos=True) == []
    assert "Persona1" in carrera.get("/calidad/administrativos").text


def test_encuesta_a_administrativos_solo_activos(carrera):
    for i in range(3):
        administrativos.crear(administrativos.validar(_datos(i))[0], 1)
    administrativos.cambiar_activo(administrativos.listar()[0])
    eid = encuestas.crear_desde_plantilla("administrativos", 1)
    e = encuestas.obtener(eid)
    assert e["publico"] == "administrativos" and e["anonima"]
    assert len(encuestas.destinatarios(e)[0]) == 2
    assert encuestas.abrir(eid, 1)[0] == 2
    assert get_db().q("SELECT COUNT(*) n FROM invitacion_encuesta WHERE encuesta_id = ?", [eid])[0]["n"] == 2


@pytest.mark.parametrize("clave", ["mision", "autoridades", "administrativos"])
def test_plantillas_nuevas(app, clave):
    eid = encuestas.crear_desde_plantilla(clave, 1)
    assert eid and len(encuestas.preguntas(eid)) == len(PLANTILLAS[clave]["preguntas"])
    assert encuestas.obtener(eid)["publico"] == PLANTILLAS[clave]["publico"]


@pytest.fixture
def cuenta(app):
    def crear(email, rol, sigla):
        u = usuarios.crear(email, "Prueba", "Administrativos", CLAVE, debe_cambiar_pass=False, es_investigador=False)
        permisos.asignar(u["id"], rol, unidades.id_de(sigla))
        return u
    return crear


def test_permisos(client, cuenta):
    cuenta("comision@test.cl", "comision_calidad", "UMSA")
    cuenta("datos@test.cl", "gestion_datos", "CMAT")
    login(client, "comision@test.cl", CLAVE)
    assert client.get("/calidad/administrativos").status_code == 403          # son datos personales
    assert client.post("/calidad/administrativos", data=_datos()).status_code == 403
    client.get("/logout")
    login(client, "datos@test.cl", CLAVE)
    assert client.get("/calidad/administrativos").status_code == 200
    assert client.post("/calidad/administrativos", headers=HX, data=_datos()).status_code == 200
