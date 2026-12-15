-- Comunicados, convocatorias y eventos en la web de la Carrera y del Instituto (PLAN §76, etapa 4).
-- `web`: quien publica marca «Publicar en la web»; sin marcar (lo de siempre), el comunicado queda solo dentro del sistema.
ALTER TABLE comunicado ADD COLUMN web INTEGER NOT NULL DEFAULT 0 CHECK (web IN (0, 1));
