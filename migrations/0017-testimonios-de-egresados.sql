-- Testimonios de egresados en la web de la Carrera (PLAN §76, etapa 13). Aparecer en la web pide un permiso aparte del
-- directorio (que es solo dentro del sistema): `web_consentimiento_en` es cuándo el egresado lo aceptó (NULL = no aceptó)
-- y `testimonio` y `foto` los escribe y sube él mismo. `web_destacado`: la Dirección de Carrera elige a quiénes mostrar;
-- solo cuenta mientras el permiso siga dado. Al retirar el permiso se borran la foto y la marca.
ALTER TABLE perfil_egresado ADD COLUMN web_consentimiento_en TEXT;
ALTER TABLE perfil_egresado ADD COLUMN testimonio TEXT;
ALTER TABLE perfil_egresado ADD COLUMN foto TEXT;
ALTER TABLE perfil_egresado ADD COLUMN web_destacado INTEGER NOT NULL DEFAULT 0 CHECK (web_destacado IN (0, 1));
