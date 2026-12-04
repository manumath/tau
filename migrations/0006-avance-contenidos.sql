-- Informe de avance de contenidos del docente por paralelo (PLAN §75, etapa 7; plan de mejora, actividad 6.4).
--
-- Al cierre del semestre cada docente titular puede informar qué porcentaje del programa dictó en su paralelo y dejar sus
-- observaciones (dificultades, ajustes). Es voluntario: el sistema avisa en «Mis pendientes» y la Comisión académica ve qué
-- paralelos faltan. Un informe por paralelo y docente; se puede corregir mientras la gestión no esté en planificación.
CREATE TABLE avance_contenidos (
    id             INTEGER PRIMARY KEY,
    oferta_id      INTEGER NOT NULL REFERENCES oferta(id) ON DELETE CASCADE,
    usuario_id     INTEGER NOT NULL REFERENCES usuario(id),
    porcentaje     INTEGER NOT NULL CHECK (porcentaje BETWEEN 0 AND 100),
    observaciones  TEXT,
    registrado_en  TEXT NOT NULL DEFAULT (datetime('now')),
    actualizado_en TEXT,
    UNIQUE (oferta_id, usuario_id)
);
