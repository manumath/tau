-- El registro universitario es único dentro de cada nivel de estudios (PLAN §76, etapa 3): quien hizo la licenciatura y
-- sigue la maestría tiene un periodo de cada nivel, y la planilla de Seguimiento Académico puede traer el mismo RU en
-- los dos.
DROP INDEX IF EXISTS ux_estudiante_ru;
CREATE UNIQUE INDEX ux_estudiante_ru ON estudiante (registro_universitario, nivel) WHERE registro_universitario IS NOT NULL;
