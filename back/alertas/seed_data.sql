-- Seed data for alertas app
-- Requires aulas and users seeds first.
BEGIN;

INSERT INTO alertas_alerta (id, tipo, descripcion, formato_alerta, estado, bloque_origen_id, destinatario_id, fecha_creacion, fecha_lectura)
VALUES
(1, 'CONFLICTO', 'Conflicto de horario detectado en Aula A-101.', 'EMAIL', 'PENDIENTE', 1, 8, '2026-06-01 14:45:00', NULL),
(2, 'DISPONIBILIDAD', 'Disponibilidad insuficiente de docente.', 'APP', 'PENDIENTE', 2, 9, '2026-06-01 14:50:00', NULL),
(3, 'SISTEMA', 'Error en la generación de horario.', 'SMS', 'ENVIADA', 3, 10, '2026-06-01 14:55:00', '2026-06-01 15:00:00'),
(4, 'CONFLICTO', 'Aula en mantenimiento asignada en horario.', 'APP', 'PENDIENTE', 4, 8, '2026-06-01 15:00:00', NULL),
(5, 'DISPONIBILIDAD', 'Docente con bloqueo temporal.', 'EMAIL', 'PENDIENTE', 5, 9, '2026-06-01 15:05:00', NULL);

-- MODIFICACIÓN: las filas de arriba se insertan con id EXPLÍCITO vía SQL
-- crudo, sin pasar por el ORM de Django -- eso significa que la secuencia
-- (SERIAL) de cada tabla NUNCA se entera de que esos ids ya están usados.
-- Sin este bloque, el primer INSERT hecho luego por Django (crear un
-- registro real desde la API) intenta reusar id=1 y choca con la fila
-- sembrada -> IntegrityError 'duplicate key value violates unique
-- constraint' (el frontend lo muestra como "El registro entra en
-- conflicto con datos existentes"). Se sincroniza cada secuencia al
-- máximo id realmente insertado antes de aplicar el seed a otra base.

SELECT setval(pg_get_serial_sequence('alertas_alerta', 'id'), COALESCE((SELECT MAX(id) FROM alertas_alerta), 1), true);

COMMIT;
