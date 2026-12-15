"""Normativa y sesiones (PLAN §75, etapa 3): registro con permisos, validación, filtros y el indicador de sesiones del
Consejo de Carrera con representación docente y estudiantil."""
from datetime import date

import pytest

from app.calidad import evidencias, indicadores, marco, normativa
from app.comun import permisos, unidades, usuarios
from tests.conftest import HX, login

CLAVE = "Clave-normativa-1"
HOY = date.today()
ANIO = HOY.year


def _norma(**c):
    return {"organo": "hcu", "tipo": "resolucion", "numero": "443/2025", "titulo": "Reglamento de Evaluación y Acreditación",
            "fecha": "2025-06-10", "estado": "vigente", **c}


def _sesion(**c):
    return {"instancia": "hcc", "fecha": f"{ANIO}-01-05", "tema": "Plan de mejora", "docentes": "3", "estudiantes": "2", **c}


def test_validar_norma():
    x, e = normativa.validar_norma(_norma(), set())
    assert not e and x["numero"] == "443/2025"
    _, e = normativa.validar_norma(_norma(organo="x", titulo="", fecha="mañana"), set())
    assert len(e) == 3
    _, e = normativa.validar_norma(_norma(fecha=f"{ANIO + 1}-01-01"), set())
    assert "futura" in e[0]
    _, e = normativa.validar_norma(_norma(evidencia_id="99"), {1})
    assert "evidencia" in e[0]


def test_validar_sesion():
    x, e = normativa.validar_sesion(_sesion(), set())
    assert not e and (x["docentes"], x["estudiantes"], x["titulados"]) == (3, 2, 0)
    _, e = normativa.validar_sesion(_sesion(docentes="-1"), set())
    assert "asistentes" in e[0]
    _, e = normativa.validar_sesion(_sesion(fecha=f"{ANIO + 1}-01-01"), set())
    assert "se haya realizado" in e[0]


def test_registrar_filtrar_y_eliminar(carrera):
    r = carrera.post("/calidad/normativa", headers=HX, data=_norma())
    assert r.status_code == 200 and len(normativa.normas()) == 1
    carrera.post("/calidad/normativa", headers=HX, data=_norma(organo="hcf", titulo="Otra", numero="1/2026", estado="derogada"))
    assert len(normativa.normas(organo="hcf")) == 1 and len(normativa.normas(estado="vigente")) == 1
    assert len(normativa.normas(texto="443")) == 1
    n = normativa.normas()[0]
    assert "Reglamento" in carrera.get("/calidad/normativa").text or "Otra" in carrera.get("/calidad/normativa").text
    r = carrera.put(f"/calidad/normativa/{n['id']}", headers=HX, data=_norma(titulo="Cambiado", fecha=n["fecha"]))
    assert normativa.norma(n["id"])["titulo"] == "Cambiado"
    carrera.delete(f"/calidad/normativa/{n['id']}", headers=HX)
    assert normativa.norma(n["id"]) is None
    r = carrera.post("/calidad/normativa", headers=HX, data=_norma(titulo=""))
    assert "Escriba el título" in r.text and len(normativa.normas()) == 1


def test_sesiones_y_el_indicador(carrera):
    for d in (_sesion(), _sesion(estudiantes="0", fecha=f"{ANIO}-02-05"), _sesion(instancia="comision", estudiantes="0")):
        assert carrera.post("/calidad/sesiones", headers=HX, data=d).status_code == 200
    assert len(normativa.sesiones()) == 3 and len(normativa.sesiones(instancia="hcc")) == 2
    assert normativa.sesiones_con_representacion(ANIO) == (1, 2)       # la de la Comisión no cuenta
    assert "Plan de mejora" in carrera.get(f"/calidad/sesiones?anio={ANIO}").text
    m = marco.de_unidad(unidades.carrera())
    r = indicadores.CALCULOS["sesiones_con_representacion"].fn(indicadores.Calculadora(marco_id=m["id"]), ANIO)
    assert (r.valor, r.n) == (50.0, 2)
    s = normativa.sesiones()[0]
    carrera.delete(f"/calidad/sesiones/{s['id']}", headers=HX)
    assert normativa.sesion(s["id"]) is None


def test_el_indicador_de_sesiones_es_automatico_en_el_marco(app):
    from app.comun.db import get_db
    f = get_db().q("SELECT fuente FROM indicador_calidad WHERE codigo = 'D1.2.a'")
    assert f and f[0]["fuente"] == "auto:sesiones_con_representacion"


@pytest.fixture
def cuenta(app):
    def crear(email, rol, sigla):
        u = usuarios.crear(email, "Prueba", "Normativa", CLAVE, debe_cambiar_pass=False, es_investigador=False)
        permisos.asignar(u["id"], rol, unidades.id_de(sigla))
        return u
    return crear


def test_permisos(client, cuenta):
    cuenta("coord@test.cl", "coordinacion_academica", "CMAT")
    cuenta("comision@test.cl", "comision_calidad", "UMSA")
    cuenta("datos@test.cl", "gestion_datos", "CMAT")
    login(client, "coord@test.cl", CLAVE)
    assert client.get("/calidad/normativa").status_code == 200 and client.get("/calidad/sesiones").status_code == 200
    assert client.get("/calidad/normativa/nueva").status_code == 403
    assert client.post("/calidad/normativa", data=_norma()).status_code == 403
    assert client.post("/calidad/sesiones", data=_sesion()).status_code == 403
    client.get("/logout")
    login(client, "datos@test.cl", CLAVE)
    assert client.get("/calidad/normativa").status_code == 403           # los datos no son de su tarea
    client.get("/logout")
    login(client, "comision@test.cl", CLAVE)
    assert client.post("/calidad/normativa", headers=HX, data=_norma()).status_code == 200
    assert len(normativa.normas()) == 1


def test_normativa_en_la_web(carrera):
    """`/api/v1/normativa` (PLAN §76, etapa 10): solo lo marcado, con el archivo; nunca la nota."""
    from starlette.testclient import TestClient
    mid = marco.de_unidad(unidades.carrera())["id"]
    pdf = b"%PDF-1.4\n" + b"0" * 64
    eid = evidencias.crear(mid, "documento", {"titulo": "Reglamento", "descripcion": None, "fecha": None, "vigente_hasta": None,
                                              "url": None, "criterios": []}, None, "reglamento.pdf", pdf)
    carrera.post("/calidad/normativa", headers=HX, data=_norma(web="1", nota="Nota interna", evidencia_id=str(eid)))
    carrera.post("/calidad/normativa", headers=HX, data=_norma(titulo="Solo interna", numero="2/2026"))
    publica = next(n for n in normativa.normas() if n["web"])
    assert "Web" in carrera.get("/calidad/normativa").text
    c = TestClient(carrera.app)
    lista = c.get("/api/v1/normativa").json()
    assert [(n["titulo"], n["tipo"], n["organo"], n["estado"]) for n in lista] == [
        ("Reglamento de Evaluación y Acreditación", "Resolución", "Consejo Universitario (HCU)", "Vigente")]
    assert lista[0]["documento"].endswith(f"/api/v1/normativa/{publica['id']}/documento")
    assert "Nota interna" not in c.get("/api/v1/normativa").text
    r = c.get(f"/api/v1/normativa/{publica['id']}/documento")
    assert r.status_code == 200 and r.content == pdf
    interna = next(n for n in normativa.normas() if not n["web"])
    assert c.get(f"/api/v1/normativa/{interna['id']}/documento").status_code == 404
    # Se desmarca al editar.
    carrera.put(f"/calidad/normativa/{publica['id']}", headers=HX, data=_norma(evidencia_id=str(eid)))
    assert c.get("/api/v1/normativa").json() == []
