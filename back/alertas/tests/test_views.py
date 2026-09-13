# alertas/tests/test_views.py
"""
Tests de las vistas del módulo alertas.
URL base: /api/alertas/
"""
from django.test import TestCase
from rest_framework.test import APIClient
from unittest.mock import patch

from alertas.models.alerta_model import Alerta
from users.tests.factories import (
    make_coordinador, make_docente, make_estudiante, get_auth_header,
)

A = '/api/alertas'


def _crear_alerta_app(destinatario=None, tipo=Alerta.TipoAlerta.DISPONIBILIDAD):
    if destinatario is None:
        destinatario = make_docente(
            email=f'dest_av_{Alerta.objects.count()}@t.com'
        )
    return Alerta.objects.create(
        tipo=tipo,
        descripcion='Test',
        formato_alerta=Alerta.FormatoAlerta.APP,
        destinatario=destinatario,
    )


class AlertaListViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_av@t.com')
        self.docente = make_docente(email='doc_av@t.com')
        self.est     = make_estudiante(email='est_av@t.com')
        self.otro    = make_docente(email='otro_av@t.com')
        # Alertas para self.docente y self.otro
        self.alerta_doc  = _crear_alerta_app(destinatario=self.docente)
        self.alerta_otro = _crear_alerta_app(destinatario=self.otro)

    def test_coordinador_ve_todas_las_alertas(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{A}/', **headers)
        self.assertEqual(r.status_code, 200)
        ids = [a['id'] for a in r.data['results']]
        self.assertIn(self.alerta_doc.pk,  ids)
        self.assertIn(self.alerta_otro.pk, ids)

    def test_docente_ve_solo_sus_alertas(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.get(f'{A}/', **headers)
        self.assertEqual(r.status_code, 200)
        ids = [a['id'] for a in r.data['results']]
        self.assertIn(self.alerta_doc.pk,    ids)
        self.assertNotIn(self.alerta_otro.pk, ids)

    def test_docente_cuenta_correcta(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.get(f'{A}/', **headers)
        self.assertEqual(r.data['count'], 1)

    def test_estudiante_ve_sus_alertas(self):
        alerta_est = _crear_alerta_app(destinatario=self.est)
        headers = get_auth_header(self.client, self.est)
        r = self.client.get(f'{A}/', **headers)
        self.assertEqual(r.status_code, 200)
        ids = [a['id'] for a in r.data['results']]
        self.assertIn(alerta_est.pk, ids)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(self.client.get(f'{A}/').status_code, 401)

    def test_filtro_estado_pendiente(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{A}/?estado=PENDIENTE', **headers)
        self.assertEqual(r.status_code, 200)
        for a in r.data['results']:
            self.assertEqual(a['estado'], Alerta.EstadoAlerta.PENDIENTE)


class AlertaUpdateViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_au@t.com')
        self.docente = make_docente(email='doc_au@t.com')
        self.otro    = make_docente(email='otro_au@t.com')
        self.alerta  = _crear_alerta_app(destinatario=self.docente)
        self.alerta_otro = _crear_alerta_app(destinatario=self.otro)

    def test_coordinador_puede_actualizar_cualquier_alerta(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{A}/{self.alerta.pk}/update/',
            {'estado': Alerta.EstadoAlerta.ENVIADA},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)

    def test_docente_marca_su_alerta_como_leida(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.patch(
            f'{A}/{self.alerta.pk}/update/',
            {'estado': Alerta.EstadoAlerta.LEIDA},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)
        self.alerta.refresh_from_db()
        self.assertEqual(self.alerta.estado, Alerta.EstadoAlerta.LEIDA)

    def test_docente_no_puede_actualizar_alerta_ajena(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.patch(
            f'{A}/{self.alerta_otro.pk}/update/',
            {'estado': Alerta.EstadoAlerta.LEIDA},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        r = self.client.patch(
            f'{A}/{self.alerta.pk}/update/',
            {'estado': Alerta.EstadoAlerta.LEIDA},
            format='json',
        )
        self.assertEqual(r.status_code, 401)

    def test_inexistente_retorna_404(self):
        headers = get_auth_header(self.client, self.coord)
        self.assertEqual(
            self.client.patch(
                f'{A}/99999/update/',
                {'estado': Alerta.EstadoAlerta.LEIDA},
                format='json', **headers,
            ).status_code,
            404,
        )