-- Perfil de egreso y competencias por plan (PLAN §75, etapa 6; plan de mejora, actividades 6.1 y 6.3).
--
-- `plan_estudios.perfil_egreso`: el texto del perfil de egreso del plan. `competencia`: la lista de competencias del plan
-- (generales o específicas). `competencia_asignatura`: la matriz competencia × asignatura con el nivel en que la asignatura
-- la desarrolla (inicial, intermedio o logrado). De ahí salen la cobertura del perfil y el indicador «Asignaturas
-- vinculadas al perfil de egreso». La asignatura es del catálogo común: la matriz se lee solo con las del plan.
ALTER TABLE plan_estudios ADD COLUMN perfil_egreso TEXT;

CREATE TABLE competencia (
    id         INTEGER PRIMARY KEY,
    plan_id    INTEGER NOT NULL REFERENCES plan_estudios(id) ON DELETE CASCADE,
    codigo     TEXT NOT NULL,                 -- «C1», «CG2»
    enunciado  TEXT NOT NULL,
    tipo       TEXT NOT NULL DEFAULT 'especifica' CHECK (tipo IN ('general', 'especifica')),
    orden      INTEGER NOT NULL DEFAULT 0,
    UNIQUE (plan_id, codigo)
);

CREATE TABLE competencia_asignatura (
    competencia_id INTEGER NOT NULL REFERENCES competencia(id) ON DELETE CASCADE,
    asignatura_id  INTEGER NOT NULL REFERENCES asignatura(id),
    nivel          TEXT NOT NULL CHECK (nivel IN ('inicial', 'intermedio', 'logrado')),
    PRIMARY KEY (competencia_id, asignatura_id)
);
