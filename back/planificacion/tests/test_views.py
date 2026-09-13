# planificacion/tests/test_views.py
"""
Tests de las vistas del módulo planificacion.
URLs:
  /api/planes/  /api/items/  /api/bloques-competencia/
"""
from datetime import date
from django.test import TestCase
from rest_framework.test import APIClient
from unittest.mock import patch

from users.tests.factories import (
    make_coordinador, make_docente as make_user_docente,
    make_estudiante, get_auth_header,
)
from docentes.tests.factories import make_docente
from ficha.tests.factories import make_ficha
from planificacion.tests.factories import make_plan, make_item
from planificacion.models.plan_trimestral_model import PlanTrimestral
from competencia.tests.factories import make_competencia
from docentes.models.docente_habilitacion_model import HabilitacionDocente

P  = '/api/planes'
IT = '/api/items'
BC = '/api/bloques-competencia'


class PlanListViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_pl@t.com')
        self.docente = make_docente(email='doc_pl@t.com')
        self.est     = make_estudiante(email='est_pl@t.com')
        self.plan    = make_plan()

    def test_coordinador_lista_planes(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{P}/', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertIn('results', r.data)

    def test_docente_puede_listar(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.get(f'{P}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(self.client.get(f'{P}/').status_code, 401)


class PlanCreateViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_pc@t.com')
        self.docente = make_docente(email='doc_pc@t.com')
        self.ficha   = make_ficha()

    def test_coordinador_crea_plan(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{P}/create/', {
            'ficha':       self.ficha.pk,
            'trimestre':   2,
            'fecha_inicio': '2024-05-01',
            'fecha_fin':   '2024-08-31',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)

    def test_docente_no_puede_crear_plan(self):
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.post(f'{P}/create/', {
            'ficha':       self.ficha.pk,
            'trimestre':   3,
            'fecha_inicio': '2024-09-01',
            'fecha_fin':   '2024-12-31',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_fecha_fin_anterior_a_inicio_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{P}/create/', {
            'ficha':       self.ficha.pk,
            'trimestre':   4,
            'fecha_inicio': '2024-06-01',
            'fecha_fin':   '2024-01-01',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)


class PlanEstadoViewTest(TestCase):
    """Tests de la máquina de estados del PlanTrimestral."""

    def setUp(self):
        self.client = APIClient()
        self.coord  = make_coordinador(email='coord_est@t.com')
        self.ficha  = make_ficha()

    def test_borrador_a_en_revision(self):
        plan = make_plan(ficha=self.ficha)
        make_item(plan=plan)
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{P}/{plan.pk}/estado/',
            {'estado': PlanTrimestral.EstadoPlan.EN_REVISION},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)
        plan.refresh_from_db()
        self.assertEqual(plan.estado, PlanTrimestral.EstadoPlan.EN_REVISION)

    def test_en_revision_a_aprobado(self):
        plan = make_plan(
            ficha=self.ficha,
            estado=PlanTrimestral.EstadoPlan.EN_REVISION,
        )
        make_item(plan=plan)
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{P}/{plan.pk}/estado/',
            {'estado': PlanTrimestral.EstadoPlan.APROBADO},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)

    def test_transicion_invalida_retorna_400(self):
        """No se puede ir de BORRADOR a CERRADO directamente."""
        plan = make_plan(ficha=self.ficha)
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{P}/{plan.pk}/estado/',
            {'estado': PlanTrimestral.EstadoPlan.CERRADO},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_rechazar_sin_motivo_retorna_400(self):
        plan = make_plan(
            ficha=self.ficha,
            estado=PlanTrimestral.EstadoPlan.EN_REVISION,
        )
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{P}/{plan.pk}/estado/',
            {'estado': PlanTrimestral.EstadoPlan.RECHAZADO},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_rechazar_con_motivo_exitoso(self):
        plan = make_plan(
            ficha=self.ficha,
            estado=PlanTrimestral.EstadoPlan.EN_REVISION,
        )
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{P}/{plan.pk}/estado/',
            {
                'estado':         PlanTrimestral.EstadoPlan.RECHAZADO,
                'motivo_rechazo': 'Faltan competencias transversales.',
            },
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)

    def test_borrador_a_revision_sin_items_retorna_400(self):
        """No se puede enviar a revisión un plan sin ítems."""
        plan = make_plan(ficha=self.ficha)
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{P}/{plan.pk}/estado/',
            {'estado': PlanTrimestral.EstadoPlan.EN_REVISION},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)

    @patch('planificacion.serializers.plan_trimestral'
           '.plan_trimestral_aprobar_serializer._send_plan_en_ejecucion')
    def test_en_ejecucion_notifica_docentes(self, mock_email):
        """Bug #10 resuelto: transición a EN_EJECUCION dispara notificación."""
        plan = make_plan(
            ficha=self.ficha,
            estado=PlanTrimestral.EstadoPlan.APROBADO,
        )
        docente = make_docente(email='doc_exec@t.com')
        make_item(plan=plan, docente=docente)
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{P}/{plan.pk}/estado/',
            {'estado': PlanTrimestral.EstadoPlan.EN_EJECUCION},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)
        mock_email.assert_called_once()


class GenerarHorarioViewTest(TestCase):
    """Tests del endpoint de generación automática de horarios."""

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_gen@t.com')
        self.ficha   = make_ficha()
        self.docente = make_docente(email='doc_gen@t.com')

    def _make_plan_aprobado(self):
        plan = make_plan(
            ficha=self.ficha,
            estado=PlanTrimestral.EstadoPlan.APROBADO,
        )
        return plan

    def test_plan_no_aprobado_retorna_400(self):
        plan = make_plan(ficha=self.ficha)  # BORRADOR
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(
            f'{P}/{plan.pk}/generar-horario/',
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_plan_aprobado_sin_items_genera_vacio(self):
        plan = self._make_plan_aprobado()
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(
            f'{P}/{plan.pk}/generar-horario/',
            format='json', **headers,
        )
        self.assertIn(r.status_code, [200, 201])
        if r.status_code in [200, 201]:
            self.assertEqual(r.data.get('bloques_creados', 0), 0)

    def test_segunda_llamada_es_rechazada(self):
        """Bug #7 resuelto: idempotencia del generador."""
        plan = self._make_plan_aprobado()
        make_item(plan=plan, docente=self.docente, horas=2)
        headers = get_auth_header(self.client, self.coord)
        self.client.post(
            f'{P}/{plan.pk}/generar-horario/',
            format='json', **headers,
        )
        r2 = self.client.post(
            f'{P}/{plan.pk}/generar-horario/',
            format='json', **headers,
        )
        self.assertEqual(r2.status_code, 400)

    def test_docente_no_puede_generar(self):
        plan = self._make_plan_aprobado()
        headers = get_auth_header(self.client, self.docente.user)
        r = self.client.post(
            f'{P}/{plan.pk}/generar-horario/',
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 403)

    def test_genera_bloque_con_aula_asignada(self):
        """
        MODIFICACIÓN (bhorario): regresión para un bug crítico —
        `_buscar_aula_disponible()` filtraba `Aula.objects.filter(jornada=...)`,
        pero `Aula` no tiene ese campo. Cualquier llamada a este endpoint
        con al menos un ítem (docente asignado) reventaba con
        `FieldError` sin llegar nunca a crear un bloque. Antes de esta
        corrección, este test directamente fallaba con una excepción sin
        capturar, no con un assert fallido.
        """
        from aulas.tests.factories import make_aula
        from bhorario.models.bloque_horario_model import BloqueHorario

        make_aula(capacidad=30)  # >= numero_estudiantes_estimado=28 por defecto en make_ficha
        plan = self._make_plan_aprobado()
        make_item(plan=plan, docente=self.docente, horas=2)
        headers = get_auth_header(self.client, self.coord)

        r = self.client.post(
            f'{P}/{plan.pk}/generar-horario/',
            format='json', **headers,
        )

        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['bloques_creados'], 1)
        bloque = BloqueHorario.objects.get(ficha=self.ficha)
        self.assertIsNotNone(bloque.aula_id)

    def test_regenerar_horario_borra_y_vuelve_a_generar(self):
        """
        MODIFICACIÓN (bhorario/planificación): antes no existía ningún
        endpoint de regeneración, a pesar de que el propio
        `HorarioGeneratorService` le decía al usuario que lo usara al
        rechazar una segunda llamada a /generar-horario/.
        """
        from aulas.tests.factories import make_aula
        from bhorario.models.bloque_horario_model import BloqueHorario

        make_aula(capacidad=30)
        plan = self._make_plan_aprobado()
        make_item(plan=plan, docente=self.docente, horas=2)
        headers = get_auth_header(self.client, self.coord)

        self.client.post(f'{P}/{plan.pk}/generar-horario/', format='json', **headers)
        primer_bloque_id = BloqueHorario.objects.get(ficha=self.ficha).id

        r = self.client.post(f'{P}/{plan.pk}/regenerar-horario/', format='json', **headers)

        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['bloques_creados'], 1)
        nuevo_bloque = BloqueHorario.objects.get(ficha=self.ficha)
        # Se borró el bloque anterior y se creó uno nuevo (id distinto),
        # no quedaron duplicados.
        self.assertEqual(BloqueHorario.objects.filter(ficha=self.ficha).count(), 1)
        self.assertNotEqual(nuevo_bloque.id, primer_bloque_id)