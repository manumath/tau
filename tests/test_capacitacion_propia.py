"""La capacitación que registra cada académico (PLAN §57): queda por revisar y solo cuenta si se aprueba."""
from app.calidad import capacitacion, evidencias
from app.comun import notificaciones, permisos, unidades, usuarios
from app.comun.db import get_db
from tests.conftest import HX, PASS_ADMIN, PASS_TEMP, login

DATOS = {"titulo": "Curso de LaTeX", "area": "disciplinar", "fecha_inicio": "2025-03-01", "fecha_fin": "2025-03-05",
         "horas": "20"}


def _investigador(client):
    uid = usuarios.por_email("inv@test.cl")["id"]
    usuarios.cambiar_password(uid, PASS_TEMP, temporal=False)
    login(client, "inv@test.cl", PASS_TEMP)
    return uid


def test_registrar_la_propia_y_revisarla(client):
    uid = _investigador(client)
    assert "Mis capacitaciones" in client.get("/mis-capacitaciones").text
    assert 'data-aviso="privacidad"' in client.get("/mis-capacitaciones/nueva", headers=HX).text
    # El usuario_id que llegue en el formulario no manda: siempre es la propia.
    client.post("/mis-capacitaciones", headers=HX, data={**DATOS, "usuario_id": "1"})
    c = capacitacion.listar(estado=None)[0]
    assert (c["usuario_id"], c["estado"]) == (uid, "pendiente")
    assert capacitacion.listar() == []                                   # aún no cuenta
    assert client.post(f"/calidad/capacitacion/{c['id']}/aprobar", headers=HX).status_code == 403

    admin = usuarios.por_email("admin@test.cl")["id"]
    permisos.asignar(admin, "direccion_carrera", unidades.carrera())
    client.post("/logout")
    login(client, "admin@test.cl", PASS_ADMIN)
    assert "Por revisar (1)" in client.get("/calidad/capacitacion").text
    assert "Indique el motivo" in client.post(f"/calidad/capacitacion/{c['id']}/rechazar", headers=HX, data={}).text
    client.post(f"/calidad/capacitacion/{c['id']}/rechazar", headers=HX, data={"motivo": "Falta el certificado"})
    assert capacitacion.obtener(c["id"])["estado"] == "rechazada" and capacitacion.listar() == []
    assert any(n["asunto"] == "Capacitación rechazada" for n in notificaciones.todas(uid))

    client.post("/logout")
    _investigador(client)
    assert "Falta el certificado" in client.get("/mis-capacitaciones").text
    client.put(f"/mis-capacitaciones/{c['id']}", headers=HX, data={**DATOS, "titulo": "Curso de LaTeX avanzado"})
    assert capacitacion.obtener(c["id"])["estado"] == "pendiente"
    assert capacitacion.resolver(capacitacion.obtener(c["id"]), True, admin) == []
    assert [x["titulo"] for x in capacitacion.listar()] == ["Curso de LaTeX avanzado"]
    # Aprobada, ya no la cambia ni la quita quien la registró.
    assert client.delete(f"/mis-capacitaciones/{c['id']}", headers=HX).status_code == 403
    assert client.put(f"/mis-capacitaciones/{c['id']}", headers=HX, data=DATOS).status_code == 403


def test_certificado_propio(client):
    uid = _investigador(client)
    pdf = b"%PDF-1.4\n%prueba\n"
    r = client.post("/mis-capacitaciones", headers=HX, data=DATOS, files={"archivo": ("x.txt", b"hola", "text/plain")})
    assert "Certificado:" in r.text and capacitacion.listar(estado=None) == []
    client.post("/mis-capacitaciones", headers=HX, data=DATOS, files={"archivo": ("c.pdf", pdf, "application/pdf")})
    c = capacitacion.listar(estado=None)[0]
    primera = c["evidencia_id"]
    assert client.get(f"/mis-capacitaciones/{c['id']}/certificado").content == pdf
    assert client.get(f"/calidad/capacitacion/{c['id']}/certificado").status_code == 403
    client.put(f"/mis-capacitaciones/{c['id']}", headers=HX, data=DATOS,
               files={"archivo": ("c2.pdf", pdf + b"2", "application/pdf")})
    assert capacitacion.obtener(c["id"])["evidencia_id"] != primera and evidencias.obtener(primera) is None
    client.delete(f"/mis-capacitaciones/{c['id']}", headers=HX)
    assert get_db().q("SELECT COUNT(*) n FROM evidencia_calidad")[0]["n"] == 0
    assert capacitacion.listar(usuario=uid, estado=None) == []


def test_no_se_toca_la_de_otra_persona(client):
    admin = usuarios.por_email("admin@test.cl")["id"]
    cid = capacitacion.crear({**{k: None for k in capacitacion.CAMPOS}, **DATOS, "usuario_id": admin}, admin, "pendiente")
    _investigador(client)
    assert client.delete(f"/mis-capacitaciones/{cid}", headers=HX).status_code == 404
    assert client.get(f"/mis-capacitaciones/{cid}/editar", headers=HX).status_code == 404
    assert get_db().q("SELECT COUNT(*) n FROM capacitacion")[0]["n"] == 1
