# bhorario/tests/test_views.py
"""
Tests de las vistas del módulo bhorario.
URL base: /api/horarios/
"""
from datetime import time
from django.test import TestCase
from rest_framework.test import APIClient

from users.tests.factories import (
    make_coordinador, make_docente as make_user_docente,
    make_estudiante, get_auth_header,
)
from docentes.tests.factories import make_docente
from aulas.tests.factories import make_aula
from ficha.tests.factories import make_ficha
from bhorario.tests.factories import make_bloque
from bhorario.models.bloque_horario_model import BloqueHorario

H = '/api/horarios'


class BloqueHorarioListViewTest(TestCase):

    def setUp(self):
        self.client     = APIClient()
        self.coord      = make_coordinador(email='coord_hl@t.com')
        self.docente    = make_docente(email='doc_hl@t.com')
        self.otro_doc   = make_docente(email='otro_hl@t.com')
        self.estudiante = make_estudiante(email='est_hl@t.com')
        self.bloque_doc = make_bloque(docente=self.docente)
        self.bloque_otro = make_bloque(
            docente=self.otro_doc,
            dia=BloqueHorario.DiaSemana.MARTES,
        )

    def test_coordinador_ve_todos_los_bloques(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{H}/', **headers)
        self.assertEqual(r.status_code, 200)
        ids = [b['id'] for b in r.data['results']]
        self.assertIn(self.bloque_doc.pk,  ids)
        self.assertIn(self.bloque_otro.pk, ids)

    def test_docente_ve_solo_sus_bloques(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.get(f'{H}/', **headers)
        self.assertEqual(r.status_code, 200)
        ids = [b['id'] for b in r.data['results']]
        self.assertIn(self.bloque_doc.pk,   ids)
        self.assertNotIn(self.bloque_otro.pk, ids)

    def test_estudiante_ve_bloques_de_su_ficha(self):
        ficha = make_ficha()
        bloque_ficha = make_bloque(
            ficha=ficha, dia=BloqueHorario.DiaSemana.JUEVES
        )
        from ficha.tests.factories import make_ficha_estudiante
        make_ficha_estudiante(ficha=ficha, estudiante=self.estudiante)
        headers = get_auth_header(self.client, self.estudiante)
        r = self.client.get(f'{H}/', **headers)
        self.assertEqual(r.status_code, 200)
        ids = [b['id'] for b in r.data['results']]
        self.assertIn(bloque_ficha.pk, ids)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(self.client.get(f'{H}/').status_code, 401)


class BloqueHorarioCreateViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_hc@t.com')
        self.docente = make_docente(email='doc_hc@t.com')
        self.aula    = make_aula()
        self.ficha   = make_ficha()

    def test_coordinador_crea_bloque(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{H}/create/', {
            'dia_semana':  BloqueHorario.DiaSemana.MARTES,
            'hora_inicio': '14:00',
            'hora_fin':    '16:00',
            'jornada':     BloqueHorario.Jornada.TARDE,
            'aula':        self.aula.pk,
            'docente':     self.docente.pk,
            'ficha':       self.ficha.pk,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)

    def test_docente_no_puede_crear_bloque(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.post(f'{H}/create/', {
            'dia_semana':  BloqueHorario.DiaSemana.JUEVES,
            'hora_inicio': '06:00',
            'hora_fin':    '08:00',
            'jornada':     BloqueHorario.Jornada.MANANA,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_colision_docente_retorna_400(self):
        # Crear bloque que ocupa el slot
        make_bloque(
            docente=self.docente,
            dia=BloqueHorario.DiaSemana.VIERNES,
            hora_inicio=time(8, 0), hora_fin=time(10, 0),
        )
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{H}/create/', {
            'dia_semana':  BloqueHorario.DiaSemana.VIERNES,
            'hora_inicio': '08:30',
            'hora_fin':    '10:30',
            'jornada':     BloqueHorario.Jornada.MANANA,
            'docente':     self.docente.pk,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_hora_fin_anterior_inicio_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{H}/create/', {
            'dia_semana':  BloqueHorario.DiaSemana.LUNES,
            'hora_inicio': '10:00',
            'hora_fin':    '08:00',
            'jornada':     BloqueHorario.Jornada.MANANA,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_sin_autenticacion_retorna_401(self):
        r = self.client.post(f'{H}/create/', {}, format='json')
        self.assertEqual(r.status_code, 401)


class BloqueHorarioDetailViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_hd@t.com')
        self.bloque  = make_bloque()

    def test_coordinador_ve_detalle(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{H}/{self.bloque.pk}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_inexistente_retorna_404(self):
        headers = get_auth_header(self.client, self.coord)
        self.assertEqual(
            self.client.get(f'{H}/99999/', **headers).status_code, 404
        )

    def test_coordinador_actualiza_bloque(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{H}/{self.bloque.pk}/update/',
            {'jornada': BloqueHorario.Jornada.TARDE},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)

    def test_coordinador_elimina_bloque(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(f'{H}/{self.bloque.pk}/delete/', **headers)
        self.assertEqual(r.status_code, 204)
        self.assertFalse(
            BloqueHorario.objects.filter(pk=self.bloque.pk).exists()
        )


class HorarioSemanalViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_sem@t.com')
        self.docente = make_docente(email='doc_sem@t.com')
        self.ficha   = make_ficha()
        make_bloque(
            docente=self.docente, ficha=self.ficha,
            dia=BloqueHorario.DiaSemana.LUNES,
        )

    def test_coordinador_ve_horario_semanal_de_ficha(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(
            f'{H}/semanal/?ficha={self.ficha.pk}', **headers
        )
        self.assertEqual(r.status_code, 200)

    def test_docente_ve_su_horario_semanal(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.get(f'{H}/semanal/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(
            self.client.get(f'{H}/semanal/').status_code, 401
        )