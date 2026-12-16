# Puesta en producción en `tau.cmat.umsa.bo`

Auditoría del 15-dic-2026 y lista de pasos para publicar TAU en **https://tau.cmat.umsa.bo**, con correos de
`@fcpn.edu.bo` y `@umsa.bo`. Complementa [despliegue.md](despliegue.md) (servidor propio con Caddy y systemd) y
[despliegue-fly.md](despliegue-fly.md) (alternativa en Fly.io). Estado de partida: 1.224 pruebas pasan, ruff sin avisos.

## 1. Lo que ya está bien

Contraseñas con Argon2 y tiempo constante ante cuentas inexistentes; bloqueo de intentos por correo y por IP; sesión
firmada, `HttpOnly`, `Secure` con `TAU_HTTPS_ONLY=1`, versionada (cerrar sesión la invalida en todos los equipos);
CSRF por `Origin`; CSP estricta sin JavaScript en línea; HSTS; límite de cuerpo; recuperación sin revelar qué cuentas
existen; enlaces de estudiantes que no se consumen al abrirlos; cola de correo persistente con reintentos; respaldo
continuo (Litestream) y paquete de datos verificable; contenedor sin privilegios; chequeo `/salud`.

## 2. Hallazgos y qué se hizo

| # | Hallazgo | Estado |
|---|---|---|
| 1 | El `Message-ID` de cada correo llevaba `@tau.local`: Gmail (que recibe ambos dominios) lo trata como señal de correo mal formado. | **Corregido**: usa el dominio de `TAU_URL` (`config.dominio_url`). |
| 2 | Solo había SMTP con STARTTLS (587); un relé con TLS implícito (465) no era posible. | **Corregido**: `TAU_SMTP_SSL=1`. |
| 3 | Nada avisaba de una configuración de producción a medias (URL en `localhost`, sin `TAU_SECRET_KEY`, correo en modo `archivo`, remitente `.test`, SMTP con clave sin cifrar). | **Corregido**: `config.problemas_produccion()`; con `TAU_HTTPS_ONLY=1` el arranque los deja en el registro como «Configuración de producción: …». No impide arrancar. |
| 4 | `iniciar.sh` forzaba `FORWARDED_ALLOW_IPS="*"`: si el puerto del contenedor queda alcanzable sin pasar por el proxy, cualquiera falsea su IP y esquiva el bloqueo por IP. | **Corregido**: ahora es el valor por omisión y se puede fijar a la IP del proxy. |
| 5 | `tau.cmat.umsa.bo` **no tiene registros DNS** (no hay comodín en `cmat.umsa.bo`). `cmat.umsa.bo` es un CNAME de `iimat.umsa.bo` (200.7.170.138). | **Pendiente (DTIC/UMSA)**, ver §4. |
| 6 | `pip-audit` (16-dic-2026) halló 49 avisos en `pillow` 12.3.0 (44; decodifica las fotos que suben los usuarios), `oauthlib` y `soupsieve` (los trae FastHTML y TAU no los usa). | **Corregido**: pillow 13.0.0, oauthlib 4.0.1, soupsieve 4.1.5; `pip-audit` sin avisos y suite con navegador en verde. |
| 7 | HSTS sin `preload`/`includeSubDomains`. | Se deja así a propósito: otras páginas de `*.umsa.bo` no son de TAU. |
| 8 | `docs/.Rhistory`, `PLAN.html` y `PLAN_files/` están sin versionar en el equipo de desarrollo. | Sin tocar: no los suba (revise `.gitignore`). |

## 3. ¿Se pueden usar a la vez `@fcpn.edu.bo` y `@umsa.bo`? Sí, con una regla

**Técnicamente ya funciona**: el correo es la identidad (`usuario.email`, único sin distinguir mayúsculas), sin ninguna
lista de dominios permitidos; las validaciones solo piden la forma `algo@dominio.tld`. Ambos dominios reciben en Google
(MX de Google Workspace los dos), así que la entrega es la misma. Una cuenta con `ana@fcpn.edu.bo` y otra con
`luis@umsa.bo` ingresan, recuperan contraseña e importan por CSV sin cambio alguno.

**Lo que no funciona es que una misma persona use los dos**: cada correo es una cuenta distinta. Quien entra con la
dirección que no registró recibe «Correo o contraseña incorrectos», y si la Dirección importa una planilla con ambas
direcciones se crean **dos cuentas** (la detección de duplicados por mismo ORCID/apellido existe, pero es manual).
Para estudiantes (enlace al correo registrado en el CSV de Seguimiento Académico) pasa lo mismo.

**Decisión del 15-dic-2026:** el correo **principal** es `@fcpn.edu.bo` y cada persona puede agregar **un correo alterno**
(p. ej. `@umsa.bo`) ella misma en «Mis correos»:

- El alterno **no vale hasta que la persona abre el enlace** que se envía a esa dirección (vale un día, se confirma con un
  botón y solo una vez): nadie puede registrar el correo de otro, y un alterno pendiente no reserva la dirección.
- Con cualquiera de los dos se ingresa y se pide «¿Olvidó su contraseña?»; el enlace y los avisos salen **siempre al principal**.
- Los fallos de ingreso se cuentan por cuenta: usar el alterno no da más intentos.
- Una dirección no puede ser a la vez el principal de una cuenta y el alterno de otra, ni el alterno de dos personas.
- `TAU_DOMINIO_PRINCIPAL=fcpn.edu.bo` hace que el alta de una cuenta (formulario y CSV) exija ese dominio; la
  invitación de una persona externa (p. ej. un invitado con otro correo) exige dejar la variable vacía o crearla antes.
- Los estudiantes (ingreso por enlace al correo del CSV de Seguimiento Académico) no usan «Mis correos».

Averigüe con la DTIC si `@fcpn.edu.bo` y `@umsa.bo` son **alias de un mismo buzón**: si lo son, el alterno solo sirve
para escribir la dirección que cada quien recuerde.

## 4. Correo saliente desde `tau.cmat.umsa.bo`

Ambos dominios publican **DMARC `p=reject`** (`fcpn.edu.bo` con alineación estricta) y SPF propio. Consecuencia: TAU
**no puede enviar con `From: …@umsa.bo` o `…@fcpn.edu.bo` desde un servidor cualquiera**; sería rechazado. Dos caminos:

- **A (más simple y recomendado):** remitente de un dominio que TAU controle, p. ej. `TAU <no-responder@tau.cmat.umsa.bo>`
  o `@cmat.umsa.bo`, con sus propios registros SPF, DKIM y DMARC. Pida a la DTIC (o al proveedor SMTP que use):
  `tau.cmat.umsa.bo TXT "v=spf1 <ip o include del proveedor> -all"`, la clave DKIM del proveedor y
  `_dmarc.tau.cmat.umsa.bo TXT "v=DMARC1; p=quarantine; rua=mailto:…"`.
- **B:** relé de Google Workspace de la UMSA (`smtp-relay.gmail.com`) con una cuenta de servicio `tau@umsa.bo`: Google firma
  con DKIM del dominio y DMARC pasa. Requiere que la DTIC autorice la IP del servidor en el relé.

Variables (en `/etc/tau.env` o `fly secrets`):

```ini
TAU_URL=https://tau.cmat.umsa.bo
TAU_HTTPS_ONLY=1
TAU_SECRET_KEY=<64 hex: python3 -c "import secrets; print(secrets.token_hex(32))">
TAU_CORREO_MODO=smtp
TAU_CORREO_REMITENTE=TAU <no-responder@tau.cmat.umsa.bo>
TAU_SMTP_HOST=<servidor>
TAU_SMTP_PUERTO=587          # o 465 con TAU_SMTP_SSL=1
TAU_SMTP_USUARIO=<usuario>
TAU_SMTP_CLAVE=<clave>
TAU_CONTACTO=<correo de soporte>
TAU_AVISO_ERRORES=<correo de TI>
TAU_INSTANCIA=/ruta/a/instancias/cmat   # fuera del repositorio
TAU_PERFIL=completo
TAU_DOMINIO_PRINCIPAL=fcpn.edu.bo
```

## 5. DNS, TLS y proxy

1. La DTIC crea `tau.cmat.umsa.bo` → **A** con la IP del servidor (o CNAME a `iimat.umsa.bo` si TAU corre en esa máquina).
   Si la zona usa CAA, debe permitir a la autoridad que emita el certificado (Let's Encrypt, o la que use la UMSA).
2. Caddy (obtiene y renueva el certificado solo; requiere puertos 80 y 443 abiertos desde Internet):

```
tau.cmat.umsa.bo {
    reverse_proxy 127.0.0.1:5001
    request_body {
        max_size 25MB
    }
}
```

3. Si la UMSA exige su propio certificado o balanceador, termínelo allí y reenvíe `Host` y `X-Forwarded-Proto`; con
   contenedor, fije `FORWARDED_ALLOW_IPS` a la IP del proxy.
4. Si se entra además por otra dirección (IP interna), agréguela en `TAU_ORIGENES_EXTRA`.

## 6. Lista de verificación previa a la apertura

- [ ] `dig tau.cmat.umsa.bo` responde y `https://tau.cmat.umsa.bo` abre con candado válido; `http://` redirige.
- [ ] El registro no muestra «Configuración de producción: …» al arrancar.
- [ ] `uv run python scripts/instalar.py` y `crear_admin.py` (nunca `seed.py`); `data/` no está en el repositorio.
- [ ] «¿Olvidó su contraseña?» llega a una cuenta `@umsa.bo` **y** a una `@fcpn.edu.bo` (bandeja, no spam), con el
      enlace a `https://tau.cmat.umsa.bo`. Encabezados del mensaje: `spf=pass`, `dkim=pass`, `dmarc=pass`.
- [ ] `uv export --no-dev --frozen -o /tmp/req.txt && uvx pip-audit -r /tmp/req.txt --no-deps` sin avisos (repetirlo antes de cada despliegue).
- [ ] Respaldo nocturno o Litestream funcionando y una restauración de prueba hecha (`scripts/restaurar_prueba.sh`).
- [ ] CI en verde (`pytest --navegador`) sobre el commit que se despliega.
- [ ] Aviso de privacidad (`/publico/privacidad`) revisado por la Dirección antes de invitar a usuarios reales.
