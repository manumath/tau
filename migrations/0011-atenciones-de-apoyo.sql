-- Atenciones de apoyo (PLAN §75, etapa 12; plan de mejora 2026–2030, actividades 4.2 y 4.7).
--
-- `atencion_apoyo`: cada atención que recibió un estudiante con un caso de apoyo abierto: de un auxiliar, del Curso de
-- Temporada, de su tutor u otra. La registra quien atiende el caso (el tutor o la Dirección de Carrera). El resumen es
-- confidencial como las notas de tutoría: lo ven quien atiende el caso; el estudiante ve solo la fecha, el tipo y quién lo
-- atendió; nada va a informes (solo el número de casos con al menos una atención).
CREATE TABLE atencion_apoyo (
    id             INTEGER PRIMARY KEY,
    caso_id        INTEGER NOT NULL REFERENCES caso_apoyo(id) ON DELETE CASCADE,
    tipo           TEXT NOT NULL CHECK (tipo IN ('auxiliar', 'curso_temporada', 'tutor', 'otra')),
    fecha          TEXT NOT NULL,                              -- AAAA-MM-DD
    minutos        INTEGER CHECK (minutos IS NULL OR (minutos > 0 AND minutos <= 600)),
    atendido_por   TEXT,                                       -- quién atendió (nombre del auxiliar, del instructor…)
    resumen        TEXT,
    registrado_por INTEGER NOT NULL REFERENCES usuario(id),
    registrado_en  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX atencion_apoyo_caso ON atencion_apoyo (caso_id, fecha);
