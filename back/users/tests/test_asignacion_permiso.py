# users/tests/test_asignacion_permiso.py
"""
Tests del panel de asignación de permisos temporales:
- Modelo AsignacionPermiso (validación, revocar()).
- Serializers (creación otorga el Permission real + email + Novedad).
- Vistas (permisos por rol, revocación manual).
- Management command de revocación automática (vencidos).
"""
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from reportes.models.novedad_model import Novedad
from users.models.user import User
from users.models.asignacion_permiso import AsignacionPermiso
from users.tests.factories import (
    make_coordinador, make_administrativo, make_docente, make_estudiante,
    get_auth_header,
)

BASE = '/api/users/permisos-temporales'


def _permiso(codename='ver_estudiantes'):
    ct = ContentType.objects.get_for_model(User)
    return Permission.objects.get(content_type=ct, codename=codename)


def _futuro(**kwargs):
    return timezone.now() + timedelta(**kwargs)


# ──────────────────────────────────────────────────────────────────────────────
class AsignacionPermisoModelTest(TestCase):

    def setUp(self):
        self.coord = make_coordinador(email='coordm@test.com')
        self.docente = make_docente(email='docm@test.com')

    def test_crear_asignacion_valida(self):
        asignacion = AsignacionPermiso.objects.create(
            usuario=self.docente,
            permiso=_permiso(),
            motivo='Vocero de la ficha 123456',
            asignado_por=self.coord,
            fecha_expiracion=_futuro(days=1),
        )
        self.assertTrue(asignacion.activo)
        self.assertTrue(asignacion.esta_vigente)

    def test_no_puede_asignarse_a_si_mismo(self):
        with self.assertRaises(ValidationError):
            AsignacionPermiso.objects.create(
                usuario=self.coord,
                permiso=_permiso(),
                motivo='intento',
                asignado_por=self.coord,
                fecha_expiracion=_futuro(days=1),
            )

    def test_fecha_expiracion_en_el_pasado_invalida(self):
        with self.assertRaises(ValidationError):
            AsignacionPermiso.objects.create(
                usuario=self.docente,
                permiso=_permiso(),
                motivo='intento',
                asignado_por=self.coord,
                fecha_expiracion=_futuro(days=-1),
            )

    def test_revocar_quita_el_permiso_real_y_marca_registro(self):
        asignacion = AsignacionPermiso.objects.create(
            usuario=self.docente,
            permiso=_permiso(),
            motivo='caso especial',
            asignado_por=self.coord,
            fecha_expiracion=_futuro(days=1),
        )
        self.docente.user_permissions.add(asignacion.permiso)
        # OJO: user.has_perm() cachea el set de permisos en la instancia
        # (_perm_cache) -- no se re-evalúa solo al hacer refresh_from_db().
        # Por eso se verifica el M2M directo en vez de has_perm() aquí.
        self.assertTrue(
            self.docente.user_permissions.filter(pk=asignacion.permiso.pk).exists()
        )

        asignacion.revocar(usuario=self.coord)

        asignacion.refresh_from_db()
        self.assertFalse(asignacion.activo)
        self.assertIsNotNone(asignacion.revocado_en)
        self.assertEqual(asignacion.revocado_por, self.coord)
        self.assertFalse(
            self.docente.user_permissions.filter(pk=asignacion.permiso.pk).exists()
        )

    def test_revocar_dos_veces_es_no_op(self):
        asignacion = AsignacionPermiso.objects.create(
            usuario=self.docente,
            permiso=_permiso(),
            motivo='caso especial',
            asignado_por=self.coord,
            fecha_expiracion=_futuro(days=1),
        )
        asignacion.revocar(usuario=self.coord)
        revocado_en_1 = asignacion.revocado_en
        asignacion.revocar(usuario=self.coord)
        self.assertEqual(asignacion.revocado_en, revocado_en_1)


# ──────────────────────────────────────────────────────────────────────────────
class PermisosAsignablesViewTest(TestCase):
    """GET /api/users/permisos-disponibles/ -- para poblar el selector del frontend."""

    def setUp(self):
        self.client = APIClient()
        self.coord = make_coordinador(email='coordpa@test.com')
        self.docente = make_docente(email='docpa@test.com')

    def test_coordinador_ve_solo_los_permisos_curados(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get('/api/users/permisos-disponibles/', **headers)
        self.assertEqual(r.status_code, 200)

        codenames_esperados = {c for c, _ in User._meta.permissions}
        codenames_recibidos = {p['codename'] for p in r.data}
        self.assertEqual(codenames_esperados, codenames_recibidos)
        # No debe filtrarse ningún permiso de otro modelo (add_logentry, etc.)
        self.assertEqual(len(r.data), len(codenames_esperados))

    def test_docente_no_puede_ver_permisos_disponibles(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.get('/api/users/permisos-disponibles/', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        r = self.client.get('/api/users/permisos-disponibles/')
        self.assertEqual(r.status_code, 401)


# ──────────────────────────────────────────────────────────────────────────────
class AsignacionPermisoCreateViewTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.coord = make_coordinador(email='coordc@test.com')
        self.admin = make_administrativo(email='adminc@test.com')
        self.docente = make_docente(email='docc@test.com')
        self.estudiante = make_estudiante(email='estc@test.com')

    @patch('users.serializers.asignacion_permiso_serializer.send_permiso_asignado_email')
    def test_coordinador_asigna_permiso(self, mock_email):
        headers = get_auth_header(self.client, self.coord)
        # send_permiso_asignado_email se dispara dentro de
        # transaction.on_commit(), que TestCase no ejecuta a menos que
        # se capture explícitamente (mismo patrón que test_auth_views.py).
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.post(f'{BASE}/', {
                'usuario': self.docente.pk,
                'permiso': _permiso().pk,
                'motivo': 'Vocero de la ficha 123456',
                'fecha_expiracion': _futuro(days=2).isoformat(),
            }, format='json', **headers)
        self.assertEqual(r.status_code, 201)

        docente_fresco = User.objects.get(pk=self.docente.pk)
        self.assertTrue(docente_fresco.has_perm('users.ver_estudiantes'))
        mock_email.assert_called_once()

        self.assertTrue(
            Novedad.objects.filter(tipo=Novedad.Tipo.PERMISO_ASIGNADO).exists()
        )

    @patch('users.serializers.asignacion_permiso_serializer.send_permiso_asignado_email')
    def test_administrativo_asigna_permiso(self, mock_email):
        headers = get_auth_header(self.client, self.admin)
        r = self.client.post(f'{BASE}/', {
            'usuario': self.estudiante.pk,
            'permiso': _permiso().pk,
            'motivo': 'Caso especial',
            'fecha_expiracion': _futuro(days=1).isoformat(),
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)

    def test_docente_no_puede_asignar(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.post(f'{BASE}/', {
            'usuario': self.estudiante.pk,
            'permiso': _permiso().pk,
            'motivo': 'intento',
            'fecha_expiracion': _futuro(days=1).isoformat(),
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_no_puede_asignarse_a_si_mismo_via_api(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{BASE}/', {
            'usuario': self.coord.pk,
            'permiso': _permiso().pk,
            'motivo': 'intento',
            'fecha_expiracion': _futuro(days=1).isoformat(),
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_fecha_pasada_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{BASE}/', {
            'usuario': self.docente.pk,
            'permiso': _permiso().pk,
            'motivo': 'intento',
            'fecha_expiracion': _futuro(days=-1).isoformat(),
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_permiso_no_curado_es_rechazado(self):
        """Solo se pueden asignar los permisos de User.Meta.permissions."""
        ct = ContentType.objects.get_for_model(User)
        permiso_no_curado = Permission.objects.filter(content_type=ct).exclude(
            codename__in=[c for c, _ in User._meta.permissions]
        ).first()
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{BASE}/', {
            'usuario': self.docente.pk,
            'permiso': permiso_no_curado.pk,
            'motivo': 'intento',
            'fecha_expiracion': _futuro(days=1).isoformat(),
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_motivo_vacio_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{BASE}/', {
            'usuario': self.docente.pk,
            'permiso': _permiso().pk,
            'motivo': '   ',
            'fecha_expiracion': _futuro(days=1).isoformat(),
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_sin_autenticacion_retorna_401(self):
        r = self.client.post(f'{BASE}/', {
            'usuario': self.docente.pk,
            'permiso': _permiso().pk,
            'motivo': 'intento',
            'fecha_expiracion': _futuro(days=1).isoformat(),
        }, format='json')
        self.assertEqual(r.status_code, 401)

    @patch('users.serializers.asignacion_permiso_serializer.send_permiso_asignado_email')
    def test_coordinador_lista_asignaciones(self, mock_email):
        headers = get_auth_header(self.client, self.coord)
        self.client.post(f'{BASE}/', {
            'usuario': self.docente.pk,
            'permiso': _permiso().pk,
            'motivo': 'caso especial',
            'fecha_expiracion': _futuro(days=1).isoformat(),
        }, format='json', **headers)

        r = self.client.get(f'{BASE}/', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data), 1)
        self.assertEqual(r.data[0]['usuario_email'], self.docente.email)

    def test_docente_no_puede_listar(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.get(f'{BASE}/', **headers)
        self.assertEqual(r.status_code, 403)


# ──────────────────────────────────────────────────────────────────────────────
class AsignacionPermisoRevocarViewTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.coord = make_coordinador(email='coordr@test.com')
        self.docente = make_docente(email='docr@test.com')
        self.asignacion = AsignacionPermiso.objects.create(
            usuario=self.docente,
            permiso=_permiso(),
            motivo='caso especial',
            asignado_por=self.coord,
            fecha_expiracion=_futuro(days=1),
        )
        self.docente.user_permissions.add(self.asignacion.permiso)

    def test_coordinador_revoca_manualmente(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{BASE}/{self.asignacion.pk}/revocar/',
            {'confirmacion': True},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)
        self.docente.refresh_from_db()
        self.assertFalse(self.docente.has_perm('users.ver_estudiantes'))

    def test_sin_confirmacion_no_revoca(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{BASE}/{self.asignacion.pk}/revocar/',
            {'confirmacion': False},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_revocar_dos_veces_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        self.client.patch(
            f'{BASE}/{self.asignacion.pk}/revocar/',
            {'confirmacion': True},
            format='json', **headers,
        )
        r = self.client.patch(
            f'{BASE}/{self.asignacion.pk}/revocar/',
            {'confirmacion': True},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_asignacion_inexistente_retorna_404(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{BASE}/99999/revocar/',
            {'confirmacion': True},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 404)


# ──────────────────────────────────────────────────────────────────────────────
class RevocarPermisosExpiradosCommandTest(TestCase):

    def setUp(self):
        self.coord = make_coordinador(email='coordcmd@test.com')
        self.docente = make_docente(email='doccmd@test.com')

    def test_revoca_solo_las_vencidas(self):
        vencida = AsignacionPermiso.objects.create(
            usuario=self.docente,
            permiso=_permiso('ver_estudiantes'),
            motivo='vencida',
            asignado_por=self.coord,
            fecha_expiracion=_futuro(days=1),
        )
        # Se fuerza la fecha al pasado sin re-disparar full_clean().
        AsignacionPermiso.objects.filter(pk=vencida.pk).update(
            fecha_expiracion=_futuro(minutes=-5)
        )
        self.docente.user_permissions.add(vencida.permiso)

        vigente = AsignacionPermiso.objects.create(
            usuario=self.docente,
            permiso=_permiso('ver_horarios'),
            motivo='vigente',
            asignado_por=self.coord,
            fecha_expiracion=_futuro(days=1),
        )
        self.docente.user_permissions.add(vigente.permiso)

        call_command('revocar_permisos_expirados')

        vencida.refresh_from_db()
        vigente.refresh_from_db()
        self.docente.refresh_from_db()

        self.assertFalse(vencida.activo)
        self.assertIsNone(vencida.revocado_por)  # automática, no manual
        self.assertTrue(vigente.activo)

        self.assertFalse(self.docente.has_perm('users.ver_estudiantes'))
        self.assertTrue(self.docente.has_perm('users.ver_horarios'))
