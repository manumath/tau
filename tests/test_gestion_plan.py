"""Gestión del plan de mejora: ejecución de la bolsa, compromisos de unidades e informe anual (PLAN §75, prioridad 3)."""
from datetime import date

from app.calidad import actividades_mejora as am
from app.calidad import gestion_plan as gp
from app.calidad import marco, mejora
from app.comun import permisos, unidades, usuarios
from app.comun.db import get_db
from tests.conftest import HX, PASS_TEMP, login


def _mid():
    return marco.de_unidad(unidades.id_de("CMAT"))["id"]


def _plan():
    d = usuarios.por_email("admin@test.cl")
    permisos.asignar(d["id"], "direccion_carrera", unidades.id_de("CMAT"))
    r = usuarios.por_email("inv@test.cl")
    x, err = mejora.validar({"codigo": "A14", "titulo": "Gestión", "plazo": "2027-12-31", "responsable_id": str(d["id"]),
                             "prioridad": "alta"}, _mid())
    assert not err
    aid = mejora.crear(_mid(), x, d["id"])
    ids = []
    for codigo, presup, fuente, unidad in (("14.1", "1.000", "Recursos Propios", "DEAGEC"), ("14.2", "500", "TGN", "DTIC y DAF"),
                                           ("14.3", "", "", "")):
        x, err = am.validar({"codigo": codigo, "descripcion": f"Actividad {codigo}", "plazo": "2027-12-31", "presupuesto": presup,
                             "fuente": fuente, "unidad_responsable": unidad, "responsable_id": str(r["id"])}, _mid())
        assert not err, err
        ids.append(am.crear(aid, x, d["id"]))
    return d, r, ids


def test_ejecucion_por_fuente_y_por_anio(app):
    d, r, (t1, t2, t3) = _plan()
    assert gp.fijar_bolsa(_mid(), "20.000", d["id"]) == [] and gp.bolsa(_mid()) == 20000
    assert gp.fijar_bolsa(_mid(), "abc", d["id"]) != []
    ev = lambda **k: gp.validar_gasto({"concepto": "Papel", "monto": "300", "fecha": "2026-03-01", "fuente": "Recursos Propios", **k}, set())  # noqa: E731
    x, errores = ev()
    assert errores == []
    gp.registrar_gasto(am.obtener(t1), x, d["id"])
    x, _ = ev(monto="900", fecha="2027-01-10")
    gp.registrar_gasto(am.obtener(t1), x, d["id"])
    e = gp.ejecucion(_mid())
    assert (e["previsto"], e["ejecutado"], e["saldo"]) == (1500, 1200, 18800)
    assert e["por_fuente"]["Recursos Propios"] == {"previsto": 1000.0, "ejecutado": 1200.0}
    assert e["por_anio"] == {"2026": 300.0, "2027": 900.0}
    assert [t["id"] for t in e["excede"]] == [t1]                                # gastó más de lo previsto
    assert ev(monto="0")[1] and ev(monto="")[1] and ev(fecha="2999-01-01")[1] and ev(concepto="")[1]
    assert gp.quitar_gasto(_mid(), gp.gastos(_mid())[0]["id"], d["id"]) and len(gp.gastos(_mid())) == 1


def test_compromisos_y_actividades_sin_apoyo(app):
    d, r, (t1, t2, t3) = _plan()
    c = {x["unidad"]: x for x in gp.compromisos(_mid())}
    assert set(c) == {"DEAGEC", "DTIC", "DAF"} and c["DTIC"]["estado"] == "sin_nota"
    assert gp.sin_apoyo(_mid()) == {t1: ["DEAGEC"], t2: ["DAF", "DTIC"]}
    assert gp.guardar_compromiso(_mid(), "deagec", {"estado": "comprometido", "nota_enviada_en": "2026-12-01",
                                                    "respuesta_en": "2026-12-10", "detalle": "Apoyo con talleres"}, set(), d["id"]) == []
    assert gp.sin_apoyo(_mid()) == {t2: ["DAF", "DTIC"]}
    assert gp.guardar_compromiso(_mid(), "DTIC", {"estado": "comprometido"}, set(), d["id"]) != []     # faltan fechas
    assert gp.guardar_compromiso(_mid(), "DTIC", {"estado": "nota_enviada", "nota_enviada_en": "2026-12-02",
                                                  "respuesta_en": "2026-12-05"}, set(), d["id"]) == []
    assert {x["unidad"]: x for x in gp.compromisos(_mid())}["DTIC"]["respuesta_en"] is None     # sin respuesta aún
    assert gp.guardar_compromiso(_mid(), "no es sigla", {"estado": "sin_nota"}, set(), d["id"]) != []
    am.cancelar(am.obtener(t2), "Ya no hace falta")
    assert gp.sin_apoyo(_mid()) == {}


def test_informe_anual(app):
    d, r, (t1, t2, t3) = _plan()
    i = gp.informe_anual(_mid(), 2027)
    assert i["anio"] == 2027 and i["acciones"] and i["sin_apoyo"] == 2 and i["ejecutado_anio"] == 0


def test_pantallas_y_permisos(client, app):
    d, r, (t1, t2, t3) = _plan()
    usuarios.cambiar_password(r["id"], PASS_TEMP, temporal=False)
    login(client, "inv@test.cl", PASS_TEMP)
    assert client.get("/calidad/mejora/ejecucion").status_code == 403                  # el responsable no ve todo el plan
    assert client.get(f"/calidad/mejora/actividades/{t1}/gasto", headers=HX).status_code == 200
    r1 = client.post(f"/calidad/mejora/actividades/{t1}/gasto", data={"concepto": "Impresiones", "monto": "250",
                                                                      "fecha": "2026-05-05"}, headers=HX)
    assert r1.status_code in (200, 303) and len(gp.gastos(_mid())) == 1
    assert client.post("/calidad/mejora/ejecucion/bolsa", data={"bolsa": "1000"}, headers=HX).status_code == 403
    assert client.post(f"/calidad/mejora/ejecucion/gasto/{gp.gastos(_mid())[0]['id']}/quitar", headers=HX).status_code == 403
    client.post("/logout")
    login(client, "admin@test.cl", "Admin-clave-123")
    for url in ("/calidad/mejora/ejecucion", "/calidad/mejora/compromisos", "/calidad/mejora/informe",
                "/calidad/mejora/informe?anio=2027", "/calidad/mejora/ejecucion/bolsa", "/calidad/mejora/compromisos/DEAGEC"):
        assert client.get(url, headers=HX if "bolsa" in url or "DEAGEC" in url else {}).status_code == 200, url
    assert client.get("/calidad/mejora/compromisos/XXXX", headers=HX).status_code == 404
    assert client.post("/calidad/mejora/compromisos/DEAGEC", data={"estado": "comprometido"}, headers=HX).status_code == 200
    assert "Elija" in client.post("/calidad/mejora/compromisos/DEAGEC", data={"estado": ""}, headers=HX).text
    client.post("/calidad/mejora/ejecucion/bolsa", data={"bolsa": "20.000"}, headers=HX)
    assert gp.bolsa(_mid()) == 20000
    assert "Bs 20" in client.get("/calidad/mejora/ejecucion").text
    assert client.post(f"/calidad/mejora/ejecucion/gasto/{gp.gastos(_mid())[0]['id']}/quitar", headers=HX).status_code in (200, 303)
    assert gp.gastos(_mid()) == []
    assert date.today().year
