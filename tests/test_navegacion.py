"""Menú lateral, barra superior y pestañas del teléfono (PLAN.md §53)."""
import re

from app import navegacion
from app.comun import permisos, unidades, usuarios
from tests.conftest import PASS_TEMP, login
from tests.test_portal_estudiante import estudiantes_cargados, sofia  # noqa: F401


def _auth(email):
    u = usuarios.con_perfil(usuarios.por_email(email)["id"])
    u["roles"] = permisos.roles_vigentes(u["id"])
    return u


def _grupos(auth):
    return {t: [i["clave"] for i in items] for t, items in navegacion.menu(auth)}


def test_cada_rol_ve_sus_grupos(app):
    emmy = _grupos(_auth("inv@test.cl"))
    # «Mis pendientes» y «Mi calendario» son de toda la persona y van bajo «Inicio», una sola vez (PLAN §73).
    assert emmy[None] == ["inicio", "pendientes", "calendario"]
    assert emmy["Investigación"] == ["actividades", "productos", "proyectos", "investigadores", "inv-acceso", "inv-fondos",
                                     "inv-colaboraciones", "mis-capacitaciones"]
    assert "Administración" not in emmy and "Estudiantes" not in emmy        # ni cuentas ni seguimiento estudiantil
    admin = _grupos(_auth("admin@test.cl"))   # Administración del sistema y Dirección del Instituto
    assert admin["Administración"] == ["usuarios", "auditoria", "piloto", "modulos", "unidades", "revistas", "lineas", "catalogos", "ia"]  # ia: PLAN §59; piloto: §72; modulos: §73
    assert "propuestas" in admin["Investigación"] and "calidad" in admin["Calidad"]
    assert "actividades" not in admin["Investigación"]                        # no es investigadora
    permisos.asignar(usuarios.por_email("inv@test.cl")["id"], "direccion_carrera", unidades.id_de("CMAT"))
    assert "cohortes" in _grupos(_auth("inv@test.cl"))["Estudiantes"]         # ve el seguimiento estudiantil
    # «Gestiones» solo para quien las prepara (PLAN.md §54): para los demás era una lista de fechas.
    assert "gestiones" not in emmy.get("Docencia", []) and "gestiones" not in admin["Docencia"]
    assert "gestiones" in _grupos(_auth("inv@test.cl"))["Docencia"]


def test_pestanas_del_telefono(app):
    assert [i["clave"] for i in navegacion.movil(_auth("inv@test.cl"))] == ["inicio", "productos", "proyectos",
                                                                            "investigadores"]
    assert all(i["insignia"] is None for i in navegacion.movil(_auth("inv@test.cl")))  # sus ids van en el lateral


def test_pagina_con_menu_unico(client):
    uid = usuarios.por_email("inv@test.cl")["id"]
    usuarios.cambiar_password(uid, PASS_TEMP, temporal=False)
    login(client, "inv@test.cl", PASS_TEMP)
    r = client.get("/productos").text
    for id_ in ("menu-lateral", "campana-avisos", "badge-pendientes", "busqueda-global"):
        assert len(re.findall(rf'id="{id_}"', r)) == 1, id_                  # una sola vez: sin ids repetidos
    assert 'aria-label="Menú principal"' in r and 'aria-label="Secciones principales"' in r
    assert 'data-accion="plegar-lateral"' in r and 'data-accion="abrir-menu"' in r
    assert "<span>Más</span>" in r                                              # la barra del teléfono termina en «Más»
    assert "js/disposicion-inicial.js" in r                                     # el plegado, antes de pintar
    assert 'data-grupo="investigacion"' in r and 'data-accion="plegar-grupo"' in r  # grupos plegables (§54)
    assert "img/marca/isotipo.svg" in r and "img/marca/isotipo-blanco.svg" in r  # marca de la Carrera (§55)
    r = client.get("/perfil").text                                              # cada «Falta» lleva a su sección
    assert 'href="#seccion-identificadores"' in r and 'id="seccion-identificadores"' in r
    assert re.search(r'class="[^"]*\blateral\b[^"]*no-imprimir', r)              # el menú no sale en los PDF


def test_cuenta_de_estudiante(sofia):  # noqa: F811
    r = sofia.get("/estudiante").text
    # Su seguimiento, sus avisos y los servicios (PLAN §58 y §67), en el menú lateral (agrupado) y en la barra del teléfono
    # (cuatro secciones y «Más»).
    lateral = ["/estudiante", "/estudiante/calendario", "/avisos",
               # Mi carrera, Participar y Ayuda (PLAN §78)
               "/estudiante/plan", "/estudiante/evaluacion", "/estudiante/biblioteca", "/estudiante/temas", "/estudiante/grado",
               "/estudiante/comunicados", "/estudiante/auxiliaturas", "/estudiante/oportunidades", "/estudiante/encuestas",
               "/estudiante/tutoria", "/estudiante/apoyo", "/estudiante/orientacion", "/estudiante/buzon"]
    movil = ["/estudiante", "/estudiante/plan", "/estudiante/calendario", "/estudiante/oportunidades"]
    assert re.findall(r'href="([^"]+)"[^>]*data-nav', r) == lateral + movil
    assert 'id="busqueda-global"' not in r and "<span>Más</span>" in r   # sin búsqueda, con «Más»


def test_menu_largo_empieza_plegado(client):
    """PLAN §78: con muchos enlaces solo se ve abierto el grupo de la página actual, y ya viene así del servidor."""
    uid = usuarios.por_email("inv@test.cl")["id"]
    usuarios.cambiar_password(uid, PASS_TEMP, temporal=False)
    login(client, "inv@test.cl", PASS_TEMP)
    grupos = lambda r: dict(re.findall(r'data-grupo="([\w-]+)" class="([^"]*menu-grupo[^"]*)"', r))  # noqa: E731
    en_inicio, en_productos = grupos(client.get("/").text), client.get("/productos").text
    assert en_inicio and all("plegado" in c and "actual" not in c for c in en_inicio.values())
    abiertos = [g for g, c in grupos(en_productos).items() if "actual" in c]
    assert abiertos == ["investigacion"]
    actual = re.findall(r'<a [^>]*aria-current="page"[^>]*>', en_productos.split('id="menu-lateral"')[1].split("</nav>")[0])
    assert len(actual) == 1 and 'href="/productos"' in actual[0]


def test_menu_corto_se_ve_entero(app, monkeypatch):
    from fasthtml.common import to_xml

    from app.comun.componentes import layout
    from app.comun.menu import item
    monkeypatch.setattr(layout, "MENU", lambda u: [("Docencia", [item("x", "X", "/x", "clock")])])
    r = to_xml(layout.menu_lateral({"ruta": "/"}))
    assert "plegado" not in r and 'aria-expanded="true"' in r


def test_cada_grupo_tiene_icono_y_estilos(app):
    """Un grupo nuevo del menú necesita su ícono y su regla en estilos/entrada.css: sin ella no se recuerda abierto."""
    from app.comun import config
    from app.comun.componentes.layout import _clave_grupo
    from app.comun.menu import ICONOS_GRUPO
    css = (config.RAIZ / "estilos" / "entrada.css").read_text(encoding="utf-8")
    for g in {*navegacion.GRUPOS, *navegacion.GRUPOS_ESTUDIANTE} - {None}:
        assert g in ICONOS_GRUPO and css.count(f'~="{_clave_grupo(g)}"') == 2, g


def test_la_busqueda_lleva_a_las_secciones(app):
    inv = _auth("inv@test.cl")
    assert navegacion.secciones("PRODUCT", inv, 4)[0] == {"texto": "Productos", "href": "/productos", "detalle": "Investigación"}
    assert {"/productos", "/proyectos"} <= {x["href"] for x in navegacion.secciones("investigacion", inv, 30)}   # sin tilde, y por grupo
    assert navegacion.secciones("auditoría", inv, 4) == []                          # solo lo que la persona ve en su menú
    assert navegacion.secciones("auditoria", _auth("admin@test.cl"), 4)[0]["href"] == "/admin/auditoria"
