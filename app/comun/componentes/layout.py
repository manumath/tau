"""Estructura común de las páginas: menú lateral, barra superior, pestañas del teléfono, contenedor y modal."""
import itertools
import unicodedata

import fasthtml.common as fh
from fasthtml.common import A, Div, Form, Img, Input, Li, Main, P, Span, Title, Ul
from monsterui.all import H3, Button, ButtonT, Container, ContainerT, FormLabel, TextPresets, UkIcon

from app.comun import config
from app.comun.privacidad import TRATAMIENTOS
from app.comun.componentes import recursos
from app.comun.menu import ICONOS_GRUPO

ID_MODAL = "modal"


def selector_tema():
    """Claro, oscuro o el del sistema (static/js/tema.js guarda la elección en el navegador)."""
    def opcion(valor, icono, texto):
        return fh.Button(UkIcon(icono, height=14, width=14), texto, type="button", data_tema=valor,
                         aria_pressed="false",
                         cls="inline-flex items-center justify-center gap-1 rounded px-1 py-1 text-xs "
                             "hover:bg-muted")
    return Div(Span("Tema", cls="text-xs text-muted-foreground px-1"),
               Div(opcion("light", "sun", "Claro"), opcion("dark", "moon", "Oscuro"),
                   opcion("sistema", "monitor", "Sistema"),
                   cls="grid grid-cols-3 gap-0.5 rounded-md border border-border p-0.5", role="group",
                   aria_label="Tema"),
               cls="px-2 py-2 space-y-1 border-t border-border mt-1")


def _boton_usuario(usuario: dict):
    """Botón que abre el menú del usuario: sus iniciales en un círculo del color de la marca y su nombre (en el
    teléfono, solo las iniciales; el nombre accesible es el mismo en ambos)."""
    iniciales = "".join((usuario.get(k) or " ").strip()[:1] for k in ("nombres", "apellidos")).upper()
    return Button(Span(iniciales, aria_hidden="true",
                       cls="grid size-7 shrink-0 place-items-center rounded-full bg-primary text-xs font-semibold "
                           "text-primary-foreground"),
                  Span(usuario["nombres"], cls="hidden sm:inline max-w-40 truncate"),
                  UkIcon("chevron-down", height=14, width=14), cls=(ButtonT.ghost, "gap-2 px-2"),
                  type="button", aria_haspopup="true", aria_label=f"Cuenta de {usuario['nombres']}")


def _menu_usuario(usuario: dict):
    """Nombre del usuario con un desplegable: perfil, contraseña y salir."""
    item = "flex items-center gap-2 px-3 py-2 rounded hover:bg-muted w-full text-left text-sm"
    opciones = []
    if usuario.get("solo_estudiante"):          # solo ve su seguimiento: sin perfil, datos personales ni contraseña
        return Div(
            _boton_usuario(usuario),
            Div(Div(Span(usuario["email"], cls=(TextPresets.muted_sm, "block px-3 py-2 truncate")), selector_tema(),
                    Form(fh.Button(UkIcon("log-out", height=16, width=16), "Salir", type="submit", cls=item),
                         method="post", action="/logout", hx_post="/logout"), cls="flex flex-col"),
                uk_dropdown="mode: click; pos: bottom-right", cls="uk-drop uk-dropdown w-60 p-1"))
    if usuario["es_investigador"]:
        opciones.append(A(UkIcon("user-round", height=16, width=16), "Mi perfil", href="/perfil",
                          cls=item))
    if not usuario["es_investigador"]:
        opciones.append(A(UkIcon("id-card", height=16, width=16), "Mis datos personales", href="/mis-datos",
                          cls=item))
    opciones += [
        A(UkIcon("key-round", height=16, width=16), "Cambiar contraseña", href="/cambiar-password",
          cls=item),
        A(UkIcon("mail", height=16, width=16), "Mis correos", href="/mis-correos", cls=item),
        # Transparencia (PLAN §59): qué hace la IA en el sistema, para todo el personal.
        A(UkIcon("sparkles", height=16, width=16), "Uso de IA en TAU", href="/ia", cls=item),
        selector_tema(),
        Form(fh.Button(UkIcon("log-out", height=16, width=16), "Salir", type="submit", cls=item),
             method="post", action="/logout", hx_post="/logout"),
    ]
    return Div(
        _boton_usuario(usuario),
        Div(Div(Span(usuario["email"], cls=(TextPresets.muted_sm, "block px-3 py-2 truncate")),
                *opciones, cls="flex flex-col"),
            uk_dropdown="mode: click; pos: bottom-right", cls="uk-drop uk-dropdown w-60 p-1"))


def campo_busqueda(q: str = "", sugerencias: bool = True):
    """Búsqueda global (app/busqueda.py). Con `sugerencias`, despliega resultados mientras se escribe; Enter
    abre /buscar. La tecla «/» lleva a él y Escape cierra las sugerencias (static/js/acciones.js)."""
    extra = dict(hx_get="/buscar/sugerencias", hx_trigger="input changed delay:250ms", hx_target="#sugerencias-busqueda",
                 data_escape_vaciar="sugerencias-busqueda", id="busqueda-global") if sugerencias else {}
    return Form(Input(type="search", name="q", value=q, placeholder="Buscar o ir a una sección…  /" if sugerencias else "Buscar",
                      autocomplete="off", aria_label="Buscar en el sistema", cls="uk-input h-9 w-full", **extra),
                Div(id="sugerencias-busqueda", data_cerrar_fuera=True) if sugerencias else "",
                action="/buscar", method="get", role="search", cls="relative")


# --- Navegación (PLAN.md §53) ----------------------------------------------------------------------------
# Pantallas grandes: menú lateral fijo y agrupado, que se pliega a solo íconos (la elección se recuerda en el
# navegador: static/js/disposicion-inicial.js la aplica antes de pintar). Teléfono: barra de pestañas abajo y
# «Más», que abre el mismo menú lateral como panel. Arriba, una franja con la búsqueda, la campana y el menú
# del usuario: cada pieza con id (contadores, campana) existe una sola vez en la página. Qué ve cada persona
# lo decide app/navegacion.py (`comun` no importa de los otros paquetes): main.py fija MENU y MENU_MOVIL.
# static/js/acciones.js marca el enlace de la página actual (aria-current) y abre, cierra y pliega el menú.

MENU = lambda usuario: []        # noqa: E731  usuario → [(título del grupo o None, [ítems])]
MENU_MOVIL = lambda usuario: []  # noqa: E731  usuario → ítems de la barra de abajo


def _version_clara_y_oscura(archivo: str, extension: str, alt: str, cls: str):
    """La marca a color en el tema claro y en blanco en el oscuro, como pide el manual de la Carrera (PLAN.md §55):
    las dos imágenes van en la página y el tema muestra una (la oculta no se anuncia)."""
    return (Img(src=recursos.url(f"img/marca/{archivo}.{extension}"), alt=alt, cls=f"{cls} dark:hidden"),
            Img(src=recursos.url(f"img/marca/{archivo}-blanco.{extension}"), alt=alt, cls=f"{cls} hidden dark:block"))


def isotipo(cls: str = "size-7", blanco: bool = False):
    """El nudo de la Carrera, sin texto (decorativo: el enlace que lo contiene lleva el nombre). `blanco`: sobre un
    fondo de color de la marca (el menú lateral), donde el manual pide la versión blanca en ambos temas."""
    if blanco:
        return (Img(src=recursos.url("img/marca/isotipo-blanco.svg"), alt="", cls=f"shrink-0 {cls}"),)
    return _version_clara_y_oscura("isotipo", "svg", "", f"shrink-0 {cls}")


def logotipo(cls: str = "w-60"):
    """Marca horizontal «Carrera de Matemática» (el manual pide al menos 100 px de ancho en pantalla)."""
    return _version_clara_y_oscura("logotipo", "png", config.NOMBRE_CARRERA, f"h-auto {cls}")


def _marca(usuario, en_panel: bool = False):
    return A(*isotipo(blanco=en_panel),
             Span(config.NOMBRE_SISTEMA, cls="lateral-texto font-marca text-lg font-bold tracking-wide"),
             href="/estudiante" if usuario.get("solo_estudiante") else "/", title=config.DESCRIPCION_SISTEMA,
             aria_label=config.NOMBRE_COMPLETO, cls="flex items-center gap-2 min-w-0")


def _seccion_actual(ruta: str | None, hrefs) -> str | None:
    """El enlace del menú que corresponde a la página: el de prefijo más largo («/» solo en el inicio). La misma regla que
    `marcarActual` en static/js/acciones.js; aquí, para que el grupo abierto ya venga así y la página no salte al cargar."""
    coinciden = [h for h in hrefs if ruta and (ruta == h or (h != "/" and ruta.startswith(h + "/")))]
    return max(coinciden, key=len, default=None)


def _enlace_menu(item, actual=None):
    return Li(A(UkIcon(item["icono"], height=18, width=18, cls="shrink-0"),
                Span(item["texto"], cls="lateral-texto truncate"), item["insignia"] or "",
                href=item["href"], title=item["texto"], data_nav=True,
                aria_current="page" if item["href"] == actual else None,
                cls="enlace-menu flex items-center gap-3 rounded-md px-3 py-2 text-sm text-lateral-foreground/85 "
                    "hover:bg-lateral-foreground/10 hover:text-lateral-foreground"))


def _clave_grupo(titulo: str) -> str:
    """'Investigación' → 'investigacion' (la usan estilos/entrada.css y
    static/js/disposicion-inicial.js; sin espacios, porque data-grupos es una lista separada por espacios)."""
    return unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode().lower().replace(" ", "-")


# Con más enlaces que estos, los grupos del menú empiezan plegados y solo se ve abierto el de la página actual (PLAN §78): la
# Dirección de Carrera tenía 47 enlaces a la vista. Un menú corto se ve entero.
MENU_CORTO = 12


def _grupo_menu(titulo, items, actual=None, plegado=False):
    """Grupo del menú; con título, se pliega con su encabezado (PLAN.md §54 y §78) y el navegador recuerda los que la
    persona dejó abiertos."""
    lista = Ul(*[_enlace_menu(i, actual) for i in items], cls="space-y-0.5")
    if not titulo:
        return Div(lista)
    clave = _clave_grupo(titulo)
    es_actual = any(i["href"] == actual for i in items)
    return Div(fh.Button(UkIcon(ICONOS_GRUPO.get(titulo, "folder"), height=18, width=18, cls="shrink-0"),
                         Span(titulo, cls="flex-1 text-left"), UkIcon("chevron-down", height=14, width=14, cls="flecha-grupo"),
                         type="button", data_accion="plegar-grupo",
                         aria_expanded="true" if es_actual or not plegado else "false",
                         cls="lateral-grupo grupo-plegable flex w-full items-center gap-3 rounded-md px-3 py-2 text-sm "
                             "font-medium text-lateral-foreground/85 hover:bg-lateral-foreground/10 "
                             "hover:text-lateral-foreground"),
               lista, data_grupo=clave, cls="menu-grupo" + (" plegado" if plegado else "") + (" actual" if es_actual else ""))


def menu_lateral(usuario: dict):
    menu = MENU(usuario)
    enlaces = [i["href"] for _, items in menu for i in items]
    actual = _seccion_actual(usuario.get("ruta"), enlaces)
    grupos = [_grupo_menu(titulo, items, actual, len(enlaces) > MENU_CORTO) for titulo, items in menu]
    plegar = fh.Button(UkIcon("panel-left-close", height=18, width=18, cls="icono-plegar"),
                       UkIcon("panel-left-open", height=18, width=18, cls="icono-desplegar"),
                       type="button", data_accion="plegar-lateral", aria_label="Plegar o desplegar el menú",
                       title="Plegar o desplegar el menú",
                       cls="hidden lg:inline-flex rounded p-1.5 text-lateral-foreground/70 hover:bg-lateral-foreground/10 "
                           "hover:text-lateral-foreground")
    cerrar = fh.Button(UkIcon("x", height=18, width=18), type="button", data_accion="cerrar-menu",
                       aria_label="Cerrar el menú", cls="lg:hidden rounded p-1.5 hover:bg-lateral-foreground/10")
    return fh.Nav(Div(_marca(usuario, en_panel=True), plegar, cerrar,
                      cls="lateral-cabecera flex items-center justify-between gap-2 px-4 h-14 border-b "
                          "border-lateral-foreground/15 shrink-0"),
                  Div(*grupos, cls="lateral-lista flex-1 overflow-y-auto px-2 py-2"),
                  id="menu-lateral", aria_label="Menú principal", cls="lateral no-imprimir")


def barra_superior(usuario: dict):
    """Franja de arriba: búsqueda, campana y usuario. En el teléfono el menú se abre con «Más», abajo: un solo botón para lo
    mismo (PLAN §78)."""
    estudiante = usuario.get("solo_estudiante")
    busqueda = "" if estudiante else (
        Div(campo_busqueda(), cls="hidden sm:block flex-1 max-w-xl"),
        A(UkIcon("search", height=20, width=20), href="/buscar", aria_label="Buscar", title="Buscar",
          cls="sm:hidden rounded p-2 hover:bg-muted"))
    return fh.Header(Div(_marca(usuario), cls="lg:hidden"), *busqueda, Div(cls="flex-1 sm:hidden lg:hidden"),
                     Div(Span(id="campana-avisos", hx_get="/avisos/campana", hx_trigger="load", hx_swap="outerHTML"),
                         _menu_usuario(usuario), cls="ml-auto flex items-center gap-1"),
                     cls="barra-superior no-imprimir sticky top-0 z-30 flex items-center gap-3 h-14 px-4 sm:px-6 "
                         "border-b border-border bg-background/95 backdrop-blur")


COLUMNAS = {1: "grid-cols-1", 2: "grid-cols-2", 3: "grid-cols-3", 4: "grid-cols-4", 5: "grid-cols-5"}


def pestanas_movil(usuario: dict):
    """Barra de abajo en el teléfono: las secciones principales y «Más», que abre el menú lateral."""
    items = [A(UkIcon(i["icono"], height=20, width=20), Span(i["corto"], cls="truncate max-w-full"),
               href=i["href"], data_nav=True,
               cls="enlace-menu flex flex-col items-center justify-center gap-0.5 text-[11px] tracking-tight "
                   "text-muted-foreground") for i in MENU_MOVIL(usuario)]
    items.append(fh.Button(UkIcon("ellipsis", height=20, width=20), Span("Más"), type="button",
                           data_accion="abrir-menu", aria_controls="menu-lateral",
                           cls="flex flex-col items-center justify-center gap-0.5 px-1 text-[11px] "
                               "text-muted-foreground"))
    return fh.Nav(*items, aria_label="Secciones principales",
                  cls="pestanas-movil no-imprimir lg:hidden fixed inset-x-0 bottom-0 z-30 grid h-16 border-t "
                      "border-border bg-background " + COLUMNAS[len(items)])


def _primer_encabezado(nodos, tag):
    for n in nodos:
        if getattr(n, "tag", None) == tag:
            return n
        if (hallado := _primer_encabezado(getattr(n, "children", ()) or (), tag)) is not None:
            return hallado
    return None


def con_h1(contenido, titulo: str | None = None):
    """Toda página tiene un <h1> con su título (WCAG 1.3.1 y 2.4.6; PLAN §62): si el contenido no trae uno, su primer
    encabezado de nivel 2 pasa a serlo (conserva la clase uk-h2: se ve igual); si no tiene ninguno (un estado vacío),
    se antepone el título de la página."""
    if _primer_encabezado(contenido, "h1") is None:
        if (h2 := _primer_encabezado(contenido, "h2")) is not None:
            h2.tag = "h1"
        elif titulo:
            contenido = (fh.H1(titulo, cls="uk-h2 mb-4"), *contenido)
    return contenido


def pagina(titulo: str, *contenido, usuario: dict | None = None, seccion: str = ""):
    """Página completa. Con usuario muestra la navegación; sin él, un lienzo centrado. `seccion` ya no
    decide el enlace activo (lo marca acciones.js según la dirección); se conserva por compatibilidad."""
    contenido = con_h1(contenido, titulo if usuario else None)
    # Migas de pan (PLAN §73): vacías aquí; acciones.js las llena con «Grupo › Sección › Página» cuando la página está
    # dentro de una sección del menú (en la raíz de la sección no hacen falta).
    migas = fh.Nav(fh.Ol(), id="migas", aria_label="Ruta de navegación", hidden=True, cls="migas no-imprimir")
    cuerpo = Container(migas, *contenido, cls=(ContainerT.xl, "py-8")) if usuario else Div(
        *contenido, cls="lienzo-marca min-h-screen flex items-center justify-center p-4")
    aviso = Div(UkIcon("wrench", height=16, width=16, cls="shrink-0"),
                Span("El sistema está en mantenimiento: puede consultar, pero por ahora los cambios no se guardan."),
                cls="flex items-center justify-center gap-2 px-4 py-2 text-sm bg-amber-100 text-amber-900 "
                    "dark:bg-amber-950 dark:text-amber-200 no-imprimir", role="status") \
        if config.SOLO_LECTURA else ""
    # «Saltar al contenido»: invisible hasta recibir el foco con Tab; evita recorrer toda la navegación.
    saltar = A("Saltar al contenido", href="#contenido",
               cls="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-[60] focus:rounded-md "
                   "focus:bg-background focus:px-4 focus:py-2 focus:shadow-lg focus:ring-2 focus:ring-primary") \
        if usuario else ""
    if not usuario:
        return (Title(f"{titulo} · {config.NOMBRE_SISTEMA}"), aviso,
                Main(cuerpo, id="contenido", tabindex="-1", cls="outline-none"), Div(id=ID_MODAL))
    return (Title(f"{titulo} · {config.NOMBRE_SISTEMA}"),
            saltar,
            menu_lateral(usuario),
            Div(data_accion="cerrar-menu", cls="fondo-menu no-imprimir", aria_hidden="true"),
            Div(aviso, barra_superior(usuario),
                Main(cuerpo, id="contenido", tabindex="-1", cls="outline-none"),
                _pie(),
                cls="columna-contenido min-h-screen pb-16 lg:pb-0"),
            pestanas_movil(usuario),
            Div(id=ID_MODAL))


def _pie():
    """Pie de cada página con sesión: la página de privacidad (PLAN §72, etapa 11: no había cómo volver a leerla dentro del
    sistema) y, durante el piloto, «Comentar esta pantalla» (etapa 9; la ruta la toma el servidor de HX-Current-URL)."""
    return Div(A("Sus datos y su privacidad", href="/publico/privacidad", target="_blank", rel="noopener",
                 cls="text-xs text-muted-foreground hover:underline"),
               Button(UkIcon("message-square-text", height=14, width=14), "Comentar esta pantalla", type="button",
                      hx_get="/piloto/comentar", hx_target=f"#{ID_MODAL}", cls=(ButtonT.ghost, ButtonT.sm))
               if config.PILOTO else "",
               cls="no-imprimir flex flex-wrap items-center justify-end gap-3 px-4 pb-4")


# --- Modal ligero: el servidor lo inserta en #modal y cerrarlo es vaciar ese contenedor. Los botones
# usan data-accion="cerrar-modal"; el fondo (data-fondo-modal) lo cierra con un clic fuera del cuadro o
# con Escape. static/js/acciones.js (sin JavaScript en el HTML por la CSP) además pone el foco en el primer
# campo al abrirlo, lo retiene dentro con Tab y lo devuelve al botón que lo abrió al cerrarlo. ------------

CERRAR = {"data_accion": "cerrar-modal"}   # atributos de un botón que cierra el modal


def modal(titulo: str, *contenido, ancho="max-w-lg"):
    return Div(
        Div(
            Div(H3(titulo, id="modal-titulo", cls="text-lg"),
                Button(UkIcon("x"), cls=ButtonT.ghost, aria_label="Cerrar", type="button", **CERRAR),
                cls="flex items-center justify-between mb-4"),
            *contenido,
            cls=f"bg-background rounded-lg shadow-xl w-full {ancho} p-6 max-h-[90vh] overflow-y-auto",
            role="dialog", aria_modal="true", aria_labelledby="modal-titulo", tabindex="-1"),
        cls="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4",
        data_fondo_modal=True, tabindex="-1")


def cerrar_modal():
    """Fragmento OOB que vacía el modal."""
    return Div(id=ID_MODAL, hx_swap_oob="true")


def boton_espera(*contenido, cls=ButtonT.default, **kwargs):
    """Botón para operaciones que tardan (consultas a OpenAlex, envíos con correo): mientras dura la
    petición HTMX queda deshabilitado y muestra un ícono girando (como LoaderButton de MonsterUI,
    que no admite clases en tupla). Si la petición la hace el formulario, póngale a este
    hx_disabled_elt="find button[type='submit']"."""
    kwargs.setdefault("hx_disabled_elt", "this")
    clases = cls if isinstance(cls, tuple) else (cls,)
    return Button(Span(*contenido, cls="inline-flex items-center gap-1 group-disabled:opacity-0"),
                  UkIcon("loader-circle", height=16, width=16,
                         cls="absolute group-disabled:animate-spin group-enabled:hidden"),
                  cls=(*clases, "relative group disabled:cursor-not-allowed"), **kwargs)


_CONTROLES = ("select", "input", "textarea")
_ids_campo = itertools.count(1)


def campo(texto, *hijos, **kw):
    """Etiqueta y control en un `Div`, unidos por `for`/`id` (WCAG 1.3.1 y 4.1.2: el lector de pantalla anuncia la
    etiqueta al llegar al control). Toma el primer `select`, `input` o `textarea` de los hijos y le da un id si no lo
    tiene. Sin control (un grupo de casillas, un buscador), deja la etiqueta como texto, igual que antes."""
    control = next((h for h in hijos if getattr(h, "tag", None) in _CONTROLES), None)
    if control is None:
        return Div(FormLabel(texto), *hijos, **kw)
    cid = control.attrs.get("id") or f"{control.attrs.get('name') or 'campo'}-{next(_ids_campo)}"
    control.attrs["id"] = cid
    return Div(FormLabel(texto, fr=cid), *hijos, **kw)


def aviso_privacidad(clave: str):
    """Franja breve sobre el botón de enviar de un formulario con datos personales (PLAN §72, etapa 8): quién ve los datos
    y para qué, desde la misma tabla que la página pública `/publico/privacidad` (`app.comun.privacidad.TRATAMIENTOS`)."""
    t = TRATAMIENTOS[clave]
    return Div(UkIcon("shield-check", height=16, width=16, cls="shrink-0 mt-0.5"),
               P(t.aviso, " ", A("Más sobre sus datos", href=f"/publico/privacidad#{clave}", target="_blank",
                                 cls="text-primary underline whitespace-nowrap")),
               data_aviso="privacidad", cls="flex items-start gap-2 rounded-md bg-muted px-3 py-2 text-xs text-foreground")


def mensaje_error(*errores):
    """Resumen de errores. Al llegar en una respuesta, static/js/acciones.js le pasa el foco (y el lector de
    pantalla lo anuncia: role=alert), para que no quede fuera de la vista en un formulario largo."""
    if not errores:
        return ""
    return Div(*[Div(UkIcon("circle-alert", height=16, width=16, cls="shrink-0"), Span(e),
                     cls="flex gap-2 items-start") for e in errores],
               cls="rounded-md border border-red-300 bg-red-50 text-red-800 "
                   "dark:bg-red-950 dark:text-red-200 dark:border-red-800 p-3 text-sm space-y-1 outline-none",
               role="alert", tabindex="-1", data_resumen_errores=True)
