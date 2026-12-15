-- Inserta 200.000 productos sintéticos en 20 categorías para que la falta de
-- índice se note en la latencia p95 bajo carga.
INSERT INTO productos (id, nombre, categoria, precio, stock)
SELECT 'x' || g, 'Producto ' || g, 'cat' || (g % 20), 10000 + (g % 500) * 100, 100
FROM generate_series(1, 200000) AS g
ON CONFLICT DO NOTHING;
ANALYZE productos;

-- Stock amplio para que las compras de la prueba de carga no terminen en 409
-- (un 409 por agotamiento es una respuesta de negocio, no un fallo de rendimiento).
UPDATE productos SET stock = 1000000 WHERE id IN ('p1', 'p2');
