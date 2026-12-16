-- Correo alterno (PLAN §77, 15-dic-2026). Cada cuenta tiene un correo principal (usuario.email; en la Carrera de
-- Matemática, @fcpn.edu.bo) y, si la persona quiere, un alterno (p. ej. @umsa.bo) con el que también puede ingresar y
-- pedir la recuperación de su contraseña. Los avisos y los enlaces salen siempre al principal.
-- La persona lo agrega ella misma y no vale hasta que abre el enlace que se envía a ese alterno (`verificado_en`):
-- así nadie puede registrar el correo de otro. Mientras no se verifica no reserva la dirección. Uno por persona.
CREATE TABLE correo_alterno (
    usuario_id    INTEGER PRIMARY KEY REFERENCES usuario(id) ON DELETE CASCADE,
    email         TEXT NOT NULL COLLATE NOCASE,
    token_hash    TEXT,                                   -- hasta verificarlo; solo se guarda su hash SHA-256
    expira_en     TEXT,
    verificado_en TEXT,
    solicitado_en TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE UNIQUE INDEX ux_correo_alterno_verificado ON correo_alterno (email) WHERE verificado_en IS NOT NULL;
CREATE UNIQUE INDEX ux_correo_alterno_token ON correo_alterno (token_hash) WHERE token_hash IS NOT NULL;
