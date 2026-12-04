-- Fondos externos y asistentes de investigación (PLAN §75, etapa 11; plan de mejora 2026–2030, actividades 8.3 y 8.4).
--
-- `fondo_externo`: postulación de un investigador a un fondo de una entidad ajena a la universidad, con su estado (en
-- preparación, presentada, aprobada, rechazada o retirada). Lo ve su responsable y las direcciones; sirve para la tasa de
-- éxito. `asistente_investigacion`: estudiante seleccionado en una ayudantía de investigación (Oportunidades) ligada a un
-- proyecto; la fila nace al seleccionar la postulación y se borra si la decisión cambia. Solo la ven el responsable del proyecto
-- y las direcciones: los informes usan el número.
CREATE TABLE fondo_externo (
    id            INTEGER PRIMARY KEY,
    responsable_id INTEGER NOT NULL REFERENCES usuario(id),
    proyecto_id   INTEGER REFERENCES proyecto(id) ON DELETE SET NULL,   -- el proyecto al que apoyaría o que nació del fondo
    titulo        TEXT NOT NULL,
    entidad       TEXT NOT NULL,                                          -- quien financia
    convocatoria  TEXT,
    monto         REAL CHECK (monto IS NULL OR monto >= 0),
    moneda        TEXT NOT NULL DEFAULT 'BOB' CHECK (moneda IN ('BOB', 'USD', 'EUR')),
    estado        TEXT NOT NULL DEFAULT 'preparacion'
                  CHECK (estado IN ('preparacion', 'presentada', 'aprobada', 'rechazada', 'retirada')),
    presentada_en TEXT,                                                   -- AAAA-MM-DD
    resultado_en  TEXT,
    nota          TEXT,
    creado_en     TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX fondo_externo_responsable ON fondo_externo (responsable_id);

CREATE TABLE asistente_investigacion (
    id              INTEGER PRIMARY KEY,
    proyecto_id     INTEGER NOT NULL REFERENCES proyecto(id) ON DELETE CASCADE,
    externo_id      INTEGER NOT NULL REFERENCES persona_externa(id) ON DELETE CASCADE,
    postulacion_id  INTEGER UNIQUE REFERENCES postulacion_oportunidad(id) ON DELETE CASCADE,
    desde           TEXT NOT NULL,
    hasta           TEXT,                                                 -- vacío = sigue vigente
    registrado_por  INTEGER REFERENCES usuario(id),
    registrado_en   TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX asistente_proyecto ON asistente_investigacion (proyecto_id);
