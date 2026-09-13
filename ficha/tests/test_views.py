# ficha/tests/test_views.py
"""
Tests de las vistas del módulo ficha.

CORRECCIONES:
- URL base /api/fichas/ (sin /v1/).
- jefe_grupo es FK a Docente, no a User.
- FichaEstudiante.es_cadena debe coincidir con ficha.cadena_formacion.
- Estudiantes acceden a /api/fichas/ pero solo ven su propia ficha.
- DOCENTE ve fichas donde es jefe_grupo (necesita perfil Docente).
"""
from datetime import date
from django.test import TestCase
from rest_framework.test import APIClient

from users.tests.factories import (
    make_coordinador, make_docente as make_user_docente,
    make_estudiante, get_auth_header,
)
from docentes.tests.factories import make_docente
from ficha.tests.factories import make_ficha, make_ficha_estudiante
from ficha.models.ficha_model import Ficha
from ficha.models.ficha_estudiante_model import FichaEstudiante
from programa.tests.factories import make_version

F = '/api/fichas'


class FichaListViewTest(TestCase):

    def setUp(self):
        self.client     = APIClient()
        self.coord      = make_coordinador(email='coord_fl@t.com')
        self.docente    = make_docente(email='doc_fl@t.com')
        self.estudiante = make_estudiante(email='est_fl@t.com')
        # Ficha donde el docente ES jefe_grupo
        self.ficha_con_jefe = make_ficha(jefe_grupo=self.docente)
        # Ficha sin jefe
        self.ficha_sin_jefe = make_ficha()

    def test_coordinador_ve_todas_las_fichas(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{F}/', **headers)
        self.assertEqual(r.status_code, 200)
        ids = [f['id'] for f in r.data['results']]
        self.assertIn(self.ficha_con_jefe.pk, ids)
        self.assertIn(self.ficha_sin_jefe.pk, ids)

    def test_docente_ve_solo_fichas_donde_es_jefe(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.get(f'{F}/', **headers)
        self.assertEqual(r.status_code, 200)
        ids = [f['id'] for f in r.data['results']]
        self.assertIn(self.ficha_con_jefe.pk, ids)
        self.assertNotIn(self.ficha_sin_jefe.pk, ids)

    def test_estudiante_ve_su_ficha_activa(self):
        make_ficha_estudiante(
            ficha=self.ficha_con_jefe, estudiante=self.estudiante, activo=True
        )
        headers = get_auth_header(self.client, self.estudiante)
        r = self.client.get(f'{F}/', **headers)
        self.assertEqual(r.status_code, 200)
        ids = [f['id'] for f in r.data['results']]
        self.assertIn(self.ficha_con_jefe.pk, ids)
        self.assertNotIn(self.ficha_sin_jefe.pk, ids)

    def test_estudiante_sin_ficha_lista_vacia(self):
        headers = get_auth_header(self.client, self.estudiante)
        r = self.client.get(f'{F}/', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['count'], 0)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(self.client.get(f'{F}/').status_code, 401)

    def test_paginacion_presente(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{F}/', **headers)
        self.assertIn('count',   r.data)
        self.assertIn('results', r.data)


class FichaCreateViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_fc@t.com')
        self.docente = make_docente(email='doc_fc@t.com')
        self.version = make_version()

    def test_coordinador_crea_ficha(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{F}/create/', {
            'codigo_ficha': 'FC-TEST-001',
            'version': self.version.pk,
            'jornada': Ficha.Jornada.MANANA,
            'numero_estudiantes_estimado': 28,
            'horas_semanales_objetivo': 40,
            'trimestre': 1,
            'fecha_inicio': '2024-01-15',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)
        # MODIFICACIÓN (Módulo 1 - Fichas): codigo_ficha ahora se genera
        # en el servidor (patrón numérico SENA) — lo que envía el cliente
        # se ignora por completo, ni siquiera se usa como sugerencia.
        self.assertNotEqual(r.data['codigo_ficha'], 'FC-TEST-001')
        self.assertTrue(r.data['codigo_ficha'].isdigit())

    def test_docente_no_puede_crear_ficha(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.post(f'{F}/create/', {
            'codigo_ficha': 'FC-DOC-001',
            'version': self.version.pk,
            'jornada': Ficha.Jornada.TARDE,
            'numero_estudiantes_estimado': 20,
            'horas_semanales_objetivo': 40,
            'trimestre': 1,
            'fecha_inicio': '2024-01-15',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_codigo_ficha_se_genera_automaticamente_y_es_unico(self):
        """
        MODIFICACIÓN (Módulo 1 - Fichas): reemplaza al viejo
        `test_codigo_duplicado_retorna_400` — ya no tiene sentido probar
        que un código duplicado enviado por el cliente falle, porque el
        cliente ya no puede fijar el código. En su lugar, se prueba que
        dos fichas creadas seguidas reciben códigos numéricos distintos
        generados por el servidor.
        """
        headers = get_auth_header(self.client, self.coord)
        payload = {
            'version': self.version.pk,
            'jornada': Ficha.Jornada.MANANA,
            'numero_estudiantes_estimado': 20,
            'horas_semanales_objetivo': 40,
            'trimestre': 1,
            'fecha_inicio': '2024-01-15',
        }
        r1 = self.client.post(f'{F}/create/', payload, format='json', **headers)
        r2 = self.client.post(f'{F}/create/', payload, format='json', **headers)
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r2.status_code, 201)
        self.assertNotEqual(r1.data['codigo_ficha'], r2.data['codigo_ficha'])
        self.assertTrue(r1.data['codigo_ficha'].isdigit())
        self.assertTrue(r2.data['codigo_ficha'].isdigit())

    def test_trimestre_supera_maximo_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{F}/create/', {
            'codigo_ficha': 'TRIM-MAX-001',
            'version': self.version.pk,
            'jornada': Ficha.Jornada.MANANA,
            'numero_estudiantes_estimado': 20,
            'horas_semanales_objetivo': 40,
            'trimestre': 99,
            'fecha_inicio': '2024-01-15',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)


class FichaDetailViewTest(TestCase):

    def setUp(self):
        self.client     = APIClient()
        self.coord      = make_coordinador(email='coord_fd@t.com')
        self.docente    = make_docente(email='doc_fd@t.com')
        self.otro_doc   = make_docente(email='otro_fd@t.com')
        self.estudiante = make_estudiante(email='est_fd@t.com')
        self.ficha      = make_ficha(jefe_grupo=self.docente)

    def test_coordinador_ve_detalle(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{F}/{self.ficha.pk}/', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['codigo_ficha'], self.ficha.codigo_ficha)

    def test_docente_jefe_ve_detalle(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.get(f'{F}/{self.ficha.pk}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_docente_no_jefe_no_puede_ver(self):
        headers = get_auth_header(self.client, self.otro_doc.user)
        r = self.client.get(f'{F}/{self.ficha.pk}/', **headers)
        self.assertEqual(r.status_code, 403)

    def test_estudiante_activo_puede_ver(self):
        make_ficha_estudiante(
            ficha=self.ficha, estudiante=self.estudiante, activo=True
        )
        headers = get_auth_header(self.client, self.estudiante)
        r = self.client.get(f'{F}/{self.ficha.pk}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_inexistente_retorna_404(self):
        headers = get_auth_header(self.client, self.coord)
        self.assertEqual(
            self.client.get(f'{F}/99999/', **headers).status_code, 404
        )


class FichaEtapaViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_et@t.com')
        self.docente = make_docente(email='doc_et@t.com')
        self.ficha   = make_ficha(etapa=Ficha.Etapa.LECTIVA)

    def test_coordinador_cambia_etapa_a_productiva(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{F}/{self.ficha.pk}/etapa/',
            {'etapa': Ficha.Etapa.PRODUCTIVA},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)
        self.ficha.refresh_from_db()
        self.assertEqual(self.ficha.etapa, Ficha.Etapa.PRODUCTIVA)

    def test_cambio_etapa_crea_historial(self):
        from ficha.models.ficha_historial_etapa_model import HistorialEtapa
        headers = get_auth_header(self.client, self.coord)
        self.client.patch(
            f'{F}/{self.ficha.pk}/etapa/',
            {'etapa': Ficha.Etapa.PRODUCTIVA},
            format='json', **headers,
        )
        self.assertEqual(
            HistorialEtapa.objects.filter(ficha=self.ficha).count(), 1
        )

    def test_docente_no_puede_cambiar_etapa(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.patch(
            f'{F}/{self.ficha.pk}/etapa/',
            {'etapa': Ficha.Etapa.PRODUCTIVA},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 403)

    def test_etapa_invalida_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{F}/{self.ficha.pk}/etapa/',
            {'etapa': 'INVALIDA'},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)


class FichaEstudianteViewTest(TestCase):

    def setUp(self):
        self.client     = APIClient()
        self.coord      = make_coordinador(email='coord_fe@t.com')
        self.docente    = make_docente(email='doc_fe@t.com')
        self.estudiante = make_estudiante(email='est_fe@t.com')
        self.ficha      = make_ficha(jefe_grupo=self.docente)
        self.fe = make_ficha_estudiante(
            ficha=self.ficha, estudiante=self.estudiante, activo=True
        )

    def test_coordinador_lista_estudiantes(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{F}/{self.ficha.pk}/estudiantes/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_docente_jefe_lista_estudiantes(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.get(f'{F}/{self.ficha.pk}/estudiantes/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_coordinador_agrega_estudiante(self):
        nuevo = make_estudiante(email='nuevo_fe@t.com')
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(
            f'{F}/{self.ficha.pk}/estudiantes/add/',
            {'estudiante': nuevo.pk, 'es_cadena': False},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 201)

    def test_estudiante_ya_activo_en_otra_ficha_retorna_400(self):
        """Un estudiante no puede estar activo en dos fichas."""
        ficha2 = make_ficha()
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(
            f'{F}/{ficha2.pk}/estudiantes/add/',
            {'estudiante': self.estudiante.pk, 'es_cadena': False},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_coordinador_desactiva_estudiante(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{F}/{self.ficha.pk}/estudiantes/{self.fe.pk}/',
            {
                'activo': False,
                'fecha_retiro': '2024-06-01',
                'motivo_retiro': FichaEstudiante.MotivoRetiro.DESERCION,
            },
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)
        self.fe.refresh_from_db()
        self.assertFalse(self.fe.activo)


class ReasignacionViewTest(TestCase):

    def setUp(self):
        self.client   = APIClient()
        self.coord    = make_coordinador(email='coord_reas@t.com')
        self.docente  = make_docente(email='doc_reas@t.com')
        self.est      = make_estudiante(email='est_reas@t.com')
        self.origen   = make_ficha()
        self.destino  = make_ficha()
        make_ficha_estudiante(
            ficha=self.origen, estudiante=self.est, activo=True
        )

    def test_coordinador_reasigna_estudiante(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{F}/reasignaciones/create/', {
            'estudiante':    self.est.pk,
            'ficha_origen':  self.origen.pk,
            'ficha_destino': self.destino.pk,
            'motivo':        'Cambio de jornada',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)
        from ficha.models.ficha_estudiante_model import FichaEstudiante
        # Estudiante queda inactivo en origen
        self.assertFalse(
            FichaEstudiante.objects.get(
                ficha=self.origen, estudiante=self.est
            ).activo
        )

    def test_origen_igual_destino_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{F}/reasignaciones/create/', {
            'estudiante':    self.est.pk,
            'ficha_origen':  self.origen.pk,
            'ficha_destino': self.origen.pk,
            'motivo':        'Mismo',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_docente_no_puede_reasignar(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.post(f'{F}/reasignaciones/create/', {
            'estudiante':    self.est.pk,
            'ficha_origen':  self.origen.pk,
            'ficha_destino': self.destino.pk,
            'motivo':        'Intento',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)