"""Reclamos y sugerencias del personal con respuesta trazable (PLAN §75, prioridad 3)."""
from datetime import date

from app.calidad import indicadores
from app.comun import permisos, unidades, usuarios
from app.comun.db import get_db
from app.servicios import reclamos as rec
from tests.conftest import HX, PASS_TEMP, login


def _gestor():
    d = usuarios.por_email("admin@test.cl")
    permisos.asignar(d["id"], "direccion_carrera", unidades.id_de("CMAT"))
    return usuarios.por_id(d["id"])


def test_envio_numero_y_validacion(app):
    emmy = usuarios.por_email("inv@test.cl")["id"]
    assert rec.enviar(emmy, "otro", "A", "Texto largo suficiente")[1] and rec.enviar(emmy, "reclamo", "", "Texto largo suficiente")[1]
    assert rec.enviar(emmy, "reclamo", "Aula", "corto")[1]
    r1, e = rec.enviar(emmy, "reclamo", "Aula sin proyector", "El aula 3 no tiene proyector hace un mes.")
    r2, _ = rec.enviar(emmy, "sugerencia", "Horarios", "Sugiero ampliar el horario de la biblioteca.")
    assert e == [] and rec.obtener(r1)["numero"] == f"R-{date.today().year}-001" and rec.obtener(r2)["numero"].endswith("002")
    assert [x["evento"] for x in rec.historial(r1, False)] == ["recibido"]


def test_atencion_trazable(app):
    g = _gestor()
    emmy = usuarios.por_email("inv@test.cl")["id"]
    rid, _ = rec.enviar(emmy, "reclamo", "Aula", "El aula 3 no tiene proyector hace un mes.")
    assert rec.asignar(rid, emmy, g) != []                                  # quien no atiende no puede ser responsable
    assert rec.asignar(rid, g["id"], g) == [] and rec.obtener(rid)["estado"] == "en_atencion"
    assert rec.anotar(rid, "Hablé con infraestructura", g, True) == [] and rec.anotar(rid, "", g, True) != []
    assert rec.anotar(rid, "Pedimos presupuesto", g, False) == []
    assert [e["evento"] for e in rec.historial(rid, False)] == ["recibido", "asignado", "nota"]      # sin la nota interna
    assert len(rec.historial(rid, True)) == 4
    assert rec.cerrar(rid, g) != []                                          # antes hay que responder
    assert rec.responder(rid, "", g) != [] and rec.responder(rid, "Se compró un proyector.", g) == []
    assert rec.responder(rid, "Otra vez", g) != []
    assert rec.cerrar(rid, g) == [] and rec.obtener(rid)["estado"] == "cerrado"
    assert get_db().q("SELECT COUNT(*) n FROM notificacion WHERE usuario_id = ?", [emmy])[0]["n"] >= 1
    emmy_u = usuarios.por_id(emmy)
    assert rec.responder(rid, "x", emmy_u) != [] and rec.puede_gestionar(emmy_u) is False


def test_indicador(app):
    g = _gestor()
    emmy = usuarios.por_email("inv@test.cl")["id"]
    rec.enviar(emmy, "reclamo", "Uno", "Primer reclamo con detalle suficiente.")
    rid, _ = rec.enviar(emmy, "reclamo", "Dos", "Segundo reclamo con detalle suficiente.")
    rec.responder(rid, "Atendido.", g)
    r = indicadores.CALCULOS["reclamos_atendidos"].fn(indicadores.Calculadora(), date.today().year)
    assert (r.valor, r.n) == (50.0, 2)


def test_pantallas_por_rol(client, app):
    emmy = usuarios.por_email("inv@test.cl")["id"]
    usuarios.cambiar_password(emmy, PASS_TEMP, temporal=False)
    login(client, "inv@test.cl", PASS_TEMP)
    assert client.get("/servicios/reclamos").status_code == 200
    r = client.post("/servicios/reclamos", data={"tipo": "reclamo", "asunto": "Aula", "texto": "El aula 3 no tiene proyector."})
    assert r.status_code in (200, 303)
    rid = get_db().q("SELECT id FROM reclamo")[0]["id"]
    assert "R-" in client.get(f"/servicios/reclamos/{rid}").text
    assert "Atención" not in client.get(f"/servicios/reclamos/{rid}").text
    assert client.get("/servicios/reclamos/casos").status_code == 403
    assert client.post(f"/servicios/reclamos/{rid}/responder", data={"respuesta": "x"}).status_code == 403
    assert "al menos" not in client.post("/servicios/reclamos", data={"tipo": "reclamo", "asunto": "", "texto": "x"}).text
    client.post("/logout")
    login(client, "admin@test.cl", "Admin-clave-123")
    assert client.get(f"/servicios/reclamos/{rid}").status_code == 403           # otra persona sin el rol
    _gestor()
    t = client.get(f"/servicios/reclamos/{rid}").text
    assert "Atención" in t and client.get("/servicios/reclamos/casos").status_code == 200
    client.post(f"/servicios/reclamos/{rid}/nota", data={"texto": "Interna", "interna": "1"})
    client.post(f"/servicios/reclamos/{rid}/responder", data={"respuesta": "Resuelto"})
    assert get_db().q("SELECT estado FROM reclamo")[0]["estado"] == "respondido"
    client.post("/logout")
    login(client, "inv@test.cl", PASS_TEMP)
    t = client.get(f"/servicios/reclamos/{rid}").text
    assert "Resuelto" in t and "Interna" not in t
    assert HX
