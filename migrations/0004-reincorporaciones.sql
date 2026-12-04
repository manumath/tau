-- Reincorporaciones y motivos de deserción más finos (PLAN §75, etapa 5; plan de mejora, actividad 4.1).
--
-- `estudiante.motivo_detalle`: la causa del retiro con un catálogo más fino que académico / no académico (que se conserva
-- en `motivo_retiro`). `reincorporacion`: cada vez que un estudiante retirado o congelado vuelve a la Carrera. El estado del
-- estudiante vuelve a «cursando» (el CHECK de `estado` no cambia) y esta tabla guarda lo que había antes, para el historial
-- y para el indicador de reincorporaciones. Una persona puede reincorporarse más de una vez.
ALTER TABLE estudiante ADD COLUMN motivo_detalle TEXT
    CHECK (motivo_detalle IN ('economico', 'laboral', 'vocacional', 'salud', 'familiar', 'traslado', 'academico', 'otro'));

CREATE TABLE reincorporacion (
    id                INTEGER PRIMARY KEY,
    estudiante_id     INTEGER NOT NULL REFERENCES estudiante(id) ON DELETE CASCADE,
    fecha             TEXT NOT NULL,                 -- AAAA-MM-DD
    estado_previo     TEXT NOT NULL CHECK (estado_previo IN ('retirado', 'congelado')),
    ultimo_anio_previo  INTEGER,
    ultimo_ciclo_previo TEXT CHECK (ultimo_ciclo_previo IN ('I', 'II')),
    motivo_previo     TEXT CHECK (motivo_previo IN ('academico', 'no_academico')),
    motivo_detalle_previo TEXT,
    registrado_por    INTEGER REFERENCES usuario(id),
    registrado_en     TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX reincorporacion_estudiante ON reincorporacion (estudiante_id);
CREATE INDEX reincorporacion_fecha ON reincorporacion (fecha);
