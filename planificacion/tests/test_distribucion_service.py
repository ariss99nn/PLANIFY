# planificacion/tests/test_distribucion_service.py
"""
Tests del servicio nuevo de distribución automática de competencias
(Módulo 7 - Programas). Cubren las tres reglas centrales:
  1. La inducción siempre queda en el trimestre 1.
  2. La carga de horas se balancea entre los trimestres de una ficha.
  3. Varias fichas activas de la misma versión no terminan con la
     distribución idéntica trimestre a trimestre (se balancea entre
     ellas también).
"""
from datetime import date

from django.test import TestCase

from competencia.tests.factories import (
    make_asignatura,
    make_competencia,
    make_competencia_transversal,
)
from ficha.models.ficha_model import Ficha
from ficha.tests.factories import make_ficha
from planificacion.models.item_plan_model import ItemPlan
from planificacion.models.plan_trimestral_model import PlanTrimestral
from planificacion.services.distribucion_service import (
    balancear_fichas_programa,
    generar_plan_trimestral_ficha,
)
from programa.models.programa_model import Programa
from programa.tests.factories import make_modulo, make_programa, make_version


def _version_con_curriculo(trimestres_totales=3, num_asignaturas=6):
    programa = make_programa(
        nivel=Programa.Nivel.TECNOLOGIA,
        trimestres_totales=trimestres_totales,
    )
    version = make_version(programa=programa, vigente=True)
    modulo = make_modulo(version=version)
    for i in range(num_asignaturas):
        asignatura = make_asignatura(
            modulo=modulo, orden=i + 1,
            horas_lectivas=80, horas_practicas=40,
        )
        make_competencia(asignatura=asignatura)

    make_competencia_transversal(
        codigo='TRANS-INDUCCION',
        es_induccion=True,
        induccion_activa=True,
        horas_trimestre_transversal=8,
    )
    return version


class GenerarPlanTrimestralFichaTests(TestCase):

    def test_induccion_siempre_en_trimestre_1(self):
        version = _version_con_curriculo()
        ficha = make_ficha(version=version, fecha_inicio=date(2024, 1, 15))

        generar_plan_trimestral_ficha(ficha)

        plan_t1 = PlanTrimestral.objects.get(ficha=ficha, trimestre=1)
        codigos_t1 = set(
            plan_t1.items.values_list('competencia__codigo', flat=True)
        )
        self.assertIn('TRANS-INDUCCION', codigos_t1)

        # La inducción nunca debe aparecer en otro trimestre.
        for numero in range(2, 4):
            plan = PlanTrimestral.objects.filter(ficha=ficha, trimestre=numero).first()
            if plan:
                self.assertNotIn(
                    'TRANS-INDUCCION',
                    set(plan.items.values_list('competencia__codigo', flat=True)),
                )

    def test_balancea_horas_entre_trimestres_de_una_ficha(self):
        version = _version_con_curriculo(trimestres_totales=3, num_asignaturas=6)
        ficha = make_ficha(version=version, fecha_inicio=date(2024, 1, 15))

        generar_plan_trimestral_ficha(ficha)

        horas_por_trimestre = []
        for plan in PlanTrimestral.objects.filter(ficha=ficha).order_by('trimestre'):
            total = sum(item.horas_asignadas for item in plan.items.all())
            horas_por_trimestre.append(total)

        # No debe haber un trimestre vacío mientras otro concentra todo.
        self.assertTrue(all(h > 0 for h in horas_por_trimestre))
        self.assertLessEqual(max(horas_por_trimestre) - min(horas_por_trimestre), 120)

    def test_no_duplica_al_generar_dos_veces(self):
        version = _version_con_curriculo()
        ficha = make_ficha(version=version, fecha_inicio=date(2024, 1, 15))

        generar_plan_trimestral_ficha(ficha)
        total_items_antes = ItemPlan.objects.filter(plan__ficha=ficha).count()

        # Segunda llamada: no debe crear planes ni ítems nuevos porque ya
        # existen todos los trimestres de la ficha.
        creados_segunda_vez = generar_plan_trimestral_ficha(ficha)
        total_items_despues = ItemPlan.objects.filter(plan__ficha=ficha).count()

        self.assertEqual(creados_segunda_vez, [])
        self.assertEqual(total_items_antes, total_items_despues)


class BalancearFichasProgramaTests(TestCase):

    def test_distribuye_entre_fichas_paralelas_sin_identica_asignacion(self):
        version = _version_con_curriculo(trimestres_totales=3, num_asignaturas=6)
        ficha_1 = make_ficha(
            version=version, codigo='F-PARALELA-1',
            fecha_inicio=date(2024, 1, 15),
        )
        ficha_2 = make_ficha(
            version=version, codigo='F-PARALELA-2',
            fecha_inicio=date(2024, 1, 15),
        )

        resumen = balancear_fichas_programa(version)

        self.assertEqual(len(resumen), 2)
        for entrada in resumen:
            self.assertTrue(entrada['trimestres_generados'])

        # Ambas fichas deben tener sus 3 trimestres con ítems.
        for ficha in (ficha_1, ficha_2):
            self.assertEqual(
                PlanTrimestral.objects.filter(ficha=ficha).count(), 3,
            )

        # El orden de competencias asignado al trimestre 1 (fuera de la
        # inducción) no debe ser idéntico entre las dos fichas paralelas,
        # gracias a la rotación por índice de ficha.
        def competencias_no_induccion_t1(ficha):
            plan = PlanTrimestral.objects.get(ficha=ficha, trimestre=1)
            return sorted(
                plan.items.exclude(competencia__codigo='TRANS-INDUCCION')
                .values_list('competencia__codigo', flat=True)
            )

        self.assertNotEqual(
            competencias_no_induccion_t1(ficha_1),
            competencias_no_induccion_t1(ficha_2),
        )

    def test_ignora_fichas_inactivas(self):
        version = _version_con_curriculo()
        make_ficha(
            version=version, codigo='F-INACTIVA',
            fecha_inicio=date(2024, 1, 15), estado=Ficha.Estado.INACTIVA,
        )

        resumen = balancear_fichas_programa(version)

        self.assertEqual(resumen, [])
