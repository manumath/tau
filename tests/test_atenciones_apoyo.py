"""Atenciones de apoyo ligadas al caso, con la privacidad de la tutoría (PLAN §75, etapa 12)."""
from datetime import date

from app.calidad import indicadores
from app.comun import permisos, unidades, usuarios
from app.comun.db import get_db
from app.estudiantil import apoyo
from tests.conftest import login
from tests.test_portal_estudiante import _externo, estudiantes_cargados, sofia  # noqa: F401


def _dir():
    d = usuarios.por_email("admin@test.cl")
    permisos.asignar(d["id"], "direccion_carrera", unidades.id_de("CMAT"))
    return usuarios.por_id(d["id"])


def _caso(d):
    cid, e = apoyo.abrir(_externo("1111111"), "academico", "Necesita reforzar Cálculo I desde el inicio.", d, "direccion")
    assert e == []
    return cid


def test_registrar_validar_y_eliminar(sofia):
    d = _dir()
    cid = _caso(d)
    hoy = date.today().isoformat()
    assert apoyo.registrar_atencion(cid, {"tipo": "x", "fecha": hoy}, d)
    assert apoyo.registrar_atencion(cid, {"tipo": "auxiliar", "fecha": "2099-01-01"}, d)
    assert apoyo.registrar_atencion(cid, {"tipo": "auxiliar", "fecha": hoy, "minutos": "9000"}, d)
    otro = usuarios.crear("otro@test.cl", "Otro", "Docente", "Temp-clave-123")
    assert apoyo.registrar_atencion(cid, {"tipo": "auxiliar", "fecha": hoy}, {**otro, "roles": []})[0].startswith("No puede")
    assert apoyo.registrar_atencion(cid, {"tipo": "auxiliar", "fecha": hoy, "minutos": "45", "atendido_por": "Aux. Pérez",
                                          "resumen": "Repasó límites."}, d) == []
    [a] = apoyo.atenciones(cid)
    assert (a["tipo"], a["minutos"], a["resumen"]) == ("auxiliar", 45, "Repasó límites.")
    assert apoyo.atenciones(cid, con_resumen=False)[0]["resumen"] is None           # el estudiante no ve el resumen
    assert apoyo.con_atencion(date.today().year) == (1, 1)
    r = indicadores.CALCULOS["casos_con_atencion"].fn(indicadores.Calculadora(), date.today().year)
    assert (r.valor, r.n) == (100.0, 1)
    assert apoyo.eliminar_atencion(a["id"], {**otro, "roles": []}) != []
    assert apoyo.eliminar_atencion(a["id"], d) == [] and apoyo.atenciones(cid) == []
    apoyo.cambiar_estado(cid, "cerrado", d)
    assert apoyo.registrar_atencion(cid, {"tipo": "auxiliar", "fecha": hoy}, d) == ["Ese caso está cerrado."]


def test_pantallas_y_privacidad(client, sofia):
    d = _dir()
    cid = _caso(d)
    client.post("/logout")
    login(client, "admin@test.cl", "Admin-clave-123")
    r = client.post(f"/apoyo/{cid}/atencion", data={"tipo": "curso_temporada", "fecha": date.today().isoformat(),
                                                    "atendido_por": "Instructor", "resumen": "Detalle muy privado"})
    assert r.status_code in (200, 303)
    assert "Detalle muy privado" in client.get(f"/apoyo/{cid}").text
    assert get_db().q("SELECT COUNT(*) n FROM auditoria WHERE accion = 'registrar_atencion_apoyo'")[0]["n"] == 1
    client.post("/logout")
    from tests.test_portal_estudiante import _ingresar
    _ingresar(client, "sofia@correo.bo", __import__("app.comun.correo", fromlist=["ENVIADOS"]).ENVIADOS)
    t = client.get("/estudiante/apoyo").text
    assert "Curso de Temporada" in t and "Detalle muy privado" not in t               # ve el tipo, no el resumen
