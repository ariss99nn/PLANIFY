-- Seed data for users app
-- Run this first, before other app seed files.
BEGIN;

-- MODIFICACIÓN: first_name/last_name vienen de AbstractUser (Django), no
-- se usan (el modelo usa nombre/apellido) pero la columna es NOT NULL sin
-- default a nivel de BD -- omitirlas en el INSERT crudo tumbaba el seed
-- completo en una base nueva con "null value in column first_name
-- violates not-null constraint". Mismo caso para telefono/direccion
-- (agregados en users.0006): CharField con default='' es un default de
-- Python/ORM, no de la columna SQL -- el INSERT crudo igual debe darlos.
INSERT INTO users_user (id, password, email, nombre, apellido, first_name, last_name, telefono, direccion, email_verificado, rol, is_active, is_staff, is_superuser, last_login, date_joined, fecha_creacion, fecha_modificacion)
VALUES
(1, 'pbkdf2_sha256$260000$sample$samplehash1', 'admin@example.com', 'Admin', 'Principal', '', '', '3001234567', 'Calle 10 # 5-20, Bogotá', TRUE, 'ADMINISTRATIVO', TRUE, TRUE, TRUE, NULL, '2026-06-01 09:00:00', '2026-06-01 09:00:00', '2026-06-01 09:00:00'),
(2, 'pbkdf2_sha256$260000$sample$samplehash2', 'coord@example.com', 'Coordinador', 'Central', '', '', '3007654321', 'Carrera 7 # 12-34, Bogotá', TRUE, 'COORDINADOR', TRUE, TRUE, FALSE, NULL, '2026-06-01 09:05:00', '2026-06-01 09:05:00', '2026-06-01 09:05:00'),
(3, 'pbkdf2_sha256$260000$sample$samplehash3', 'docente1@example.com', 'Docente', 'Uno', '', '', '3011111111', '', TRUE, 'DOCENTE', TRUE, FALSE, FALSE, NULL, '2026-06-01 09:10:00', '2026-06-01 09:10:00', '2026-06-01 09:10:00'),
(4, 'pbkdf2_sha256$260000$sample$samplehash4', 'docente2@example.com', 'Docente', 'Dos', '', '', '3022222222', '', TRUE, 'DOCENTE', TRUE, FALSE, FALSE, NULL, '2026-06-01 09:15:00', '2026-06-01 09:15:00', '2026-06-01 09:15:00'),
(5, 'pbkdf2_sha256$260000$sample$samplehash5', 'docente3@example.com', 'Docente', 'Tres', '', '', '', '', TRUE, 'DOCENTE', TRUE, FALSE, FALSE, NULL, '2026-06-01 09:20:00', '2026-06-01 09:20:00', '2026-06-01 09:20:00'),
(6, 'pbkdf2_sha256$260000$sample$samplehash6', 'docente4@example.com', 'Docente', 'Cuatro', '', '', '', '', TRUE, 'DOCENTE', TRUE, FALSE, FALSE, NULL, '2026-06-01 09:25:00', '2026-06-01 09:25:00', '2026-06-01 09:25:00'),
(7, 'pbkdf2_sha256$260000$sample$samplehash7', 'docente5@example.com', 'Docente', 'Cinco', '', '', '', '', TRUE, 'DOCENTE', TRUE, FALSE, FALSE, NULL, '2026-06-01 09:30:00', '2026-06-01 09:30:00', '2026-06-01 09:30:00'),
(8, 'pbkdf2_sha256$260000$sample$samplehash8', 'estudiante1@example.com', 'Estudiante', 'Uno', '', '', '3101111111', 'Calle 45 # 8-90, Bogotá', TRUE, 'ESTUDIANTE', TRUE, FALSE, FALSE, NULL, '2026-06-01 09:35:00', '2026-06-01 09:35:00', '2026-06-01 09:35:00'),
(9, 'pbkdf2_sha256$260000$sample$samplehash9', 'estudiante2@example.com', 'Estudiante', 'Dos', '', '', '', '', TRUE, 'ESTUDIANTE', TRUE, FALSE, FALSE, NULL, '2026-06-01 09:40:00', '2026-06-01 09:40:00', '2026-06-01 09:40:00'),
(10, 'pbkdf2_sha256$260000$sample$samplehash10', 'estudiante3@example.com', 'Estudiante', 'Tres', '', '', '', '', TRUE, 'ESTUDIANTE', TRUE, FALSE, FALSE, NULL, '2026-06-01 09:45:00', '2026-06-01 09:45:00', '2026-06-01 09:45:00');

INSERT INTO users_emailchangerequest (id, user_id, new_email, code, created_at, expires_at, is_used)
VALUES
(1, 1, 'admin.new@example.com', '111111', '2026-06-01 10:00:00', '2026-06-08 10:00:00', FALSE),
(2, 2, 'coord.new@example.com', '222222', '2026-06-01 10:05:00', '2026-06-08 10:05:00', FALSE),
(3, 3, 'docente1.new@example.com', '333333', '2026-06-01 10:10:00', '2026-06-08 10:10:00', FALSE),
(4, 4, 'docente2.new@example.com', '444444', '2026-06-01 10:15:00', '2026-06-08 10:15:00', FALSE),
(5, 5, 'docente3.new@example.com', '555555', '2026-06-01 10:20:00', '2026-06-08 10:20:00', FALSE);

INSERT INTO users_emailverification (id, user_id, code, created_at, expires_at, is_used, is_verified, verified_at)
VALUES
(1, 6, 'AV0001', '2026-06-01 10:30:00', '2026-06-08 10:30:00', FALSE, FALSE, NULL),
(2, 7, 'AV0002', '2026-06-01 10:35:00', '2026-06-08 10:35:00', FALSE, FALSE, NULL),
(3, 8, 'AV0003', '2026-06-01 10:40:00', '2026-06-08 10:40:00', FALSE, FALSE, NULL),
(4, 9, 'AV0004', '2026-06-01 10:45:00', '2026-06-08 10:45:00', FALSE, FALSE, NULL),
(5, 10, 'AV0005', '2026-06-01 10:50:00', '2026-06-08 10:50:00', FALSE, FALSE, NULL);

-- MODIFICACIÓN: la migración 0005 eliminó la columna `token` (se pasó a
-- `code`, consistente con EmailVerification) y el campo booleano se
-- llama `used`, no `is_used` -- este INSERT crudo seguía con el esquema
-- viejo y tumbaba el seed completo.
INSERT INTO users_passwordreset (id, user_id, code, created_at, expires_at, used)
VALUES
(1, 1, 'PR0001', '2026-06-01 11:00:00', '2026-06-08 11:00:00', FALSE),
(2, 2, 'PR0002', '2026-06-01 11:05:00', '2026-06-08 11:05:00', FALSE),
(3, 3, 'PR0003', '2026-06-01 11:10:00', '2026-06-08 11:10:00', FALSE),
(4, 4, 'PR0004', '2026-06-01 11:15:00', '2026-06-08 11:15:00', FALSE),
(5, 5, 'PR0005', '2026-06-01 11:20:00', '2026-06-08 11:20:00', FALSE);

-- Asignaciones de permisos temporales (panel de casos especiales/fortuitos,
-- ver users/models/asignacion_permiso.py). 100 filas variadas: la ~1/3 parte
-- vigente, ~1/3 vencida pero aún sin procesar por el cron de revocación
-- automática (revocar_permisos_expirados), y ~1/3 revocada manualmente antes
-- de vencer. Los permisos se resuelven por codename vía subquery -- el id de
-- auth_permission NO es estable entre entornos (Django lo autogenera).
INSERT INTO users_asignacionpermiso (
    id, usuario_id, permiso_id, motivo, asignado_por_id,
    fecha_asignacion, fecha_expiracion,
    activo, revocado_en, revocado_por_id
)
SELECT
    n,
    usuarios[1 + (n % array_length(usuarios, 1))],
    (SELECT id FROM auth_permission
       WHERE codename = codenames[1 + (n % array_length(codenames, 1))]
         AND content_type_id = (
             SELECT id FROM django_content_type
             WHERE app_label = 'users' AND model = 'user'
         )),
    motivos[1 + (n % array_length(motivos, 1))] || ' (caso #' || n || ')',
    asignadores[1 + (n % array_length(asignadores, 1))],
    TIMESTAMP '2026-05-01 08:00:00' + (n || ' hours')::interval,
    CASE (n % 3)
        WHEN 0 THEN TIMESTAMP '2026-05-01 08:00:00' + (n || ' hours')::interval - INTERVAL '2 days'
        WHEN 1 THEN TIMESTAMP '2026-08-01 08:00:00' + (n || ' hours')::interval
        ELSE        TIMESTAMP '2026-07-01 08:00:00' + (n || ' hours')::interval
    END,
    CASE WHEN (n % 3) = 2 THEN FALSE ELSE TRUE END,
    CASE WHEN (n % 3) = 2
         THEN TIMESTAMP '2026-06-15 08:00:00' + (n || ' hours')::interval
         ELSE NULL END,
    CASE WHEN (n % 3) = 2
         THEN asignadores[1 + (n % array_length(asignadores, 1))]
         ELSE NULL END
FROM generate_series(1, 100) AS n,
     LATERAL (SELECT ARRAY[3,4,5,6,7,8,9,10]) AS t1(usuarios),
     LATERAL (SELECT ARRAY[
        'ver_estudiantes', 'ver_docentes', 'ver_administrativos', 'ver_coordinadores',
        'ver_horarios', 'crear_usuarios', 'editar_usuarios', 'desactivar_usuarios',
        'eliminar_usuarios', 'gestionar_permisos', 'gestionar_roles'
     ]) AS t2(codenames),
     LATERAL (SELECT ARRAY[
        'Vocero de ficha durante ausencia del jefe de grupo',
        'Cobertura temporal de coordinación por incapacidad',
        'Apoyo puntual en proceso de admisión',
        'Suplencia de docente titular',
        'Caso especial autorizado por dirección',
        'Acceso temporal para auditoría interna',
        'Representación estudiantil en comité',
        'Cobertura de fin de trimestre'
     ]) AS t3(motivos),
     LATERAL (SELECT ARRAY[1,2]) AS t4(asignadores);

-- MODIFICACIÓN: las filas de arriba se insertan con id EXPLÍCITO vía SQL
-- crudo, sin pasar por el ORM de Django -- eso significa que la secuencia
-- (SERIAL) de cada tabla NUNCA se entera de que esos ids ya están usados.
-- Sin este bloque, el primer INSERT hecho luego por Django (crear un
-- registro real desde la API) intenta reusar id=1 y choca con la fila
-- sembrada -> IntegrityError 'duplicate key value violates unique
-- constraint' (el frontend lo muestra como "El registro entra en
-- conflicto con datos existentes"). Se sincroniza cada secuencia al
-- máximo id realmente insertado antes de aplicar el seed a otra base.

SELECT setval(pg_get_serial_sequence('users_user', 'id'), COALESCE((SELECT MAX(id) FROM users_user), 1), true);
SELECT setval(pg_get_serial_sequence('users_emailchangerequest', 'id'), COALESCE((SELECT MAX(id) FROM users_emailchangerequest), 1), true);
SELECT setval(pg_get_serial_sequence('users_emailverification', 'id'), COALESCE((SELECT MAX(id) FROM users_emailverification), 1), true);
SELECT setval(pg_get_serial_sequence('users_passwordreset', 'id'), COALESCE((SELECT MAX(id) FROM users_passwordreset), 1), true);
SELECT setval(pg_get_serial_sequence('users_asignacionpermiso', 'id'), COALESCE((SELECT MAX(id) FROM users_asignacionpermiso), 1), true);

COMMIT;
