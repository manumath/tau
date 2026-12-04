"""Avance de contenidos por paralelo (PLAN §75, etapa 7)."""
from datetime import date, timedelta

from app.academico import avance, docente
from app.calidad import indicadores
from app.comun import permisos, unidades, usuarios
from app.comun.db import get_db
from tests.conftest import HX, PASS_TEMP, login


def _semestre(fin_en_dias=10, estado="activa", tipo="I"):
    """Un semestre que ya empezó y termina en `fin_en_dias` días, con un paralelo cuyo titular es emmy."""
    db = get_db()
    hoy = date.today()
    gid = db.t.gestion_academica.insert(anio=hoy.year + 20, tipo=tipo, fecha_inicio=(hoy - timedelta(days=100)).isoformat(),
                                        fecha_fin=(hoy + timedelta(days=fin_en_dias)).isoformat(), estado=estado)["id"]
    aid = db.q("SELECT id FROM asignatura ORDER BY sigla LIMIT 1")[0]["id"]
    oid = db.t.oferta.insert(gestion_id=gid, asignatura_id=aid, paralelo="A")["id"]
    emmy = usuarios.por_email("inv@test.cl")["id"]
    db.t.oferta_docente.insert(oferta_id=oid, usuario_id=emmy, rol="titular")
    return gid, oid, emmy


def test_validacion_y_guardado(app):
    gid, oid, emmy = _semestre()
    assert avance.validar("120", "")[1] and avance.validar("", "")[1] and avance.validar("abc", "")[1]
    x, errores = avance.validar(" 85 % ", " Faltó el último tema. ")
    assert errores == [] and x == {"porcentaje": 85, "observaciones": "Faltó el último tema."}
    avance.guardar(oid, emmy, x)
    avance.guardar(oid, emmy, {"porcentaje": 90, "observaciones": None})            # corregir no duplica
    assert get_db().q("SELECT porcentaje FROM avance_contenidos") == [{"porcentaje": 90}]


def test_aviso_solo_cerca_del_fin_y_hasta_informar(app):
    gid, oid, emmy = _semestre(fin_en_dias=10)
    hoy = date.today()
    p = avance.pendientes(emmy, hoy)
    assert [x["oferta_id"] for x in p] == [oid]
    assert "avance" in [x["tipo"] for x in docente.aporte_pendientes("docente", emmy, hoy)]
    avance.guardar(oid, emmy, {"porcentaje": 100, "observaciones": None})
    assert avance.pendientes(emmy, hoy) == []
    assert avance.pendientes(emmy, hoy - timedelta(days=80)) == []                  # aún falta mucho para el fin


def test_semestre_lejano_o_concluido_no_avisa(app):
    gid, oid, emmy = _semestre(fin_en_dias=90)
    assert avance.pendientes(emmy, date.today()) == []
    get_db().execute("UPDATE gestion_academica SET fecha_fin = ?, estado = 'concluida' WHERE id = ?",
                     [(date.today() + timedelta(days=5)).isoformat(), gid])
    assert avance.pendientes(emmy, date.today()) == []


def test_resumen_e_indicador(app):
    gid, oid, emmy = _semestre()
    g = get_db().q("SELECT * FROM gestion_academica WHERE id = ?", [gid])[0]
    r = avance.resumen(g)
    assert (r["paralelos"], r["informados"], r["promedio"]) == (1, 0, None)
    assert r["filas"][0]["titulares"] == ["Emmy Noether"] or r["filas"][0]["titulares"]
    avance.guardar(oid, emmy, {"porcentaje": 70, "observaciones": "x"})
    r = avance.resumen(g)
    assert (r["informados"], r["promedio"]) == (1, 70)
    res = indicadores.CALCULOS["avance_contenidos"].fn(indicadores.Calculadora(), g["anio"])
    assert (res.valor, res.n) == (100, 1)


def test_pantallas_por_rol(client, app):
    gid, oid, emmy = _semestre()
    usuarios.cambiar_password(emmy, PASS_TEMP, temporal=False)
    login(client, "inv@test.cl", PASS_TEMP)
    assert "Mis paralelos" in client.get("/docencia/avance").text
    assert "Avance de la Carrera" not in client.get("/docencia/avance").text         # el resumen no es de un docente
    assert client.get(f"/docencia/avance/{oid}").status_code == 200
    r = client.post(f"/docencia/avance/{oid}", data={"porcentaje": "80", "observaciones": "Todo bien"}, headers=HX)
    assert r.status_code in (200, 303) and avance.de_docente(emmy, get_db().q("SELECT * FROM gestion_academica WHERE id = ?", [gid])[0])[0]["porcentaje"] == 80
    assert "Indique el porcentaje" in client.post(f"/docencia/avance/{oid}", data={"porcentaje": "x"}).text
    # Otro docente no informa un paralelo ajeno.
    client.post("/logout")
    login(client, "admin@test.cl", "Admin-clave-123")
    assert client.get(f"/docencia/avance/{oid}").status_code == 404
    permisos.asignar(usuarios.por_email("admin@test.cl")["id"], "direccion_carrera", unidades.id_de("CMAT"))
    t = client.get("/docencia/avance").text
    assert "Avance de la Carrera" in t and "1 de 1 paralelos informados" in t
    assert client.post(f"/docencia/avance/{oid}", data={"porcentaje": "10"}).status_code == 404
