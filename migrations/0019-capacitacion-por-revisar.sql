-- Capacitación registrada por cada académico (PLAN §57, 28-dic-2026): la registra quien la cursó y queda «pendiente»
-- hasta que la Dirección de Carrera o Gestión de datos la aprueba o la rechaza con un motivo. Solo las aprobadas cuentan
-- en indicadores, listados e informes. Lo ya registrado lo cargó la Dirección: queda aprobado.
ALTER TABLE capacitacion ADD COLUMN estado TEXT NOT NULL DEFAULT 'aprobada'
    CHECK (estado IN ('pendiente', 'aprobada', 'rechazada'));
ALTER TABLE capacitacion ADD COLUMN motivo TEXT;
ALTER TABLE capacitacion ADD COLUMN resuelta_por INTEGER REFERENCES usuario(id);
ALTER TABLE capacitacion ADD COLUMN resuelta_en TEXT;
