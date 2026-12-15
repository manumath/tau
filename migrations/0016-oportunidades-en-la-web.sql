-- Oportunidades (becas, movilidad, pasantías, ayudantías, empleo) en la web de la Carrera y del Instituto (PLAN §76,
-- etapa 11). `web`: quien la publica marca «Publicar en la web»; sin marcar (lo de siempre), queda solo dentro del sistema.
ALTER TABLE oportunidad ADD COLUMN web INTEGER NOT NULL DEFAULT 0 CHECK (web IN (0, 1));
