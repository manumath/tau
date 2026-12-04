-- Normativa y sesiones (PLAN §75, etapa 3; plan de mejora 2026–2030, actividades 1.1, 2.1, 3.3, 6.2 y 7.5).
--
-- `norma`: resoluciones, reglamentos y políticas que rigen a la Carrera, con su órgano, número, fecha, estado (vigente o
-- derogada) y el archivo como evidencia del repositorio. `sesion_calidad`: sesiones de la Comisión de Autoevaluación, del
-- Consejo de Carrera, de la Asamblea Docente Estudiantil y de otras instancias, con el número de asistentes por estamento
-- (solo cantidades: nunca nombres), los acuerdos y el acta como evidencia. Con las sesiones del Consejo se calcula el
-- indicador «Sesiones del Consejo de Carrera con representación docente y estudiantil».
CREATE TABLE norma (
    id             INTEGER PRIMARY KEY,
    organo         TEXT NOT NULL CHECK (organo IN ('hcu', 'hcf', 'hcc', 'direccion', 'otro')),
    tipo           TEXT NOT NULL CHECK (tipo IN ('resolucion', 'reglamento', 'politica', 'otra')),
    numero         TEXT,                          -- «443/2025»; vacío si el documento no lo tiene
    titulo         TEXT NOT NULL,
    fecha          TEXT NOT NULL,                 -- AAAA-MM-DD
    estado         TEXT NOT NULL DEFAULT 'vigente' CHECK (estado IN ('vigente', 'derogada')),
    nota           TEXT,
    evidencia_id   INTEGER REFERENCES evidencia_calidad(id) ON DELETE SET NULL,   -- el archivo o el enlace
    verificada_en  TEXT,                          -- cuándo se cotejó con el documento (AAAA-MM-DD)
    registrado_por INTEGER REFERENCES usuario(id),
    registrado_en  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX norma_fecha ON norma (fecha);

CREATE TABLE sesion_calidad (
    id             INTEGER PRIMARY KEY,
    instancia      TEXT NOT NULL CHECK (instancia IN ('comision', 'hcc', 'asamblea', 'otra')),
    fecha          TEXT NOT NULL,
    tema           TEXT NOT NULL,
    docentes       INTEGER NOT NULL DEFAULT 0 CHECK (docentes >= 0),
    estudiantes    INTEGER NOT NULL DEFAULT 0 CHECK (estudiantes >= 0),
    titulados      INTEGER NOT NULL DEFAULT 0 CHECK (titulados >= 0),
    administrativos INTEGER NOT NULL DEFAULT 0 CHECK (administrativos >= 0),
    acuerdos       TEXT,
    evidencia_id   INTEGER REFERENCES evidencia_calidad(id) ON DELETE SET NULL,   -- el acta
    registrado_por INTEGER REFERENCES usuario(id),
    registrado_en  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX sesion_calidad_fecha ON sesion_calidad (fecha);
