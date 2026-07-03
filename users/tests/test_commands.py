# users/tests/test_commands.py
"""
Tests para management commands de users.
"""
from io import StringIO
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from users.models.user import User
from users.tests.factories import make_user, make_docente, make_coordinador


class RestoreCoordinatorCommandTest(TestCase):

    def test_restaura_usuario_existente_como_coordinador(self):
        user = make_docente(email='restaurar@test.com', estado=False)
        out = StringIO()

        call_command('restore_coordinator', 'restaurar@test.com', stdout=out)

        user.refresh_from_db()
        self.assertEqual(user.rol, User.Rol.COORDINADOR)
        self.assertTrue(user.is_active)
        self.assertIn('ahora es COORDINADOR activo', out.getvalue())

    def test_usuario_ya_coordinador_activo_no_hace_cambios(self):
        user = make_coordinador(email='yacoord@test.com', estado=True)
        out = StringIO()

        call_command('restore_coordinator', 'yacoord@test.com', stdout=out)

        self.assertIn('No se realizaron cambios', out.getvalue())

    def test_email_inexistente_lanza_command_error(self):
        with self.assertRaises(CommandError):
            call_command('restore_coordinator', 'noexiste@test.com')

    def test_email_case_insensitive(self):
        make_docente(email='casecoord@test.com', estado=False)
        out = StringIO()

        call_command('restore_coordinator', 'CASECOORD@TEST.COM', stdout=out)

        user = User.objects.get(email='casecoord@test.com')
        self.assertEqual(user.rol, User.Rol.COORDINADOR)