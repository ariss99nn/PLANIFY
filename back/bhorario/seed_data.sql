-- Seed data for bhorario app
-- Requires aulas, docentes, ficha, competencia seeds.
BEGIN;

INSERT INTO bhorario_bloquehorario (id, dia_semana, hora_inicio, hora_fin, jornada, es_recurrente, fecha_especifica, orden_dia, aula_id, docente_id, ficha_id, competencia_id, created_at, updated_at)
VALUES
(1, 'LUNES', '08:00:00', '10:00:00', 'MANANA', TRUE, NULL, 0, 1, 1, 1, 1, '2026-06-01 13:30:00', '2026-06-01 13:30:00'),
(2, 'MARTES', '10:00:00', '12:00:00', 'MANANA', TRUE, NULL, 1, 2, 2, 2, 2, '2026-06-01 13:35:00', '2026-06-01 13:35:00'),
(3, 'MIERCOLES', '14:00:00', '16:00:00', 'TARDE', TRUE, NULL, 2, 3, 3, 3, 3, '2026-06-01 13:40:00', '2026-06-01 13:40:00'),
(4, 'JUEVES', '16:00:00', '18:00:00', 'TARDE', TRUE, NULL, 3, 4, 4, 4, 4, '2026-06-01 13:45:00', '2026-06-01 13:45:00'),
(5, 'VIERNES', '08:00:00', '10:00:00', 'MANANA', TRUE, NULL, 4, 5, 5, 5, 5, '2026-06-01 13:50:00', '2026-06-01 13:50:00');

-- MODIFICACIÓN: las filas de arriba se insertan con id EXPLÍCITO vía SQL
-- crudo, sin pasar por el ORM de Django -- eso significa que la secuencia
-- (SERIAL) de cada tabla NUNCA se entera de que esos ids ya están usados.
-- Sin este bloque, el primer INSERT hecho luego por Django (crear un
-- registro real desde la API) intenta reusar id=1 y choca con la fila
-- sembrada -> IntegrityError 'duplicate key value violates unique
-- constraint' (el frontend lo muestra como "El registro entra en
-- conflicto con datos existentes"). Se sincroniza cada secuencia al
-- máximo id realmente insertado antes de aplicar el seed a otra base.

SELECT setval(pg_get_serial_sequence('bhorario_bloquehorario', 'id'), COALESCE((SELECT MAX(id) FROM bhorario_bloquehorario), 1), true);

COMMIT;
