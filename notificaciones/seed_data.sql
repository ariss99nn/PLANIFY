-- Seed data for notificaciones app
-- Requires alertas and users seeds first.
BEGIN;

INSERT INTO notificaciones_notificacion (id, alerta_id, destinatario_id, canal, estado, intentos, error_detalle, tarea_id, fecha_creacion, fecha_envio)
VALUES
(1, 1, 8, 'APP', 'PENDIENTE', 0, '', NULL, '2026-06-01 15:10:00', NULL),
(2, 2, 9, 'EMAIL', 'PENDIENTE', 0, '', NULL, '2026-06-01 15:15:00', NULL),
(3, 3, 10, 'SMS', 'ENVIADA', 1, '', 'task-3', '2026-06-01 15:20:00', '2026-06-01 15:25:00'),
(4, 4, 8, 'APP', 'PENDIENTE', 0, '', NULL, '2026-06-01 15:30:00', NULL),
(5, 5, 9, 'EMAIL', 'PENDIENTE', 0, '', NULL, '2026-06-01 15:35:00', NULL);

-- MODIFICACIÓN: las filas de arriba se insertan con id EXPLÍCITO vía SQL
-- crudo, sin pasar por el ORM de Django -- eso significa que la secuencia
-- (SERIAL) de cada tabla NUNCA se entera de que esos ids ya están usados.
-- Sin este bloque, el primer INSERT hecho luego por Django (crear un
-- registro real desde la API) intenta reusar id=1 y choca con la fila
-- sembrada -> IntegrityError 'duplicate key value violates unique
-- constraint' (el frontend lo muestra como "El registro entra en
-- conflicto con datos existentes"). Se sincroniza cada secuencia al
-- máximo id realmente insertado antes de aplicar el seed a otra base.

SELECT setval(pg_get_serial_sequence('notificaciones_notificacion', 'id'), COALESCE((SELECT MAX(id) FROM notificaciones_notificacion), 1), true);

COMMIT;
