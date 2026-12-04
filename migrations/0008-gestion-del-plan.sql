-- Gestión del plan de mejora: ejecución de la bolsa y compromisos de unidades externas (PLAN §75, prioridad 3; plan de mejora,
-- actividades 9.3 y 14.1, y la nota sobre las unidades que aún no comprometen su apoyo).
--
-- `marco_calidad.bolsa_mejora`: monto total de la bolsa del plan en bolivianos (lo fija la Dirección de Carrera).
-- `gasto_mejora`: lo ejecutado de cada actividad, con su fuente, fecha y, si hay, el respaldo en el repositorio de evidencias.
-- `compromiso_unidad`: el apoyo que cada unidad externa (DEAGEC, DTIC…) comprometió, con la nota enviada y la respuesta.
ALTER TABLE marco_calidad ADD COLUMN bolsa_mejora REAL CHECK (bolsa_mejora IS NULL OR bolsa_mejora >= 0);

CREATE TABLE gasto_mejora (
    id             INTEGER PRIMARY KEY,
    actividad_id   INTEGER NOT NULL REFERENCES actividad_mejora(id) ON DELETE CASCADE,
    fecha          TEXT NOT NULL,                   -- AAAA-MM-DD
    monto          REAL NOT NULL CHECK (monto > 0), -- en bolivianos
    fuente         TEXT,                            -- Recursos Propios, TGN…
    concepto       TEXT NOT NULL,
    evidencia_id   INTEGER REFERENCES evidencia_calidad(id) ON DELETE SET NULL,
    registrado_por INTEGER REFERENCES usuario(id),
    registrado_en  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX gasto_mejora_actividad ON gasto_mejora (actividad_id);

CREATE TABLE compromiso_unidad (
    id             INTEGER PRIMARY KEY,
    marco_id       INTEGER NOT NULL REFERENCES marco_calidad(id) ON DELETE CASCADE,
    unidad         TEXT NOT NULL,                   -- sigla como aparece en «unidad responsable»: DEAGEC, DTIC…
    estado         TEXT NOT NULL DEFAULT 'sin_nota'
                   CHECK (estado IN ('sin_nota', 'nota_enviada', 'comprometido', 'rechazado')),
    nota_enviada_en TEXT,
    respuesta_en   TEXT,
    detalle        TEXT,                            -- qué se comprometió o por qué no
    evidencia_id   INTEGER REFERENCES evidencia_calidad(id) ON DELETE SET NULL,   -- la nota o la respuesta
    actualizado_por INTEGER REFERENCES usuario(id),
    actualizado_en TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (marco_id, unidad)
);
