-- Equidad en el cuerpo académico y cobertura de la interacción social (PLAN §75, etapa 8; plan de mejora, actividades 10.1 y 11.2).
--
-- `datos_personales.sexo`: dato personal del cuerpo académico (la ven solo la Administración del sistema y la propia
-- persona, como la fecha de nacimiento); los informes y los indicadores de equidad usan solo cifras agregadas.
-- `impacto_unidad`: unidades que atiende un proyecto institucional de interacción social (colegio, organización,
-- comunidad…) con su territorio, para medir la cobertura por tipo de unidad y por territorio.
ALTER TABLE datos_personales ADD COLUMN sexo TEXT CHECK (sexo IN ('hombre', 'mujer'));

CREATE TABLE impacto_unidad (
    id             INTEGER PRIMARY KEY,
    proyecto_id    INTEGER NOT NULL REFERENCES proyecto(id) ON DELETE CASCADE,
    tipo           TEXT NOT NULL CHECK (tipo IN ('colegio', 'educacion_superior', 'organizacion_social', 'entidad_publica',
                                                 'centro_salud', 'comunidad', 'otra')),
    nombre         TEXT NOT NULL,
    territorio     TEXT,                          -- departamento o región; texto libre con sugerencias
    registrado_por INTEGER REFERENCES usuario(id),
    registrado_en  TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (proyecto_id, tipo, nombre)
);
