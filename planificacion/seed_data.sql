-- Seed data for planificacion app
-- Requires ficha, competencia, docentes, and aulas/bhorario seeds.
BEGIN;

INSERT INTO planificacion_plantrimestral (id, estado, aprobado_por_id, fecha_aprobacion, motivo_rechazo, ficha_id, trimestre, fecha_inicio, fecha_fin, created_at, updated_at)
VALUES
(1, 'BORRADOR', NULL, NULL, '', 1, 1, '2026-01-15', '2026-04-15', '2026-06-01 13:55:00', '2026-06-01 13:55:00'),
(2, 'APROBADO', 2, '2026-02-01 12:00:00', '', 2, 2, '2026-02-01', '2026-05-01', '2026-06-01 14:00:00', '2026-06-01 14:00:00'),
(3, 'EN_EJECUCION', 2, '2026-03-01 12:00:00', '', 3, 1, '2026-03-01', '2026-06-01', '2026-06-01 14:05:00', '2026-06-01 14:05:00'),
(4, 'RECHAZADO', NULL, NULL, 'Faltan horas de docente.', 4, 3, '2026-04-01', '2026-07-01', '2026-06-01 14:10:00', '2026-06-01 14:10:00'),
(5, 'CERRADO', 2, '2026-05-01 12:00:00', '', 5, 1, '2026-05-01', '2026-08-01', '2026-06-01 14:15:00', '2026-06-01 14:15:00');

INSERT INTO planificacion_itemplan (id, plan_id, competencia_id, docente_id, horas_asignadas, orden, completado)
VALUES
(1, 1, 1, 1, 20, 1, FALSE),
(2, 2, 2, 2, 18, 2, TRUE),
(3, 3, 3, 3, 22, 3, FALSE),
(4, 4, 4, 4, 20, 4, FALSE),
(5, 5, 5, 5, 25, 5, TRUE);

INSERT INTO planificacion_bloquecompetencia (id, bloque_id, item_plan_id, horas_ejecutadas, observaciones, created_at)
VALUES
(1, 1, 1, 0.0, 'Bloque inicial asignado.', '2026-06-01 14:20:00'),
(2, 2, 2, 10.0, 'Avance parcial.', '2026-06-01 14:25:00'),
(3, 3, 3, 5.0, 'Inicio reciente.', '2026-06-01 14:30:00'),
(4, 4, 4, 0.0, 'Pendiente de inicio.', '2026-06-01 14:35:00'),
(5, 5, 5, 18.0, 'Avance significativo.', '2026-06-01 14:40:00');

-- MODIFICACIÓN: las filas de arriba se insertan con id EXPLÍCITO vía SQL
-- crudo, sin pasar por el ORM de Django -- eso significa que la secuencia
-- (SERIAL) de cada tabla NUNCA se entera de que esos ids ya están usados.
-- Sin este bloque, el primer INSERT hecho luego por Django (crear un
-- registro real desde la API) intenta reusar id=1 y choca con la fila
-- sembrada -> IntegrityError 'duplicate key value violates unique
-- constraint' (el frontend lo muestra como "El registro entra en
-- conflicto con datos existentes"). Se sincroniza cada secuencia al
-- máximo id realmente insertado antes de aplicar el seed a otra base.

SELECT setval(pg_get_serial_sequence('planificacion_plantrimestral', 'id'), COALESCE((SELECT MAX(id) FROM planificacion_plantrimestral), 1), true);
SELECT setval(pg_get_serial_sequence('planificacion_itemplan', 'id'), COALESCE((SELECT MAX(id) FROM planificacion_itemplan), 1), true);
SELECT setval(pg_get_serial_sequence('planificacion_bloquecompetencia', 'id'), COALESCE((SELECT MAX(id) FROM planificacion_bloquecompetencia), 1), true);

COMMIT;
