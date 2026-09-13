# planificacion/tests/test_models.py
"""
Tests del módulo planificacion: PlanTrimestral, ItemPlan, BloqueCompetencia.
"""
from datetime import date
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from planificacion.models.plan_trimestral_model import PlanTrimestral
from planificacion.models.item_plan_model import ItemPlan
from planificacion.models.bloque_competencia_model import BloqueCompetencia
from planificacion.tests.factories import make_plan, make_item, make_bloque_competencia
from ficha.tests.factories import make_ficha
from docentes.tests.factories import make_docente
from competencia.tests.factories import make_competencia
from bhorario.tests.factories import make_bloque


class PlanTrimestralModelTest(TestCase):

    def test_str_contiene_codigo_ficha_y_trimestre(self):
        plan = make_plan()
        s = str(plan)
        self.assertIn(plan.ficha.codigo_ficha, s)
        self.assertIn(str(plan.trimestre), s)

    def test_estado_default_borrador(self):
        self.assertEqual(make_plan().estado, PlanTrimestral.EstadoPlan.BORRADOR)

    def test_unique_together_ficha_trimestre(self):
        ficha = make_ficha()
        make_plan(ficha=ficha, trimestre=1)
        with self.assertRaises(Exception):
            PlanTrimestral.objects.create(
                ficha=ficha,
                trimestre=1,
                fecha_inicio=date(2024, 5, 1),
                fecha_fin=date(2024, 8, 31),
            )

    def test_fecha_fin_anterior_inicio_invalido(self):
        ficha = make_ficha()
        plan = PlanTrimestral(
            ficha=ficha, trimestre=99,
            fecha_inicio=date(2024, 6, 1),
            fecha_fin=date(2024, 1, 1),
        )
        with self.assertRaises(ValidationError) as ctx:
            plan.full_clean()
        self.assertIn('fecha_fin', ctx.exception.message_dict)

    def test_total_horas_planificadas_suma_items(self):
        plan = make_plan()
        make_item(plan=plan, horas=20)
        make_item(plan=plan, horas=15)
        self.assertEqual(plan.total_horas_planificadas, 35)

    def test_total_horas_planificadas_sin_items_es_cero(self):
        plan = make_plan()
        self.assertEqual(plan.total_horas_planificadas, 0)

    def test_porcentaje_avance_sin_ejecucion_es_cero(self):
        plan = make_plan()
        make_item(plan=plan, horas=20)
        self.assertEqual(plan.porcentaje_avance, 0)

    def test_rechazado_requiere_motivo(self):
        plan = make_plan()
        plan.estado = PlanTrimestral.EstadoPlan.RECHAZADO
        plan.motivo_rechazo = ''
        with self.assertRaises(ValidationError) as ctx:
            plan.full_clean()
        self.assertIn('motivo_rechazo', ctx.exception.message_dict)

    def test_ordering_por_ficha_y_trimestre(self):
        ficha = make_ficha()
        make_plan(ficha=ficha, trimestre=3)
        make_plan(ficha=ficha, trimestre=1)
        make_plan(ficha=ficha, trimestre=2)
        trimestres = list(
            PlanTrimestral.objects.filter(ficha=ficha)
            .values_list('trimestre', flat=True)
        )
        self.assertEqual(trimestres, sorted(trimestres))


class ItemPlanModelTest(TestCase):

    def test_str_contiene_competencia_y_horas(self):
        item = make_item(horas=20)
        s = str(item)
        self.assertIn('20', s)

    def test_horas_asignadas_cero_invalido(self):
        plan = make_plan()
        comp = make_competencia()
        with self.assertRaises(ValidationError) as ctx:
            ItemPlan.objects.create(
                plan=plan, competencia=comp,
                horas_asignadas=0, orden=1,
            )
        self.assertIn('horas_asignadas', ctx.exception.message_dict)

    def test_horas_asignadas_negativas_invalido(self):
        plan = make_plan()
        comp = make_competencia()
        with self.assertRaises(ValidationError) as ctx:
            ItemPlan.objects.create(
                plan=plan, competencia=comp,
                horas_asignadas=Decimal('-5'), orden=1,
            )
        self.assertIn('horas_asignadas', ctx.exception.message_dict)

    def test_unique_together_plan_competencia(self):
        plan = make_plan()
        comp = make_competencia()
        make_item(plan=plan, competencia=comp)
        with self.assertRaises(Exception):
            ItemPlan.objects.create(
                plan=plan, competencia=comp,
                horas_asignadas=10, orden=99,
            )

    def test_horas_restantes_sin_ejecucion(self):
        item = make_item(horas=20)
        self.assertEqual(float(item.horas_restantes), 20.0)

    def test_horas_restantes_con_bloque(self):
        plan    = make_plan()
        item    = make_item(plan=plan, horas=20)
        bloque  = make_bloque()
        make_bloque_competencia(bloque=bloque, item_plan=item, horas=2.0)
        item.refresh_from_db()
        self.assertEqual(float(item.horas_restantes), 18.0)

    def test_porcentaje_avance_con_ejecucion(self):
        plan   = make_plan()
        item   = make_item(plan=plan, horas=20)
        bloque = make_bloque()
        make_bloque_competencia(bloque=bloque, item_plan=item, horas=10.0)
        item.refresh_from_db()
        self.assertEqual(item.porcentaje_avance, 50)

    def test_docente_sin_habilitacion_invalido(self):
        """ItemPlan.clean() valida que el docente esté habilitado para la competencia."""
        plan  = make_plan()
        comp  = make_competencia()
        doc   = make_docente(email='nohab@test.com')
        # El docente no tiene habilitación para esta competencia
        with self.assertRaises(ValidationError) as ctx:
            ItemPlan.objects.create(
                plan=plan, competencia=comp,
                docente=doc, horas_asignadas=20, orden=1,
            )
        self.assertIn('docente', ctx.exception.message_dict)


class BloqueCompetenciaModelTest(TestCase):
    """
    Tests de BloqueCompetencia — puente entre horario y currículo.
    Bug #3 resuelto: horas_ejecutadas dinámico.
    """

    def setUp(self):
        self.docente = make_docente(email='bc@test.com')
        self.ficha   = make_ficha()
        self.plan    = make_plan(ficha=self.ficha)

    def test_crear_con_horas_reales(self):
        """horas_ejecutadas debe venir de la duración real del slot."""
        item   = make_item(plan=self.plan, horas=20)
        bloque = make_bloque(docente=self.docente, ficha=self.ficha)
        bc = make_bloque_competencia(bloque=bloque, item_plan=item, horas=2.0)
        self.assertEqual(bc.horas_ejecutadas, Decimal('2.0'))

    def test_horas_ejecutadas_actualiza_restantes(self):
        item   = make_item(plan=self.plan, horas=20)
        bloque = make_bloque(docente=self.docente, ficha=self.ficha)
        make_bloque_competencia(bloque=bloque, item_plan=item, horas=2.0)
        item.refresh_from_db()
        self.assertEqual(float(item.horas_restantes), 18.0)

    def test_one_to_one_bloque_unico(self):
        """Un bloque solo puede vincularse a un BloqueCompetencia."""
        item   = make_item(plan=self.plan, horas=20)
        item2  = make_item(plan=self.plan, horas=10)
        bloque = make_bloque(docente=self.docente, ficha=self.ficha)
        make_bloque_competencia(bloque=bloque, item_plan=item, horas=2.0)
        with self.assertRaises(IntegrityError):
            make_bloque_competencia(bloque=bloque, item_plan=item2, horas=2.0)