-- Normativa en la web de la Carrera y del Instituto (PLAN §76, etapa 10).
-- `web`: quien registra el documento marca «Publicar en la web»; sin marcar (lo de siempre), queda solo dentro del sistema.
-- Marcado, salen sus datos y, si su evidencia es un archivo o un enlace, el documento.
ALTER TABLE norma ADD COLUMN web INTEGER NOT NULL DEFAULT 0 CHECK (web IN (0, 1));
