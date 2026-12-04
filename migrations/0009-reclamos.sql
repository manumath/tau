-- Reclamos y sugerencias del personal con respuesta trazable (PLAN §75, prioridad 3; plan de mejora, actividad 15.3).
--
-- Segunda vía del buzón, **no anónima**, para quienes tienen cuenta del personal (docentes e investigadores): cada reclamo
-- lleva un número de caso (R-AAAA-NNN), un responsable y un historial de lo que pasó, y su autor ve la respuesta. El buzón de
-- los estudiantes (`consulta`, con su opción anónima) no cambia.
CREATE TABLE reclamo (
    id             INTEGER PRIMARY KEY,
    numero         TEXT NOT NULL UNIQUE,                          -- R-2026-001
    usuario_id     INTEGER NOT NULL REFERENCES usuario(id),
    tipo           TEXT NOT NULL CHECK (tipo IN ('reclamo', 'sugerencia')),
    asunto         TEXT NOT NULL,
    texto          TEXT NOT NULL,
    estado         TEXT NOT NULL DEFAULT 'recibido' CHECK (estado IN ('recibido', 'en_atencion', 'respondido', 'cerrado')),
    responsable_id INTEGER REFERENCES usuario(id),
    respuesta      TEXT,
    respondido_por INTEGER REFERENCES usuario(id),
    respondido_en  TEXT,
    creado_en      TEXT NOT NULL DEFAULT (datetime('now')),
    CHECK ((respuesta IS NULL) = (respondido_en IS NULL))
);
CREATE INDEX reclamo_usuario ON reclamo (usuario_id);

CREATE TABLE reclamo_evento (
    id         INTEGER PRIMARY KEY,
    reclamo_id INTEGER NOT NULL REFERENCES reclamo(id) ON DELETE CASCADE,
    usuario_id INTEGER REFERENCES usuario(id),
    evento     TEXT NOT NULL CHECK (evento IN ('recibido', 'asignado', 'nota', 'respondido', 'cerrado')),
    detalle    TEXT,
    visible    INTEGER NOT NULL DEFAULT 1 CHECK (visible IN (0, 1)),   -- 0: nota interna, solo la ven quienes atienden
    creado_en  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX reclamo_evento_reclamo ON reclamo_evento (reclamo_id);
