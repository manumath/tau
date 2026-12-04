-- Personal administrativo y encuestas a administrativos (PLAN §75, etapa 4; plan de mejora, actividades 1.4 y 10.3).
--
-- `administrativo`: funcionarios de la Carrera con su correo (como `empleador`, pero del personal de apoyo): solo los activos
-- reciben las encuestas dirigidas a «administrativos», por enlace al correo y sin cuenta. No se eliminan (sus invitaciones los
-- referencian): se desactivan.
CREATE TABLE administrativo (
    id             INTEGER PRIMARY KEY,
    externo_id     INTEGER NOT NULL UNIQUE REFERENCES persona_externa(id),   -- la persona (con su correo)
    cargo          TEXT,
    activo         INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),       -- solo los activos reciben encuestas
    registrado_por INTEGER REFERENCES usuario(id),
    registrado_en  TEXT NOT NULL DEFAULT (datetime('now'))
);

-- `encuesta.publico` admite un valor más. SQLite no cambia un CHECK con ALTER TABLE y recrear `encuesta` borraría en cascada
-- sus preguntas y respuestas si las claves foráneas estuvieran activas: se amplía el CHECK en el esquema guardado, que es lo
-- que la documentación de SQLite indica para aflojar una restricción (los datos existentes ya la cumplen).
PRAGMA writable_schema = ON;
UPDATE sqlite_master
   SET sql = replace(sql, 'publico       TEXT NOT NULL CHECK (publico IN (''estudiantes'', ''egresados'', ''docentes'', ''empleadores''))',
                          'publico       TEXT NOT NULL CHECK (publico IN (''estudiantes'', ''egresados'', ''docentes'', ''empleadores'', ''administrativos''))')
 WHERE type = 'table' AND name = 'encuesta';
PRAGMA writable_schema = OFF;
