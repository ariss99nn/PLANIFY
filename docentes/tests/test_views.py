# docentes/tests/test_views.py
"""
Tests de las vistas del módulo docentes.
URL base: /api/docentes/
"""
from datetime import date, time
from django.test import TestCase
from rest_framework.test import APIClient

from users.tests.factories import (
    make_coordinador, make_docente as make_user_docente,
    make_estudiante, get_auth_header,
)
from docentes.tests.factories import make_docente, make_docente_user
from docentes.models.docente_model import Docente
from docentes.models.docente_habilitacion_model import HabilitacionDocente
from docentes.models.docente_disponibilidad_model import Disponibilidad
from competencia.tests.factories import make_asignatura

D = '/api/docentes'


class DocenteListViewTest(TestCase):

    def setUp(self):
        self.client     = APIClient()
        self.coord      = make_coordinador(email='coord_dl@t.com')
        self.admin      = make_coordinador(email='admin_dl@t.com')
        self.docente    = make_docente(email='doc_dl@t.com')
        self.estudiante = make_estudiante(email='est_dl@t.com')
        make_docente(email='otro_dl@t.com')

    def test_coordinador_lista_todos(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{D}/', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertIn('results', r.data)

    def test_docente_no_puede_listar(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.get(f'{D}/', **headers)
        self.assertEqual(r.status_code, 403)

    def test_estudiante_no_puede_listar(self):
        headers = get_auth_header(self.client, self.estudiante)
        r = self.client.get(f'{D}/', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(self.client.get(f'{D}/').status_code, 401)

    def test_paginacion_presente(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{D}/', **headers)
        self.assertIn('count',   r.data)
        self.assertIn('results', r.data)

    def test_respuesta_no_incluye_password(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{D}/', **headers)
        for d in r.data.get('results', []):
            self.assertNotIn('password', d)
            self.assertNotIn('password', d.get('user', {}))


class DocenteCreateViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_dc@t.com')
        self.docente = make_docente(email='doc_dc@t.com')

    def test_coordinador_crea_docente(self):
        user = make_docente_user(email='nuevo_dc@t.com')
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{D}/create/', {
            'user_id': user.pk,
            'especialidad': 'Historia',
            'horas_max_semanales': 18,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)

    def test_docente_no_puede_crear(self):
        user = make_docente_user(email='nuevo_dc2@t.com')
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.post(f'{D}/create/', {
            'user_id': user.pk,
            'especialidad': 'Arte',
            'horas_max_semanales': 10,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_user_con_perfil_existente_retorna_400(self):
        user = make_docente_user(email='ya_existe@t.com')
        make_docente(user=user)
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{D}/create/', {
            'user_id': user.pk,
            'especialidad': 'Fisica',
            'horas_max_semanales': 20,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_horas_max_cero_invalidas(self):
        user = make_docente_user(email='horas0@t.com')
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{D}/create/', {
            'user_id': user.pk,
            'especialidad': 'Música',
            'horas_max_semanales': 0,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)


class DocenteDetailViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_dd@t.com')
        self.docente = make_docente(email='doc_dd@t.com')

    def test_coordinador_ve_detalle(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{D}/{self.docente.pk}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_inexistente_retorna_404(self):
        headers = get_auth_header(self.client, self.coord)
        self.assertEqual(
            self.client.get(f'{D}/99999/', **headers).status_code, 404
        )

    def test_docente_no_puede_ver_detalle(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.get(f'{D}/{self.docente.pk}/', **headers)
        self.assertEqual(r.status_code, 403)


class DisponibilidadViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_disp@t.com')
        self.docente = make_docente(email='doc_disp@t.com')

    def test_coordinador_lista_disponibilidades(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(
            f'{D}/{self.docente.pk}/disponibilidad/', **headers
        )
        self.assertEqual(r.status_code, 200)

    def test_coordinador_crea_disponibilidad(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(
            f'{D}/{self.docente.pk}/disponibilidad/',
            {
                'dia_semana':  Disponibilidad.DiaSemana.LUNES,
                'hora_inicio': '06:00',
                'hora_fin':    '08:00',
                'disponible':  False,
                'motivo':      'Compromisos personales',
                'tipo_restriccion': Disponibilidad.TipoRestriccion.PERMANENTE,
            },
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 201)

    def test_no_disponible_sin_motivo_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(
            f'{D}/{self.docente.pk}/disponibilidad/',
            {
                'dia_semana':  Disponibilidad.DiaSemana.MARTES,
                'hora_inicio': '06:00',
                'hora_fin':    '08:00',
                'disponible':  False,
                'motivo':      '',
                'tipo_restriccion': Disponibilidad.TipoRestriccion.PERMANENTE,
            },
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_docente_no_puede_crear_disponibilidad(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.post(
            f'{D}/{self.docente.pk}/disponibilidad/',
            {
                'dia_semana':  Disponibilidad.DiaSemana.LUNES,
                'hora_inicio': '06:00',
                'hora_fin':    '08:00',
                'disponible':  True,
                'tipo_restriccion': Disponibilidad.TipoRestriccion.PERMANENTE,
            },
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 403)


class HabilitacionViewTest(TestCase):

    def setUp(self):
        self.client     = APIClient()
        self.coord      = make_coordinador(email='coord_hab@t.com')
        self.docente    = make_docente(email='doc_hab@t.com')
        self.asignatura = make_asignatura()

    def test_coordinador_lista_habilitaciones(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{D}/habilitaciones/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_coordinador_crea_habilitacion_asignatura(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{D}/habilitaciones/', {
            'docente':     self.docente.pk,
            'nivel':       HabilitacionDocente.Nivel.ASIGNATURA,
            'asignatura':  self.asignatura.pk,
            'fecha_desde': '2024-01-01',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)

    def test_docente_no_puede_crear_habilitacion(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.post(f'{D}/habilitaciones/', {
            'docente':     self.docente.pk,
            'nivel':       HabilitacionDocente.Nivel.ASIGNATURA,
            'asignatura':  self.asignatura.pk,
            'fecha_desde': '2024-01-01',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_fecha_desde_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{D}/habilitaciones/', {
            'docente':    self.docente.pk,
            'nivel':      HabilitacionDocente.Nivel.ASIGNATURA,
            'asignatura': self.asignatura.pk,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)