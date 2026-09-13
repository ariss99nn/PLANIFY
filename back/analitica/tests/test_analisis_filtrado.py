# analitica/tests/test_analisis_filtrado.py
from django.test import TestCase
from rest_framework.test import APIClient

from users.tests.factories import make_coordinador, make_docente as make_user_docente, get_auth_header
from ficha.tests.factories import make_ficha
from docentes.tests.factories import make_docente
from aulas.tests import make_aula
from bhorario.tests.factories import make_bloque

BASE = '/api/analitica'


class AnalisisFiltradoViewTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.coord = make_coordinador(email='coord_filtro@t.com')
        self.docente_user = make_user_docente(email='doc_filtro@t.com')
        self.ficha = make_ficha()
        self.docente = make_docente(email='doc_analizado@t.com')
        self.aula = make_aula()
        make_bloque(ficha=self.ficha, docente=self.docente, aula=self.aula)

    def test_sin_filtro_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BASE}/analisis/', **headers)
        self.assertEqual(r.status_code, 400)

    def test_dos_filtros_a_la_vez_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(
            f'{BASE}/analisis/?ficha={self.ficha.id}&docente={self.docente.id}',
            **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_analiza_ficha(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BASE}/analisis/?ficha={self.ficha.id}', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['tipo'], 'ficha')
        self.assertEqual(r.data['bloques_horario'], 1)

    def test_analiza_docente(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BASE}/analisis/?docente={self.docente.id}', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['tipo'], 'docente')
        self.assertIn('esta_sobrecargado', r.data)

    def test_analiza_aula(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BASE}/analisis/?aula={self.aula.id}', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['tipo'], 'aula')
        self.assertIn('ocupacion_pct', r.data)

    def test_ficha_inexistente_retorna_404(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BASE}/analisis/?ficha=999999', **headers)
        self.assertEqual(r.status_code, 404)

    def test_docente_no_puede_ver_analisis_filtrado(self):
        headers = get_auth_header(self.client, self.docente_user)
        r = self.client.get(f'{BASE}/analisis/?ficha={self.ficha.id}', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        r = self.client.get(f'{BASE}/analisis/?ficha={self.ficha.id}')
        self.assertEqual(r.status_code, 401)
