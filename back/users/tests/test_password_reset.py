"""
users/tests/test_password_reset.py
"""
from unittest.mock import patch
from django.test import TestCase
from rest_framework.test import APIClient
from users.tests.factories import make_user, make_password_reset

BASE = '/api'


class PasswordResetFlowTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = make_user(email='reset@test.com')

    @patch('users.serializers.auth.password_reset_serializer.send_password_reset_email')
    def test_solicitar_reset_email_valido(self, mock_email):
        r = self.client.post(
            f'{BASE}/auth/password-reset/', {'email': 'reset@test.com'}, format='json'
        )
        self.assertEqual(r.status_code, 200)
        mock_email.assert_called_once()

    @patch('users.serializers.auth.password_reset_serializer.send_password_reset_email')
    def test_solicitar_reset_email_inexistente_mismo_status(self, mock_email):
        """Por seguridad no se revela si el email existe."""
        r = self.client.post(
            f'{BASE}/auth/password-reset/', {'email': 'noexiste@test.com'}, format='json'
        )
        self.assertEqual(r.status_code, 200)
        mock_email.assert_not_called()

    def test_confirmar_reset_token_valido(self):
        reset = make_password_reset(self.user)
        r = self.client.post(f'{BASE}/auth/password-reset/confirm/', {
            'email': self.user.email, 'code': reset.code,
            'password': 'NuevoPass123!',
        }, format='json')
        self.assertEqual(r.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NuevoPass123!'))

    def test_confirmar_reset_token_expirado(self):
        reset = make_password_reset(self.user, expired=True)
        r = self.client.post(f'{BASE}/auth/password-reset/confirm/', {
            'email': self.user.email, 'code': reset.code,
            'password': 'NuevoPass123!',
        }, format='json')
        self.assertEqual(r.status_code, 400)

    def test_confirmar_reset_token_ya_usado(self):
        reset = make_password_reset(self.user, used=True)
        r = self.client.post(f'{BASE}/auth/password-reset/confirm/', {
            'email': self.user.email, 'code': reset.code,
            'password': 'NuevoPass123!',
        }, format='json')
        self.assertEqual(r.status_code, 400)

    def test_confirmar_reset_password_debil(self):
        reset = make_password_reset(self.user)
        r = self.client.post(f'{BASE}/auth/password-reset/confirm/', {
            'email': self.user.email, 'code': reset.code,
            'password': '123',
        }, format='json')
        self.assertEqual(r.status_code, 400)