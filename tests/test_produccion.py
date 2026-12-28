"""Configuración de producción: avisos al arrancar, dominio del Message-ID y SMTP con TLS implícito."""
import smtplib

from app.comun import config, correo


def _produccion(monkeypatch, **valores):
    base = dict(HTTPS_ONLY=True, URL_BASE="https://tau.universidad.example", SECRET_KEY="x" * 64, CORREO_MODO="smtp",
                CORREO_REMITENTE="TAU <tau@umsa.bo>", SMTP_HOST="smtp.umsa.bo", SMTP_USUARIO="tau", SMTP_STARTTLS=True,
                SMTP_SSL=False)
    for k, v in {**base, **valores}.items():
        monkeypatch.setattr(config, k, v)


def test_sin_https_no_hay_avisos(monkeypatch):
    monkeypatch.setattr(config, "HTTPS_ONLY", False)
    assert config.problemas_produccion() == []


def test_produccion_bien_configurada(monkeypatch):
    _produccion(monkeypatch)
    assert config.problemas_produccion() == []


def test_avisa_de_cada_descuido(monkeypatch):
    _produccion(monkeypatch, URL_BASE="http://localhost:5001", SECRET_KEY=None, CORREO_MODO="archivo")
    avisos = " ".join(config.problemas_produccion())
    assert "TAU_URL" in avisos and "TAU_SECRET_KEY" in avisos and "TAU_CORREO_MODO" in avisos


def test_avisa_de_smtp_sin_cifrar(monkeypatch):
    _produccion(monkeypatch, SMTP_STARTTLS=False)
    assert any("sin cifrar" in a for a in config.problemas_produccion())


def test_dominio_del_message_id(monkeypatch):
    monkeypatch.setattr(config, "URL_BASE", "https://tau.universidad.example")
    assert config.dominio_url() == "tau.universidad.example"
    assert correo.mensaje("a@umsa.bo", "x", "y")["Message-ID"].endswith("@tau.universidad.example>")


def test_smtp_ssl_no_usa_starttls(monkeypatch):
    usadas = []

    class Falso:
        def __init__(self, *a, **k): usadas.append(type(self).__name__)
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self): usadas.append("starttls")
        def login(self, *a): pass
        def send_message(self, m): pass
    monkeypatch.setattr(smtplib, "SMTP", type("SMTP", (Falso,), {}))
    monkeypatch.setattr(smtplib, "SMTP_SSL", type("SMTP_SSL", (Falso,), {}))
    monkeypatch.setattr(config, "SMTP_USUARIO", None)
    monkeypatch.setattr(config, "SMTP_STARTTLS", True)
    monkeypatch.setattr(config, "SMTP_SSL", True)
    correo._smtp(correo.mensaje("a@umsa.bo", "x", "y"))
    assert usadas == ["SMTP_SSL"]
