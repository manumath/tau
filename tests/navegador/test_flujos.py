"""Flujos críticos en un navegador real (fase 1, paso 1.5). Ejecutar con: pytest --navegador

Cubren lo que las pruebas con TestClient no ven: htmx, modales, confirmaciones, JavaScript de
Franken UI y KaTeX, la política de seguridad de contenido y las descargas.
"""
import re
from datetime import date

import openpyxl
from playwright.sync_api import expect

from tests.navegador.conftest import confirmar, entrar
from tests.navegador.preparar import CLAVE, INVESTIGADORA


def test_ingreso_y_salida(page):
    page.goto("/productos")  # sin sesión, lleva al ingreso
    page.wait_for_url("**/login**")
    page.fill("#email", INVESTIGADORA)
    page.fill("#password", CLAVE + "x")
    page.click("button:has-text('Ingresar')")
    expect(page.get_by_text("Correo o contraseña incorrectos.")).to_be_visible()
    page.fill("#password", CLAVE)
    page.click("button:has-text('Ingresar')")
    page.wait_for_url("**/")
    expect(page.get_by_role("banner").get_by_role("button", name="Emmy")).to_be_visible()
    page.get_by_role("banner").get_by_role("button", name="Emmy").click()
    page.get_by_role("button", name="Salir").click()
    page.wait_for_url("**/login**")
    page.goto("/productos")
    page.wait_for_url("**/login**")


def test_registrar_producto(page):
    entrar(page, "investigadora")
    page.goto("/productos")
    page.get_by_role("button", name="Nuevo producto").click()
    modal = page.locator("#modal")
    modal.locator("select[name=tipo_id]").select_option(label="Preprint")
    modal.locator("input[name=titulo]").fill("Anillos noetherianos y autómatas finitos")
    modal.get_by_role("button", name="Guardar").click()
    expect(modal.locator("form")).to_have_count(0)  # el modal se cierra al guardar
    lista = page.locator("#lista-productos")
    expect(lista).to_contain_text("Anillos noetherianos y autómatas finitos")
    lista.get_by_role("link", name="Anillos noetherianos y autómatas finitos").click()
    expect(page.locator("main")).to_contain_text("Preprint")


def proponer(page, nombre: str) -> str:
    """La investigadora crea y envía una propuesta institucional completa. → URL de la propuesta."""
    page.goto("/proyectos")
    page.get_by_role("button", name="Proponer proyecto institucional").click()
    page.locator("#modal").get_by_label("Investigación").check()
    page.locator("#modal input[name=nombre]").fill(nombre)
    page.locator("#modal").get_by_role("button", name="Crear borrador").click()
    page.wait_for_url("**/propuestas/*")
    editor = page.locator("#editor-propuesta")
    # Incompleta: no se envía y dice qué falta.
    page.get_by_role("button", name="Enviar propuesta").click()
    confirmar(page)
    expect(editor).to_contain_text("Antes de enviar, complete")
    editor.get_by_label("Sistemas Dinámicos").check()
    editor.locator("textarea[name=descripcion]").fill("Dinámica simbólica de autómatas celulares.")
    editor.locator("textarea[name=objetivo_general]").fill("Clasificar autómatas por su dinámica.")
    editor.locator("input[name=objetivo]").fill("Estudiar la entropía topológica.")
    editor.get_by_role("button", name="Agregar objetivo").click()
    editor.locator("input[name=objetivo]").nth(1).fill("Formar a un tesista.")
    editor.locator("textarea[name=metodologia]").fill("Métodos de dinámica simbólica: $h_{top}(\\sigma)$.")
    editor.locator("textarea[name=resultados_esperados]").fill("Un artículo y una tesis.")
    editor.locator("select[name=act_mes]").select_option(index=1)
    editor.locator("input[name=act_desc]").fill("Seminario de lanzamiento.")
    editor.locator("textarea[name=bibliografia]").fill("Lind, D. y Marcus, B. (1995).")
    page.get_by_role("button", name="Enviar propuesta").click()
    confirmar(page)
    expect(page.locator("main")).to_contain_text("Enviada")
    return page.url


def test_proponer_proyecto_institucional(page):
    entrar(page, "investigadora")
    proponer(page, "Dinámica de autómatas celulares")
    main = page.locator("main")
    expect(main).to_contain_text("Sistemas Dinámicos")
    expect(main).to_contain_text("Formar a un tesista.")
    expect(main.locator(".katex").first).to_be_visible()  # la fórmula de la metodología se renderiza


def test_decidir_propuesta(page):
    entrar(page, "investigadora")
    url = proponer(page, "Sistemas dinámicos en redes")
    page.context.clear_cookies()
    entrar(page, "admin")
    page.goto("/admin/propuestas")
    page.get_by_role("link", name="Sistemas dinámicos en redes").click()
    panel = page.locator("#panel-decision")
    panel.get_by_label("Aceptar con condiciones").check()
    panel.get_by_role("button", name="Registrar decisión").click()
    expect(panel).to_contain_text("Indique las condiciones")  # sin condiciones no se registra
    panel.get_by_label("Aceptar", exact=True).check()
    panel.get_by_role("button", name="Registrar decisión").click()
    expect(page.locator("main")).to_contain_text("Aceptada")
    assert page.url.endswith(url.rsplit("/", 1)[1])


def test_informe_de_idi(page, tmp_path):
    entrar(page, "admin")
    page.goto("/informes/investigacion")
    expect(page.locator("main h1, main h2").first).to_contain_text("Informe de I+D+i")
    with page.expect_download() as descarga:
        page.locator("main").get_by_role("link", name="XLSX").click()
    archivo = tmp_path / descarga.value.suggested_filename
    descarga.value.save_as(archivo)
    assert archivo.name.startswith("informe-idi-") and archivo.suffix == ".xlsx"
    hojas = openpyxl.load_workbook(archivo).sheetnames
    assert len(hojas) > 3, hojas


def test_cambiar_tema(page):
    """Claro, oscuro o el del sistema, desde el menú del usuario; la elección se mantiene al recargar."""
    entrar(page, "investigadora")
    html = page.locator("html")
    menu = page.get_by_role("banner").get_by_role("button", name="Emmy")
    menu.click()
    page.get_by_role("button", name="Oscuro").click()
    expect(html).to_have_class(re.compile(r"\bdark\b"))
    page.reload()
    expect(html).to_have_class(re.compile(r"\bdark\b"))
    menu.click()
    expect(page.get_by_role("button", name="Oscuro")).to_have_attribute("aria-pressed", "true")
    page.get_by_role("button", name="Claro").click()
    expect(html).not_to_have_class(re.compile(r"\bdark\b"))
    page.get_by_role("button", name="Sistema").click()
    assert page.evaluate("JSON.parse(localStorage.getItem('__FRANKEN__') || '{}').mode") is None


def test_tabla_ordena_filtra_y_descarga(page):
    """Componente de tablas (static/js/tablas.js): orden y CSV en Usuarios; filtro en la memoria."""
    entrar(page, "admin")
    page.goto("/admin/usuarios")
    tabla = page.locator("table[data-tabla='usuarios']")
    filas = tabla.locator("tbody tr")
    assert filas.count() >= 2
    encabezado = tabla.locator("th", has_text="Nombre")
    encabezado.click()
    encabezado.click()
    expect(encabezado).to_have_attribute("aria-sort", "descending")
    nombres = [t.split("\n")[0].strip() for t in filas.locator("td:first-child").all_inner_texts()]
    assert nombres == sorted(nombres, reverse=True, key=str.lower)
    with page.expect_download() as descarga:
        page.get_by_role("button", name="Descargar CSV").click()
    lineas = open(descarga.value.path(), encoding="utf-8-sig").read().splitlines()
    assert lineas[0].startswith("Nombre,Correo") and len(lineas) == filas.count() + 1
    page.goto("/informes/memoria")
    filtro = page.locator("input[aria-label='Filtrar la tabla']").first
    filtro.fill("zzz-nadie")
    expect(page.get_by_text(re.compile(r"^0 de \d+ filas?$")).first).to_be_visible()


def test_campana_de_avisos(page):
    """La campana se carga aparte y abre su menú con el enlace a todos los avisos."""
    entrar(page, "investigadora")
    campana = page.locator("#campana-avisos button").first
    expect(campana).to_be_visible()
    campana.click()
    expect(page.get_by_role("link", name="Ver todos los avisos y elegir cómo recibirlos")).to_be_visible()
    page.get_by_role("link", name="Ver todos los avisos y elegir cómo recibirlos").click()
    page.wait_for_url("**/avisos")
    expect(page.get_by_text("Cómo recibir los avisos")).to_be_visible()


def test_acciones_sin_codigo_en_linea(page):
    """Lo que antes era JavaScript en el HTML (CSP estricta): modal, filas, avisos y selectores."""
    entrar(page, "investigadora")
    page.goto("/actividades")
    modal = page.locator("#modal")
    abrir = lambda: page.get_by_role("button", name="Nueva actividad").click()  # noqa: E731
    abrir()
    expect(modal.locator("form")).to_have_count(1)
    page.keyboard.press("Escape")                                   # Escape lo cierra
    expect(modal.locator("form")).to_have_count(0)
    abrir()
    modal.get_by_role("dialog").get_by_text("Nueva actividad").click()   # un clic dentro no lo cierra
    expect(modal.locator("form")).to_have_count(1)
    modal.locator("[data-fondo-modal]").click(position={"x": 5, "y": 5})  # un clic fuera, sí
    expect(modal.locator("form")).to_have_count(0)
    abrir()
    modal.get_by_role("button", name="Cancelar").click()
    expect(modal.locator("form")).to_have_count(0)

    # Filas repetibles de una propuesta: «Quitar» la elimina; el aviso de la creación aparece y se va.
    page.goto("/proyectos")
    page.get_by_role("button", name="Proponer proyecto institucional").click()
    page.locator("#modal").get_by_label("Investigación").check()
    page.locator("#modal input[name=nombre]").fill("Prueba de filas")
    page.locator("#modal").get_by_role("button", name="Crear borrador").click()
    page.wait_for_url("**/propuestas/*")
    aviso = page.locator("#fh-toast-container .fh-toast")
    expect(aviso).to_contain_text("Borrador creado")
    expect(aviso).to_have_count(0, timeout=8000)                    # se retira solo
    editor = page.locator("#editor-propuesta")
    editor.get_by_role("button", name="Agregar objetivo").click()
    expect(editor.locator("input[name=objetivo]")).to_have_count(2)
    editor.get_by_role("button", name="Quitar objetivo").first.click()
    expect(editor.locator("input[name=objetivo]")).to_have_count(1)


def test_selector_de_periodo_de_la_memoria(page):
    entrar(page, "admin")
    # Un selector que navega (data-navegar): el periodo de la bandeja de propuestas.
    page.goto("/admin/propuestas")
    opciones = page.locator("select[aria-label=Periodo] option")
    otro = opciones.nth(opciones.count() - 1).get_attribute("value")
    page.locator("select[aria-label=Periodo]").select_option(otro)
    page.wait_for_url(f"**/admin/propuestas?periodo={otro}")
    page.goto("/informes/memoria")
    page.locator("select[name=modo]").select_option("periodo")
    expect(page.locator("[data-modo=periodo]")).to_be_visible()
    expect(page.locator("[data-modo=anio]")).to_be_hidden()


def test_clasificacion_msc_del_producto(page):
    """Selector MSC2020 (PLAN.md §45): buscar, agregar, reordenar (el primero es el principal) y filtrar."""
    entrar(page, "investigadora")
    page.goto("/productos")
    page.get_by_role("button", name="Nuevo producto").click()
    modal = page.locator("#modal")
    modal.locator("select[name=tipo_id]").select_option(label="Preprint")
    modal.locator("input[name=titulo]").fill("Funciones zeta de anillos")
    lista = modal.locator("#lista-msc")
    buscar = modal.locator("#buscar-msc")
    for texto, codigo in (("13E05", "13E05"), ("11M06", "11M06")):
        buscar.click()
        buscar.fill(texto)
        modal.locator("#resultados-msc button", has_text=codigo).first.click()
        expect(lista.locator(f"input[value='{codigo}']")).to_have_count(1)
        expect(buscar).to_have_value("")                       # el buscador se limpia tras agregar
    buscar.fill("13E")                                         # no ofrece los ya elegidos
    expect(modal.locator("#resultados-msc button", has_text="13E10")).to_have_count(1)
    expect(modal.locator("#resultados-msc button", has_text="13E05")).to_have_count(0)
    buscar.fill("")
    filas = lista.locator("li")
    principal = lista.get_by_text("Principal")
    expect(filas.first).to_contain_text("13E05")
    expect(principal.first).to_be_visible()
    expect(filas.nth(1).get_by_text("Principal")).to_be_hidden()
    filas.nth(1).get_by_role("button", name="Subir 11M06").click()     # 11M06 pasa a ser el principal
    expect(filas.first).to_contain_text("11M06")
    expect(filas.first.get_by_text("Principal")).to_be_visible()
    modal.get_by_role("button", name="Guardar").click()
    expect(modal.locator("form")).to_have_count(0)
    page.reload()                                                  # el filtro ofrece las áreas al cargar
    page.get_by_text("Más filtros").click()                        # área y casillas, plegadas (PLAN.md §54)
    page.locator("select[name=area]").select_option("11")
    expect(page.locator("#lista-productos")).to_contain_text("Funciones zeta de anillos")
    page.get_by_role("link", name="Funciones zeta de anillos").click()
    expect(page.locator("main")).to_contain_text("Clasificación MSC2020")


def test_enlazar_preprint_con_su_version_publicada(page):
    """PLAN.md §46: desde la ficha del preprint se elige la versión publicada; la ficha se actualiza."""
    entrar(page, "investigadora")
    page.goto("/productos")
    modal = page.locator("#modal")
    for tipo, titulo in (("Preprint", "Cuerpos de clases y reciprocidad"),
                         ("Artículo en revista", "Cuerpos de clases y reciprocidad.")):
        page.get_by_role("button", name="Nuevo producto").click()
        modal.locator("select[name=tipo_id]").select_option(label=tipo)
        modal.locator("input[name=titulo]").fill(titulo)
        modal.get_by_role("button", name="Guardar").click()
        expect(modal.locator("form")).to_have_count(0)
    page.locator("#lista-productos").get_by_role("link", name="Cuerpos de clases y reciprocidad", exact=True).click()
    page.get_by_role("button", name="Enlazar con su versión publicada").click()
    expect(modal.get_by_text("Versión publicada del preprint")).to_be_visible()
    modal.get_by_role("button", name="Enlazar").click()
    expect(modal.locator("form")).to_have_count(0)
    ficha = page.locator("#ficha-producto")
    expect(ficha.get_by_role("link", name="Cuerpos de clases y reciprocidad.")).to_be_visible()
    ficha.get_by_role("button", name="Desenlazar").click()
    expect(ficha.get_by_role("button", name="Enlazar con su versión publicada")).to_be_visible()


def test_cargar_mas_y_fila_de_autor_en_el_telefono(page):
    """Listas largas de 50 en 50 (htmx reemplaza el botón por los siguientes) y la fila de un autor en
    pantalla de teléfono: el selector de filiación baja a su línea sin tapar el nombre."""
    entrar(page, "prolifico")
    page.goto("/productos")
    filas = page.locator("#lista-productos [id^=producto-]")
    expect(filas).to_have_count(50)
    page.get_by_role("button", name="Cargar 5 más").click()
    expect(filas).to_have_count(55)
    expect(page.get_by_role("button", name=re.compile("Cargar"))).to_have_count(0)
    page.set_viewport_size({"width": 375, "height": 812})
    page.get_by_role("button", name="Nuevo producto").click()
    fila = page.locator("#lista-autor li").first
    nombre, selector = fila.get_by_text("Alan Turing"), fila.locator("select[name=filiacion]")
    expect(selector).to_be_visible()
    assert selector.bounding_box()["y"] >= nombre.bounding_box()["y"] + nombre.bounding_box()["height"]


def test_accesibilidad_del_modal_errores_y_envio(page):
    """Paso 2 de la valoración de usabilidad (PLAN.md §48): saltar al contenido, foco del modal (entra en el
    primer campo, no sale con Tab, vuelve a quien lo abrió), foco en el resumen de errores y el botón de
    guardar deshabilitado mientras se envía."""
    entrar(page, "investigadora")
    page.goto("/actividades")
    page.keyboard.press("Tab")
    saltar = page.get_by_role("link", name="Saltar al contenido")
    expect(saltar).to_be_focused()
    expect(saltar).to_be_visible()
    page.keyboard.press("Enter")
    expect(page.locator("main#contenido")).to_be_focused()

    abrir = page.get_by_role("button", name="Nueva actividad")
    abrir.click()
    dialogo = page.get_by_role("dialog", name="Nueva actividad")
    expect(dialogo).to_be_visible()                                  # aria-labelledby: el título lo nombra
    expect(dialogo.locator("select[name=tipo_id]")).to_be_focused()  # el primer campo
    for _ in range(40):
        page.keyboard.press("Tab")
    expect(dialogo.locator(":focus")).to_have_count(1)               # el foco no sale del modal
    page.keyboard.press("Escape")
    expect(abrir).to_be_focused()                                    # vuelve a quien lo abrió

    abrir.click()
    dialogo.locator("input[name=titulo]").fill("Seminario de prueba")
    dialogo.locator("input[name=fecha_inicio]").fill("2026-03-10")
    dialogo.locator("input[name=fecha_fin]").fill("2026-03-01")   # error que solo detecta el servidor
    dialogo.get_by_role("button", name="Guardar").click()
    expect(page.locator("[data-resumen-errores]")).to_be_focused()
    dialogo.locator("input[name=fecha_fin]").fill("2026-03-11")
    # Mientras la petición está en curso, «Guardar» queda deshabilitado (se retiene la respuesta).
    pendientes = []
    page.route(re.compile(r".*/actividades$"), lambda route: pendientes.append(route)
               if route.request.method == "POST" else route.continue_())
    guardar = dialogo.get_by_role("button", name="Guardar")
    guardar.click()
    expect(guardar).to_be_disabled()
    assert len(pendientes) == 1
    pendientes[0].continue_()
    expect(page.locator("#modal form")).to_have_count(0)
    expect(abrir).to_be_focused()                                    # el servidor cerró el modal al guardar


def test_confirmacion_busqueda_y_deshacer(page):
    """Paso 4 (PLAN.md §48): diálogo de confirmación propio, búsqueda global y «Deshacer»."""
    entrar(page, "investigadora")
    page.goto("/productos")
    page.get_by_role("button", name="Nuevo producto").click()
    modal = page.locator("#modal")
    modal.locator("select[name=tipo_id]").select_option(label="Preprint")
    modal.locator("input[name=titulo]").fill("Teoría de invariantes")
    modal.get_by_role("button", name="Guardar").click()
    expect(modal.locator("form")).to_have_count(0)
    # Eliminar pregunta en el diálogo propio: botón «Eliminar» en rojo, el foco en «Cancelar».
    page.get_by_role("button", name="Eliminar Teoría de invariantes").click()
    dialogo = page.locator("dialog.confirmacion")
    expect(dialogo).to_contain_text("¿Eliminar «Teoría de invariantes»?")
    expect(dialogo.get_by_role("button", name="Cancelar")).to_be_focused()
    expect(dialogo.get_by_role("button", name="Eliminar")).to_have_class(re.compile("uk-btn-destructive"))
    page.keyboard.press("Escape")                                        # cancela
    expect(dialogo).to_have_count(0)
    expect(page.locator("#lista-productos")).to_contain_text("Teoría de invariantes")

    # Búsqueda global: «/» lleva al campo; las sugerencias aparecen y Escape las cierra.
    page.get_by_role("heading", name="Mis productos").click()           # fuera de cualquier campo
    page.keyboard.press("/")
    campo = page.locator("#busqueda-global")
    expect(campo).to_be_focused()
    campo.fill("invariantes")
    sugerencias = page.locator("#sugerencias-busqueda")
    expect(sugerencias.get_by_role("link", name=re.compile("Teoría de invariantes"))).to_be_visible()
    campo.press("Escape")
    expect(sugerencias.locator("a")).to_have_count(0)
    campo.fill("invariantes")
    campo.press("Enter")                                                 # Enter abre todos los resultados
    page.wait_for_url("**/buscar?q=invariantes")
    expect(page.locator("main")).to_contain_text("Productos (1)")

    # Ahora sí, eliminar (confirmando en el diálogo).
    page.goto("/productos")
    page.get_by_role("button", name="Eliminar Teoría de invariantes").click()
    confirmar(page, "Eliminar")
    expect(page.locator("#lista-productos")).not_to_contain_text("Teoría de invariantes")

    # «Deshacer»: desactivar un tipo no pregunta; el aviso permite revertirlo.
    page.context.clear_cookies()
    entrar(page, "admin")
    page.goto("/admin/catalogos")
    fila = page.locator("#catalogo-actividades li", has_text="Escuela")
    fila.get_by_role("button", name="Desactivar (deja de ofrecerse)").click()
    aviso = page.locator("#fh-toast-container .fh-toast", has_text="«Escuela» desactivado")
    expect(page.locator("#catalogo-actividades li", has_text="Escuela")).to_contain_text("Inactivo")
    aviso.get_by_role("button", name="Deshacer").click()
    expect(page.locator("#catalogo-actividades li", has_text="Escuela")).not_to_contain_text("Inactivo")


def test_menu_lateral_y_telefono(page):
    """PLAN.md §53: el menú lateral marca la página actual y se pliega (se recuerda al recargar); en el teléfono,
    «Más» lo abre como panel y Escape lo cierra."""
    entrar(page, "investigadora")
    page.goto("/productos")
    lateral = page.get_by_role("navigation", name="Menú principal")
    expect(lateral.get_by_role("link", name="Productos")).to_have_attribute("aria-current", "page")
    expect(lateral.get_by_role("link", name="Inicio")).not_to_have_attribute("aria-current", "page")
    page.get_by_role("button", name="Plegar o desplegar el menú").click()
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-lateral", "plegado")
    page.get_by_role("button", name="Plegar o desplegar el menú").click()          # se deja como estaba
    expect(page.locator("html")).not_to_have_attribute("data-lateral", "plegado")
    page.set_viewport_size({"width": 375, "height": 812})
    abajo = page.get_by_role("navigation", name="Secciones principales")
    expect(abajo.get_by_role("link", name="Productos")).to_have_attribute("aria-current", "page")
    expect(lateral).not_to_be_in_viewport()
    abajo.get_by_role("button", name="Más").click()
    expect(lateral).to_be_in_viewport()
    expect(lateral.get_by_role("link", name="Inicio")).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator("html")).not_to_have_class(re.compile(r"\bmenu-abierto\b"))


def test_grupos_del_menu_plegables(page):
    """PLAN.md §54: un grupo del menú se pliega con su encabezado y se recuerda; el de la página actual se ve
    igual, y con el menú en solo íconos se ven todos."""
    entrar(page, "investigadora")
    page.goto("/productos")
    lateral = page.get_by_role("navigation", name="Menú principal")
    docencia = lateral.get_by_role("button", name="Docencia")
    expect(docencia).to_have_attribute("aria-expanded", "false")                 # empieza plegado (PLAN §78)
    expect(lateral.get_by_role("link", name="Planes de estudio")).to_be_hidden()
    expect(lateral.get_by_role("link", name="Productos")).to_be_visible()        # el de la página actual, abierto
    page.get_by_role("button", name="Plegar o desplegar el menú").click()          # solo íconos: todos a la vista
    expect(lateral.get_by_role("link", name="Planes de estudio")).to_be_visible()
    page.get_by_role("button", name="Plegar o desplegar el menú").click()
    page.goto("/docencia/planes")                                               # el grupo de la página actual
    expect(lateral.get_by_role("link", name="Planes de estudio")).to_be_visible()
    expect(docencia).to_have_attribute("aria-expanded", "true")
    page.goto("/productos")
    expect(lateral.get_by_role("link", name="Planes de estudio")).to_be_hidden()
    docencia.click()                                                            # abrirlo se recuerda
    page.reload()
    expect(lateral.get_by_role("link", name="Planes de estudio")).to_be_visible()
    docencia.click()                                                            # se deja como estaba
    page.reload()
    expect(lateral.get_by_role("link", name="Planes de estudio")).to_be_hidden()


def test_la_busqueda_abre_una_seccion(page):
    """PLAN §78: «/», unas letras y se llega a la pantalla sin buscarla en el menú."""
    entrar(page, "direccion")
    page.keyboard.press("/")
    page.keyboard.type("carga hor")
    page.locator("#sugerencias-busqueda").get_by_role("link", name="Carga horaria").click()
    page.wait_for_url("**/docencia/carga")


def test_llenar_plantilla_con_la_ficha(page, tmp_path):
    """Formulario con archivos fuera de htmx (pasa la verificación de origen) y descarga de la plantilla llena."""
    libro = openpyxl.Workbook()
    libro.active.title = "Antecedentes"
    libro.save(tmp_path / "formulario.xlsx")
    (tmp_path / "c.csv").write_text("hoja,celda,clave\nAntecedentes,B2,academicos.total.2025\n", encoding="utf-8")
    entrar(page, "comision")
    page.goto("/calidad/ficha")
    expect(page.locator("main h1").first).to_contain_text("Ficha estadística")
    page.get_by_role("link", name="Llenar una plantilla").click()
    page.set_input_files("#plantilla", tmp_path / "formulario.xlsx")
    page.set_input_files("#correspondencia", tmp_path / "c.csv")
    page.select_option("select[name=hasta]", "2025")
    with page.expect_download() as descarga:
        page.get_by_role("button", name="Llenar y descargar").click()
    archivo = tmp_path / descarga.value.suggested_filename
    descarga.value.save_as(archivo)
    assert archivo.name == "formulario-llena.xlsx"
    assert openpyxl.load_workbook(archivo)["Antecedentes"]["B2"].value == 2          # Emmy (titular desde 2015) y Grace (desde 2018)


def test_elaborar_un_plan_nuevo(page):
    """La Dirección de Carrera crea una reforma, agrega una asignatura a la malla de un plan vacío y ve la lista de
    verificación (PLAN §65)."""
    entrar(page, "direccion")
    page.goto("/docencia/planes")
    page.get_by_role("link", name="Nueva reforma curricular").click()
    page.fill("input[name=nombre]", "Plan 2037")
    page.fill("input[name=anio]", "2037")
    page.select_option("select[aria-label='Qué hacer con Maestría en Matemática']", "vacio")
    for otro in ("Licenciatura en Matemática", "Licenciatura en Matemática Aplicada", "Maestría en Matemática Aplicada"):
        page.select_option(f"select[aria-label='Qué hacer con {otro}']", "no")
    page.get_by_role("button", name="Crear la reforma").click()
    page.wait_for_url("**/docencia/planes?estado=elaboracion")
    assert page.get_by_text("Reforma Plan 2037").is_visible()
    page.get_by_role("link", name="Maestría en Matemática", exact=True).last.click()
    page.get_by_role("link", name="Editar la malla").click()
    assert page.locator("#verificacion-plan").is_visible()
    page.locator("#semestre-1").get_by_role("button", name="Agregar").click()
    page.fill("input[name=sigla]", "MAT-801")
    page.fill("input[name=nombre]", "Análisis funcional")
    page.fill("input[name=creditos]", "6")
    page.get_by_role("button", name="Guardar").click()
    page.locator("#semestre-1").get_by_text("MAT-801").wait_for()
    assert page.locator("#modal").inner_html().strip() == ""
    assert "Falta" in page.locator("#verificacion-plan").inner_text()
    page.get_by_role("button", name="Agregar mención").click()
    page.fill("input[name=nombre]", "Análisis")
    page.get_by_role("button", name="Guardar").click()
    page.locator("#menciones-plan").get_by_text("Análisis").wait_for()


def test_crear_y_borrar_una_gestion(page):
    """La Dirección de Carrera crea una gestión suelta (nace en planificación) y la borra con confirmación (PLAN §66)."""
    entrar(page, "direccion")
    anio = str(date.today().year + 7)
    page.goto("/docencia/gestiones")
    page.get_by_text("Crear una sola gestión").click()
    page.fill("input[aria-label='Año de la gestión']", anio)
    page.get_by_role("button", name="Crear", exact=True).click()
    fila = page.locator("tr", has_text=f"I-{anio}")
    fila.wait_for()
    assert "En planificación" in fila.inner_text()
    fila.get_by_role("button", name=f"Borrar la gestión I-{anio}").click()
    confirmar(page)
    page.wait_for_function("(a) => !document.body.innerText.includes('I-' + a)", arg=anio)


def test_cambiar_el_semestre_activo_con_motivo(page):
    """Con el semestre activo, retirar una materia pide fecha y motivo y queda marcada y registrada (PLAN §66)."""
    entrar(page, "direccion")
    page.goto("/docencia/oferta?gestion=5")
    assert "Activa" in page.locator("main").inner_text()
    page.get_by_role("button", name="Retirar MAT-114 A").click()
    page.get_by_role("button", name="Retirar la materia").click()          # sin motivo: el formulario no se envía
    assert page.locator("#modal").inner_text().strip() != ""
    page.select_option("select[name=motivo]", "falta_inscritos")
    page.get_by_role("button", name="Retirar la materia").click()
    page.locator("#oferta-gestion").get_by_text("Retirada desde").wait_for()
    page.goto("/docencia/oferta/5/cambios")
    assert "Materia retirada" in page.locator("main").inner_text()


def test_concluir_y_reabrir_un_semestre(page):
    entrar(page, "direccion")
    page.goto(f"/docencia/preparacion?semestre=II-{date.today().year - 4}")
    assert "Concluida" in page.locator("main").inner_text()
    page.get_by_role("button", name="Reabrir para corregir").click()
    page.fill("textarea[name=motivo]", "Corregir una asignación")
    page.get_by_role("button", name="Reabrir", exact=True).click()
    page.get_by_role("button", name="Concluir el semestre").wait_for()
    page.get_by_role("button", name="Concluir el semestre").click()
    page.locator("#modal").get_by_role("button", name="Concluir el semestre").click()
    page.get_by_role("button", name="Reabrir para corregir").wait_for()


def test_el_estudiante_usa_sus_servicios(estudiante):
    """Marca una asignatura en su plan, postula a una oportunidad, se inscribe a un evento y escribe al buzón sin nombre (PLAN §67)."""
    page = estudiante
    page.goto("/estudiante/plan")
    marca = page.locator("button[aria-label^='Aprobada: MAT-111']")
    assert marca.get_attribute("aria-checked") == "false"
    marca.click()
    page.locator("button[aria-label^='Aprobada: MAT-111'][aria-checked='true']").wait_for()
    # Un semestre que la persona abrió sigue abierto al marcar otra materia, y el foco vuelve a la marca (PLAN §78).
    page.locator("#plan-3 > summary").click()
    otra = page.locator("button[aria-label^='Aprobada: MAT-112']")
    otra.click()
    page.locator("button[aria-label^='Aprobada: MAT-112'][aria-checked='true']").wait_for()
    expect(otra).to_be_focused()
    expect(page.locator("#plan-3")).to_have_attribute("open", "")
    page.goto("/estudiante/oportunidades")
    page.get_by_role("link", name="Beca de excelencia académica").click()
    page.get_by_role("button", name="Postular").click()
    page.get_by_role("heading", name="Mi postulación").wait_for()
    assert "Postulada" in page.locator("main").inner_text()
    page.goto("/estudiante/comunicados")
    page.get_by_role("link", name="Curso corto de LaTeX").first.click()
    page.get_by_role("button", name="Inscribirme").click()
    page.get_by_text("Inscrito", exact=True).wait_for()
    page.goto("/estudiante/buzon")
    page.fill("input[name=asunto]", "Horario del laboratorio")
    page.fill("textarea[name=texto]", "¿A qué hora abre el laboratorio de cómputo?")
    page.get_by_role("button", name="Enviar como anónimo").click()
    page.wait_for_url("**/estudiante/buzon")
    assert "Horario del laboratorio" not in page.locator("main").inner_text()        # los anónimos no figuran en «Mis envíos»
    page.goto("/estudiante/calendario")
    assert "Curso corto de LaTeX" in page.locator("main").inner_text()


def test_el_docente_usa_sus_servicios(page):
    """Indica sus preferencias de oferta, escribe y publica el programa de una materia y ve la lista de su curso (PLAN §68)."""
    entrar(page, "investigadora")
    page.goto("/docencia/preferencias")
    page.locator("select[aria-label='MAT-111: preferencia']").select_option("prefiere")
    page.fill("textarea[name=comentario]", "Prefiero las mañanas.")
    page.get_by_role("button", name="Guardar mis preferencias").click()
    page.wait_for_url("**/docencia/preferencias?gestion=*")
    assert page.locator("select[aria-label='MAT-111: preferencia']").input_value() == "prefiere"
    page.goto("/docencia/programas")
    page.locator("tr", has_text="MAT-111").get_by_role("link", name="Escribir").first.click()
    page.fill("textarea[name=objetivos]", "Dominar el cálculo diferencial.")
    page.fill("textarea[name=contenido]", "1. Límites\n2. Derivadas")
    page.get_by_role("button", name="Guardar y publicar").click()
    page.wait_for_url("**/docencia/programas")
    assert "Publicado · versión 1" in page.locator("tr", has_text="MAT-111").first.inner_text()
    page.goto("/docencia/listas")
    page.get_by_role("link", name="Ver la lista").first.click()
    page.get_by_role("heading", name="MAT-111", exact=False).wait_for()
    assert "Estudiante, Sofía" in page.locator("main").inner_text()
    page.goto("/docencia/pendientes")
    assert "Mis pendientes" in page.locator("main").inner_text()
    page.goto("/docencia/historial")
    assert "MAT-111" in page.locator("main").inner_text()


def test_la_investigadora_usa_sus_servicios(page):
    """Declara el acceso abierto de un artículo, ve con quién colabora y consulta sus pendientes y su calendario (PLAN §69)."""
    entrar(page, "investigadora")
    page.goto("/investigacion/acceso-abierto")
    assert "Anillos locales" in page.locator("main").inner_text() and "Acceso sin declarar" in page.locator("main").inner_text()
    page.get_by_role("button", name="Declarar el acceso abierto de Anillos locales").click()
    page.locator("select[name=texto]").select_option("depositado")
    page.locator("select[name=version]").select_option("aceptada")
    page.fill("input[name=enlace]", "https://repositorio.umsa.test/anillos")
    page.get_by_role("button", name="Guardar", exact=True).click()
    fila = page.locator("#lista-acceso div.flex.items-start.gap-3.py-2", has_text="Anillos locales")
    expect(fila).to_contain_text("Copia en un repositorio")                              # el modal se cierra y la lista se actualiza
    expect(fila).not_to_contain_text("Acceso sin declarar")                                # (otros productos de la base pueden seguir sin declarar)
    page.goto("/investigacion/coautores")
    page.get_by_role("link", name="Weyl, Hermann").click()
    page.get_by_role("heading", name="Hermann Weyl").wait_for()
    assert "Anillos locales" in page.locator("main").inner_text()
    page.goto("/investigacion/pendientes")
    assert "Mis pendientes de investigación" in page.locator("main").inner_text()
    page.goto("/investigacion/calendario")
    assert "Cierra la convocatoria de proyectos" in page.locator("main").inner_text()


def test_la_direccion_registra_la_comision_y_abre_los_formularios(page):
    """Registra la resolución que designa la comisión de una convocatoria y abre un formulario del reglamento de 2023 (PLAN §70)."""
    entrar(page, "direccion")
    page.goto("/servicios/auxiliaturas/1")
    expect(page.locator("main")).to_contain_text("HCU 424/2023")
    expect(page.locator("main")).to_contain_text("mín. 5")
    page.fill("#comision_resolucion", "Res. CC 200/2026")
    page.locator("form", has=page.locator("#comision_resolucion")).get_by_role("button", name="Guardar").click()
    page.wait_for_url("**/servicios/auxiliaturas/1")
    expect(page.locator("main")).to_contain_text("designada por Res. CC 200/2026")
    page.goto("/servicios/auxiliaturas/item/1")
    page.get_by_role("link", name="Formulario 1 · Habilitación").click()
    expect(page.locator("main")).to_contain_text("FORMULARIO DE HABILITACIÓN")
    expect(page.get_by_role("button", name="Imprimir")).to_be_visible()
    page.goto("/servicios/auxiliaturas/1/designacion")
    expect(page.locator("main")).to_contain_text("Informe final y resoluciones")


def test_migas_de_pan_y_manifiesto(page):
    """Dentro de una sección del menú, la página dice dónde está («Grupo › Sección › Página»); en la raíz, no hace falta.
    El sistema se puede instalar: el navegador encuentra su manifiesto (PLAN §73, mejora 8)."""
    entrar(page, "investigadora")
    page.goto("/productos")
    expect(page.locator("#migas")).to_be_hidden()                                # la raíz de la sección
    page.goto("/productos/1")                                                    # la ficha de un producto
    migas = page.get_by_role("navigation", name="Ruta de navegación")
    expect(migas).to_be_visible()
    expect(migas.get_by_role("listitem")).to_have_count(3)
    expect(migas.get_by_role("listitem").first).to_have_text("Investigación")
    migas.get_by_role("link", name="Productos").click()                          # sube un nivel
    page.wait_for_url("**/productos")
    assert page.locator("link[rel=manifest]").get_attribute("href") == "/manifest.webmanifest"
    manifiesto = page.request.get("/manifest.webmanifest").json()
    assert manifiesto["short_name"] == "TAU" and manifiesto["display"] == "standalone" and len(manifiesto["icons"]) == 2

