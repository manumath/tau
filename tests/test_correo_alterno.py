"""Correo alterno (PLAN §77): se agrega con verificación por enlace, sirve para ingresar y recuperar, y los avisos van al principal."""
import re

import pytest

from app.comun import config, correo, correo_alterno, usuarios
from app.comun.db import get_db, init_db


@pytest.fixture
def ana(tmp_path, monkeypatch):
    init_db(tmp_path / "a.db")
    monkeypatch.setattr(config, "CORREO_MODO", "memoria")
    correo.ENVIADOS.clear()
    return usuarios.crear("ana@fcpn.edu.bo", "Ana", "Paz", "clave-larga-1", es_investigador=False)


def _token():
    return re.search(r"/verificar-correo/([\w\-]+)", correo.ENVIADOS[-1].get_content()).group(1)


def test_sin_verificar_no_sirve_ni_reserva(ana):
    assert correo_alterno.solicitar(ana, "ana@umsa.bo") is None
    assert correo.ENVIADOS[-1]["To"] == "ana@umsa.bo"
    assert usuarios.por_email("ana@umsa.bo") is None
    otra = usuarios.crear("luis@fcpn.edu.bo", "Luis", "Rojas", "clave-larga-2", es_investigador=False)
    assert correo_alterno.solicitar(otra, "ana@umsa.bo") is None   # el pendiente de Ana no la reserva


def test_verificado_sirve_para_encontrar_la_cuenta(ana):
    correo_alterno.solicitar(ana, "Ana@UMSA.bo")
    assert correo_alterno.verificar(_token())
    assert usuarios.por_email("ana@umsa.bo")["id"] == ana["id"]
    assert usuarios.por_email("ana@fcpn.edu.bo")["id"] == ana["id"]


def test_el_enlace_vale_una_vez(ana):
    correo_alterno.solicitar(ana, "ana@umsa.bo")
    t = _token()
    assert correo_alterno.verificar(t) and correo_alterno.verificar(t) is None


def test_no_se_puede_tomar_un_correo_ajeno(ana):
    usuarios.crear("luis@umsa.bo", "Luis", "Rojas", "clave-larga-2", es_investigador=False)
    assert "No se pudo" in correo_alterno.solicitar(ana, "luis@umsa.bo")
    assert "principal" in correo_alterno.solicitar(ana, "ana@fcpn.edu.bo")
    assert "válido" in correo_alterno.solicitar(ana, "no-es-correo")


def test_uno_solo_verificado_por_direccion(ana):
    otra = usuarios.crear("luis@fcpn.edu.bo", "Luis", "Rojas", "clave-larga-2", es_investigador=False)
    correo_alterno.solicitar(ana, "x@umsa.bo")
    ta = _token()
    correo_alterno.solicitar(otra, "x@umsa.bo")
    tl = _token()
    assert correo_alterno.verificar(ta)
    assert correo_alterno.verificar(tl) is None   # ya es de Ana


def test_espera_entre_solicitudes_y_vencimiento(ana):
    correo_alterno.solicitar(ana, "a@umsa.bo")
    assert "Espere" in correo_alterno.solicitar(ana, "b@umsa.bo")
    get_db().execute("UPDATE correo_alterno SET expira_en = datetime('now', '-1 minute')")
    assert correo_alterno.verificar(_token()) is None


def test_quitar(ana):
    correo_alterno.solicitar(ana, "ana@umsa.bo")
    correo_alterno.verificar(_token())
    correo_alterno.quitar(ana["id"])
    assert usuarios.por_email("ana@umsa.bo") is None


def test_dominio_principal(monkeypatch):
    monkeypatch.setattr(config, "DOMINIO_PRINCIPAL", "fcpn.edu.bo")
    assert correo_alterno.error_dominio("a@fcpn.edu.bo") is None
    assert "@fcpn.edu.bo" in correo_alterno.error_dominio("a@umsa.bo")
    monkeypatch.setattr(config, "DOMINIO_PRINCIPAL", "")
    assert correo_alterno.error_dominio("a@umsa.bo") is None


# --- Por las rutas ---------------------------------------------------------------------------------------

def test_flujo_completo_por_las_rutas(admin, client, buzon):
    from tests.conftest import PASS_ADMIN, login
    assert "Mis correos" in client.get("/mis-correos").text
    r = client.post("/mis-correos", data={"email": "ada@umsa.bo"})
    assert r.status_code == 200 and buzon[-1]["To"] == "ada@umsa.bo"
    token = re.search(r"/verificar-correo/([\w\-]+)", buzon[-1].get_content()).group(1)

    otro = type(client)(client.app)    # el enlace se abre sin sesión, quizá en otro navegador
    assert "Confirmar" in otro.get(f"/verificar-correo/{token}").text
    assert usuarios.por_email("ada@umsa.bo") is None            # abrirlo no confirma
    assert "Correo confirmado" in otro.post(f"/verificar-correo/{token}").text

    assert login(otro, "ada@umsa.bo", PASS_ADMIN).headers["hx-redirect"] == "/"


def test_recuperar_con_el_alterno_escribe_al_principal(admin, client, buzon):
    client.post("/mis-correos", data={"email": "ada@umsa.bo"})
    token = re.search(r"/verificar-correo/([\w\-]+)", buzon[-1].get_content()).group(1)
    client.post(f"/verificar-correo/{token}")
    buzon.clear()
    otro = type(client)(client.app)
    otro.post("/recuperar", data={"email": "ada@umsa.bo"}, headers={"HX-Request": "true"})
    assert [m["To"] for m in buzon] == ["admin@test.cl"]


def test_fallos_con_el_alterno_cuentan_en_la_cuenta(admin, client, buzon):
    from tests.conftest import login
    client.post("/mis-correos", data={"email": "ada@umsa.bo"})
    client.post(f"/verificar-correo/{re.search(r'/verificar-correo/([\w\-]+)', buzon[-1].get_content()).group(1)}")
    get_db().execute("UPDATE intento_login SET fecha = datetime('now', '-1 hour') WHERE exito = 1")
    otro = type(client)(client.app)
    for i in range(config.LOGIN_MAX_FALLOS):
        login(otro, "ada@umsa.bo" if i % 2 else "admin@test.cl", "mala")
    assert "Demasiados intentos" in login(otro, "admin@test.cl", "mala").text
