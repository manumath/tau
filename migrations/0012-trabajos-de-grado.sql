-- Trabajos de grado de licenciatura y maestría (PLAN §76, etapa 3; decisiones del 15-dic-2026).
--
-- 1. El tipo de producto «Tesis dirigida» pasa a llamarse «Trabajo de Grado dirigido» (licenciatura) y se agrega
--    «Tesis de Maestría dirigida». Las tesis dirigidas ya registradas cuyo tesista estudiaba una maestría ese año pasan
--    al tipo nuevo; las demás conservan el suyo, con el nombre nuevo.
-- 2. Cada trámite de grado guarda el programa en que se gradúa el estudiante (`programa_id`): de él salen el nivel, el
--    nombre del trabajo («Proyecto de Grado», «Tesis de Maestría») y quién lo gestiona (las maestrías, también la
--    Dirección del Instituto). Los trámites anteriores quedan sin programa y cuentan como de licenciatura.
-- 3. Un producto puede ligarse al trámite del que salió (`producto.tramite_id`): así el tutor recibe avisos para
--    registrarlo y para actualizar su estado, y la web lee las tesis de un solo lugar.
UPDATE tipo_producto SET nombre = 'Trabajo de Grado dirigido' WHERE nombre = 'Tesis dirigida';

INSERT INTO tipo_producto (nombre, admite_revision, orden, activo, del_sistema)
SELECT 'Tesis de Maestría dirigida', 0, 95, 1, 1
WHERE NOT EXISTS (SELECT 1 FROM tipo_producto WHERE nombre = 'Tesis de Maestría dirigida');

UPDATE producto SET tipo_id = (SELECT id FROM tipo_producto WHERE nombre = 'Tesis de Maestría dirigida')
WHERE tipo_id = (SELECT id FROM tipo_producto WHERE nombre = 'Trabajo de Grado dirigido')
  AND EXISTS (
      SELECT 1 FROM producto_autor pa
      JOIN estudiante e ON e.externo_id = COALESCE(pa.externo_id,
                                                   (SELECT x.id FROM persona_externa x WHERE x.usuario_id = pa.investigador_id))
      WHERE pa.producto_id = producto.id
        AND pa.orden = (SELECT MIN(orden) FROM producto_autor WHERE producto_id = producto.id)
        AND e.nivel = 'maestria' AND e.desde <= producto.anio AND producto.anio <= COALESCE(e.hasta, producto.anio));

ALTER TABLE tramite_grado ADD COLUMN programa_id INTEGER REFERENCES programa(id);

ALTER TABLE producto ADD COLUMN tramite_id INTEGER REFERENCES tramite_grado(id) ON DELETE SET NULL;
CREATE UNIQUE INDEX producto_tramite ON producto (tramite_id) WHERE tramite_id IS NOT NULL;
