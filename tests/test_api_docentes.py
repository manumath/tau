"""API pública de los docentes (PLAN §76, etapa 2): quién sale, qué sale y qué no."""
from datetime import date, timedelta

from app.comun import estudiantes, modulos, usuarios, vinculos
from app.comun.db import get_db
from tests.conftest import PASS_TEMP


def _persona(email, nombres, apellidos, categoria="titular", desde="2020-01-01", hasta=None, activo=True):
    uid = usuarios.crear(email, nombres, apellidos, PASS_TEMP)["id"]
    if categoria:
        assert vinculos.agregar(uid, categoria, desde, hasta) == []
    if not activo:
        get_db().execute("UPDATE usuario SET activo = 0 WHERE id = ?", [uid])
    return uid


def _gestion(estado="activa", desplazamiento=20):
    hoy = date.today()
    return get_db().t.gestion_academica.insert(
        anio=hoy.year + desplazamiento, tipo="I", estado=estado,
        fecha_inicio=(hoy - timedelta(days=30)).isoformat(), fecha_fin=(hoy + timedelta(days=30)).isoformat())["id"]


def _dicta(uid, gid, paralelo="A", retirada=False):
    db = get_db()
    aid = db.q("SELECT id FROM asignatura ORDER BY sigla LIMIT 1")[0]["id"]
    oid = db.t.oferta.insert(gestion_id=gid, asignatura_id=aid, paralelo=paralelo,
                             retirada_en=date.today().isoformat() if retirada else None)["id"]
    db.t.oferta_docente.insert(oferta_id=oid, usuario_id=uid, rol="titular")


def _tesista(nombres, nivel, desde, hasta):
    db = get_db()
    ext = db.t.persona_externa.insert(nombres=nombres, apellidos="Tesista", email="no-publicar@test.cl")["id"]
    db.t.estudiante.insert(externo_id=ext, nivel=nivel, desde=desde, hasta=hasta, titulado=1)
    return ext


def _tesis(director, tesista, titulo, anio, estado="publicado", tipo=estudiantes.TIPO_TESIS,
           medio="Licenciatura en Matemática"):
    db = get_db()
    tipo = db.q("SELECT id FROM tipo_producto WHERE nombre = ?", [tipo])[0]["id"]
    pid = db.t.producto.insert(tipo_id=tipo, titulo=titulo, anio=anio, estado_publicacion=estado,
                               medio=medio, creado_por=director)["id"]
    db.t.producto_autor.insert(producto_id=pid, orden=1, externo_id=tesista)
    db.t.producto_autor.insert(producto_id=pid, orden=2, investigador_id=director)


def _tramite(tutor, tesista, titulo, estado="defendido"):
    get_db().t.tramite_grado.insert(externo_id=tesista, tipo="final", titulo=titulo, tutor_id=tutor, estado=estado,
                                    defensa_en="2025-11-20" if estado == "defendido" else None)


def _apagar(clave):
    for d in modulos.dependientes_activos(clave):
        _apagar(d.clave)
    assert modulos.cambiar(clave, False, None)[0] == []


def test_salen_solo_docentes_con_vinculo_vigente(client):
    ada = _persona("ada@test.cl", "Ada", "Lovelace")
    vencido = _persona("vencido@test.cl", "Viejo", "Contrato", "contratado", "2019-01-01", "2019-12-31")
    externo = _persona("externo@test.cl", "Ext", "Erno", "externo")
    inactivo = _persona("inactivo@test.cl", "In", "Activo", activo=False)
    sin_vinculo = _persona("sin@test.cl", "Sin", "Vinculo", categoria=None)
    r = client.get("/api/v1/docentes")
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == "*"
    ids = {d["id"] for d in r.json()}
    assert ada in ids and not {vencido, externo, inactivo, sin_vinculo} & ids
    d = next(d for d in r.json() if d["id"] == ada)
    assert set(d) == {"id", "nombres", "apellidos", "grado", "cargo", "perfil_investigador"}   # ni correo ni categoría
    for uid in (vencido, externo, inactivo, sin_vinculo, 999999):
        assert client.get(f"/api/v1/docentes/{uid}").status_code == 404


def test_ficha_con_grados_materias_y_tesis(client):
    ada = _persona("ada@test.cl", "Ada", "Lovelace")
    db = get_db()
    db.t.grado_academico.insert(usuario_id=ada, nivel="doctorado", titulo="Doctora en Matemática",
                                institucion="Universidad de Prueba", pais="Chile", anio=2015)
    gid = _gestion()
    _dicta(ada, gid)
    _dicta(ada, gid, "B", retirada=True)                       # retirada: no sale
    _dicta(ada, _gestion("planificacion", 21))                 # gestión en planificación: no sale (y no es la en curso)
    maria = _tesista("María", "maestria", 2022, 2024)
    _tesis(ada, maria, "Grupos de Lie", 2024, tipo=estudiantes.TIPO_TESIS_MAESTRIA, medio="Maestría en Matemática")
    _tesis(ada, maria, "Tesis en curso", 2026, estado="en_preparacion", tipo=estudiantes.TIPO_TESIS_MAESTRIA)
    juan = _tesista("Juan", "licenciatura", 2019, 2025)
    _tesis(ada, juan, "Grafos aleatorios", 2025)
    _tramite(ada, juan, "Trámite sin producto")              # la web lee solo los productos (PLAN §76, etapa 3)

    d = client.get(f"/api/v1/docentes/{ada}").json()
    assert d["grado"] == "Doctorado" and d["perfil_investigador"] is None and d["foto"] is None
    assert d["grados"] == [{"nivel": "Doctorado", "titulo": "Doctora en Matemática", "institucion": "Universidad de Prueba",
                            "pais": "Chile", "anio": 2015}]
    assert d["gestion"]["codigo"] == f"I-{date.today().year + 20}"
    assert [m["paralelo"] for m in d["materias"]] == ["A"] and d["materias"][0]["rol"] == "titular"
    assert d["tesis_dirigidas"] == [
        {"titulo": "Grafos aleatorios", "tesista": "Juan Tesista", "anio": 2025, "nivel": "Licenciatura",
         "programa": "Licenciatura en Matemática"},
        {"titulo": "Grupos de Lie", "tesista": "María Tesista", "anio": 2024, "nivel": "Maestría",
         "programa": "Maestría en Matemática"}]
    assert "no-publicar@test.cl" not in client.get(f"/api/v1/docentes/{ada}").text


def test_enlace_al_perfil_publico_solo_si_lo_activo(client):
    ada = _persona("ada@test.cl", "Ada", "Lovelace")
    assert client.get(f"/api/v1/docentes/{ada}").json()["perfil_investigador"] is None
    get_db().execute("UPDATE investigador SET perfil_publico = 1 WHERE usuario_id = ?", [ada])
    d = client.get(f"/api/v1/docentes/{ada}").json()
    assert d["perfil_investigador"].endswith(f"/api/v1/investigadores/{ada}")


def test_con_modulos_apagados(client):
    ada = _persona("ada@test.cl", "Ada", "Lovelace")
    _dicta(ada, _gestion())
    _tesis(ada, _tesista("Juan", "licenciatura", 2019, 2025), "Grafos aleatorios", 2025)
    _apagar("oferta")
    _apagar("investigacion")
    d = client.get(f"/api/v1/docentes/{ada}").json()
    assert d["gestion"] is None and d["materias"] == [] and d["tesis_dirigidas"] == []
    _apagar("planes")
    assert client.get("/api/v1/docentes").status_code == 404


def test_repositorio_de_trabajos_de_grado(client):
    """`/api/v1/trabajos-grado` (PLAN §76, etapa 8): todos los defendidos, con sus directores; nunca uno en curso."""
    ada = _persona("ada.repo@test.cl", "Ada", "Lovelace")
    get_db().execute("UPDATE investigador SET perfil_publico = 1 WHERE usuario_id = ?", [ada])
    externo = get_db().t.persona_externa.insert(nombres="Pablo", apellidos="Codirector")["id"]
    juan, maria = _tesista("Juan", "licenciatura", 2019, 2025), _tesista("María", "maestria", 2022, 2024)
    _tesis(ada, juan, "Grafos aleatorios", 2025)
    get_db().t.producto_autor.insert(producto_id=get_db().q("SELECT id FROM producto WHERE titulo = 'Grafos aleatorios'")[0]["id"],
                                     orden=3, externo_id=externo)
    _tesis(ada, maria, "Grupos de Lie", 2024, tipo=estudiantes.TIPO_TESIS_MAESTRIA, medio="Maestría en Matemática")
    _tesis(ada, juan, "En curso", 2026, estado="en_preparacion")
    todos = client.get("/api/v1/trabajos-grado").json()
    assert [(t["titulo"], t["nivel"], t["tesista"]) for t in todos] == [
        ("Grafos aleatorios", "Licenciatura", "Juan Tesista"), ("Grupos de Lie", "Maestría", "María Tesista")]
    assert todos[0]["directores"] == [
        {"nombres": "Ada", "apellidos": "Lovelace", "perfil_investigador": f"/api/v1/investigadores/{ada}"},
        {"nombres": "Pablo", "apellidos": "Codirector", "perfil_investigador": None}]
    assert [t["titulo"] for t in client.get("/api/v1/trabajos-grado?nivel=maestria").json()] == ["Grupos de Lie"]
    assert [t["titulo"] for t in client.get("/api/v1/trabajos-grado?anio=2025").json()] == ["Grafos aleatorios"]
    assert "no-publicar@test.cl" not in client.get("/api/v1/trabajos-grado").text
    _apagar("investigacion")
    assert client.get("/api/v1/trabajos-grado").status_code == 404


def test_calendario_academico(client):
    """`/api/v1/calendario` (PLAN §76, etapa 9): fechas de las gestiones; las que están en planificación, provisionales."""
    anio = date.today().year + 40
    db = get_db()
    for tipo, ini, fin, estado in (("I", f"{anio}-02-01", f"{anio}-06-30", "concluida"),
                                   ("II", f"{anio}-08-01", f"{anio}-12-31", "activa"),
                                   ("VER", f"{anio + 1}-01-02", f"{anio + 1}-01-31", "planificacion")):
        db.t.gestion_academica.insert(anio=anio, tipo=tipo, fecha_inicio=ini, fecha_fin=fin, estado=estado)
    r = client.get(f"/api/v1/calendario?anio={anio}")
    assert r.status_code == 200
    assert [(g["codigo"], g["estado"], g["provisional"]) for g in r.json()] == [
        (f"I-{anio}", "Concluida", False), (f"II-{anio}", "En curso", False), (f"VER-{anio}", "En planificación", True)]
    assert r.json()[2]["nombre"] == f"Curso de verano {anio} (enero de {anio + 1})"
    assert client.get("/api/v1/calendario").status_code == 200
    _apagar("oferta")
    assert client.get("/api/v1/calendario").status_code == 404


def test_quien_dicta_la_asignatura_en_la_gestion_en_curso(client):
    """`/api/v1/asignaturas/{sigla}` dice quién la dicta, por paralelo (PLAN §76, etapa 14): solo la gestión en curso y
    solo docentes con vínculo vigente (como `/api/v1/docentes`)."""
    planes = client.get("/api/v1/planes").json()
    assert planes, "la instancia de las pruebas trae planes publicados"
    ficha = client.get("/api/v1" + planes[0]["url"].split("/api/v1", 1)[1]).json()
    sigla = next(a["sigla"] for s in ficha["semestres"] for a in s["asignaturas"] if a["sigla"])
    db = get_db()
    aid = db.q("SELECT id FROM asignatura WHERE sigla = ?", [sigla])[0]["id"]
    assert client.get(f"/api/v1/asignaturas/{sigla}").json()["docentes"] == []        # sin gestión en curso
    ada = _persona("ada@test.cl", "Ada", "Lovelace")
    alan = _persona("alan@test.cl", "Alan", "Turing", categoria="contratado", hasta="2099-12-31")
    sin_vinculo = _persona("aux@test.cl", "Auxiliar", "Estudiante", categoria=None)
    gid = _gestion()

    def paralelo(p, *docentes, retirada=False):
        oid = db.t.oferta.insert(gestion_id=gid, asignatura_id=aid, paralelo=p,
                                 retirada_en=date.today().isoformat() if retirada else None)["id"]
        for uid, rol in docentes:
            db.t.oferta_docente.insert(oferta_id=oid, usuario_id=uid, rol=rol)

    paralelo("B", (alan, "titular"))
    paralelo("A", (sin_vinculo, "auxiliar"), (ada, "titular"))
    paralelo("C", (ada, "titular"), retirada=True)
    d = client.get(f"/api/v1/asignaturas/{sigla}").json()
    assert d["gestion"]["codigo"] == f"I-{date.today().year + 20}"
    assert [(x["paralelo"], x["apellidos"], x["rol"]) for x in d["docentes"]] == [
        ("A", "Lovelace", "titular"), ("B", "Turing", "titular")]
    assert d["docentes"][0]["url"].endswith(f"/api/v1/docentes/{ada}") and "Estudiante" not in str(d["docentes"])
    _apagar("oferta")
    d = client.get(f"/api/v1/asignaturas/{sigla}").json()
    assert d["gestion"] is None and d["docentes"] == []
