-- Seed data for exportacion app
-- Requires users seed before running.
BEGIN;

INSERT INTO exportacion_registroexportacion (id, usuario_id, tipo, formato, filtros, registros_exportados, ip_origen, fecha)
VALUES
(1, 1, 'FICHAS', 'EXCEL', '{}', 5, '192.168.1.10', '2026-06-01 15:40:00'),
(2, 2, 'ESTUDIANTES', 'CSV', '{}', 10, '192.168.1.11', '2026-06-01 15:45:00'),
(3, 3, 'DOCENTES', 'JSON', '{}', 5, '192.168.1.12', '2026-06-01 15:50:00'),
(4, 4, 'HORARIOS', 'PDF', '{}', 5, '192.168.1.13', '2026-06-01 15:55:00'),
(5, 5, 'ANALITICA', 'EXCEL', '{}', 7, '192.168.1.14', '2026-06-01 16:00:00');

-- MODIFICACIÓN: las filas de arriba se insertan con id EXPLÍCITO vía SQL
-- crudo, sin pasar por el ORM de Django -- eso significa que la secuencia
-- (SERIAL) de cada tabla NUNCA se entera de que esos ids ya están usados.
-- Sin este bloque, el primer INSERT hecho luego por Django (crear un
-- registro real desde la API) intenta reusar id=1 y choca con la fila
-- sembrada -> IntegrityError 'duplicate key value violates unique
-- constraint' (el frontend lo muestra como "El registro entra en
-- conflicto con datos existentes"). Se sincroniza cada secuencia al
-- máximo id realmente insertado antes de aplicar el seed a otra base.

SELECT setval(pg_get_serial_sequence('exportacion_registroexportacion', 'id'), COALESCE((SELECT MAX(id) FROM exportacion_registroexportacion), 1), true);

COMMIT;
