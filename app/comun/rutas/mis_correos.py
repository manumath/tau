"""«Mis correos»: el correo principal y el alterno de la cuenta (PLAN §77), y la confirmación del alterno por enlace."""
from fasthtml.common import A, APIRouter, Div, P
from fasthtml.toaster import add_toast
from monsterui.all import H2, Button, ButtonT, Card, Form, LabelInput, TextPresets

from app.comun import config, correo_alterno
from app.comun.componentes.layout import logotipo, mensaje_error, pagina
from app.comun.formato import fecha_hora

rt = APIRouter()


def _form(error=None):
    return Form(
        mensaje_error(error) if error else "",
        LabelInput("Correo alterno", id="email", type="email", required=True, autocomplete="email"),
        P("Le enviaremos un enlace para confirmar que la dirección es suya.", cls=TextPresets.muted_sm),
        Button("Enviar enlace", type="submit", cls=ButtonT.primary),
        method="post", action="/mis-correos", cls="space-y-4")


def _pagina(auth, error=None):
    alt = correo_alterno.de(auth["id"])
    if alt and alt["verificado_en"]:
        estado = Div(P(f"Correo alterno: {alt['email']}", cls="font-medium"),
                     P(f"Confirmado el {fecha_hora(alt['verificado_en'])}. Puede ingresar con él; los avisos llegan al principal.",
                       cls=TextPresets.muted_sm),
                     Form(Button("Quitar", type="submit", cls=ButtonT.destructive), method="post",
                          action="/mis-correos/quitar"), cls="space-y-3")
    else:
        espera = (P(f"Falta confirmar {alt['email']}: abra el enlace que le enviamos (vale un día).",
                    cls=TextPresets.muted_sm) if alt else "")
        estado = Div(espera, _form(error), cls="space-y-4")
    return pagina("Mis correos", Div(H2("Mis correos"),
        Card(P(f"Correo principal: {auth['email']}", cls="font-medium"),
             P("Es con el que la Dirección lo registró; ahí llegan los avisos y los enlaces del sistema.",
               cls=TextPresets.muted_sm), cls="mb-4"),
        Card(estado), cls="max-w-xl space-y-4"), usuario=auth)


@rt("/mis-correos")
def get(auth):
    return _pagina(auth)


@rt("/mis-correos")
def post(auth, sess, email: str = ""):
    if (e := correo_alterno.solicitar(auth, email)):
        return _pagina(auth, e)
    add_toast(sess, "Enviamos un enlace de confirmación a esa dirección.", "success")
    return _pagina(auth)


@rt("/mis-correos/quitar")
def post(auth, sess):
    correo_alterno.quitar(auth["id"])
    add_toast(sess, "Correo alterno quitado.", "success")
    return _pagina(auth)


# --- Confirmación (pública: se abre desde el buzón del alterno, quizá en otro navegador) ----------------------

def _tarjeta(titulo, *contenido):
    return pagina(titulo, Card(Div(*logotipo("w-60"), cls="flex justify-center pb-4 mb-2 border-b border-border"),
                               H2(titulo, cls="text-center text-xl mb-4"), *contenido, cls="w-full max-w-md"))


@rt("/verificar-correo/{token}")
def get(token: str):
    # No se confirma al abrir el enlace (los programas de seguridad del correo lo abren solos): hay que pulsar el botón.
    p = correo_alterno.pendiente(token)
    if not p:
        return _tarjeta("Enlace no válido", P("El enlace venció o ya se usó. Pida uno nuevo en «Mis correos».",
                                              cls="text-center text-sm"))
    return _tarjeta("Confirmar correo alterno", P(p["email"], cls="text-center mb-4"),
                    Form(Button("Confirmar", type="submit", cls=(ButtonT.primary, "w-full")), method="post",
                         action=f"/verificar-correo/{token}"))


@rt("/verificar-correo/{token}")
def post(token: str):
    p = correo_alterno.verificar(token)
    if not p:
        return _tarjeta("No se pudo confirmar", P("El enlace venció o esa dirección ya pertenece a otra cuenta.",
                                                  cls="text-center text-sm"))
    return _tarjeta("Correo confirmado", P(f"Ya puede ingresar a {config.NOMBRE_SISTEMA} con {p['email']}.",
                                           cls="text-center text-sm mb-4"),
                    P(A("Ir al ingreso", href="/login", cls="text-primary hover:underline"), cls="text-center text-sm"))
