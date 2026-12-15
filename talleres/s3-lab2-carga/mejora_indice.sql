-- Sesión 3, Laboratorio 2: diagnóstico y mejora de la consulta más frecuente.
-- 1) Diagnóstico: ¿la consulta usa un índice o recorre toda la tabla (Seq Scan)?
EXPLAIN ANALYZE SELECT * FROM productos WHERE categoria = 'perifericos' ORDER BY id;

-- 2) Mejora: índice sobre la columna filtrada.
CREATE INDEX IF NOT EXISTS ix_productos_categoria ON productos (categoria);

-- 3) Verificación: con suficientes filas el plan cambia a Index Scan / Bitmap Heap Scan.
--    (Con 3 productos PostgreSQL seguirá prefiriendo Seq Scan: cargue datos con
--    talleres/s3-lab2-carga/sembrar_productos.sql antes de medir.)
EXPLAIN ANALYZE SELECT * FROM productos WHERE categoria = 'perifericos' ORDER BY id;
