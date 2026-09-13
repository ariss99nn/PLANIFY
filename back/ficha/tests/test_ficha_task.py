# ficha/tests/test_ficha_task.py
from datetime import date, timedelta

from django.test import TestCase

from ficha.models.ficha_model import Ficha
from ficha.models.ficha_historial_etapa_model import HistorialEtapa
from ficha.tasks.ficha_task import avanzar_fichas_automaticamente
from ficha.tests.factories import make_ficha
from programa.tests.factories import make_programa, make_version


class AvanzarFichasAutomaticamenteTest(TestCase):

    def test_no_toca_ficha_cuyo_trimestre_actual_sigue_vigente(self):
        programa = make_programa(trimestres_totales=3)
        version  = make_version(programa=programa, vigente=True)
        ficha = make_ficha(
            version=version, trimestre=1, fecha_inicio=date.today(),
        )

        resultado = avanzar_fichas_automaticamente()

        ficha.refresh_from_db()
        self.assertEqual(ficha.trimestre, 1)
        self.assertEqual(ficha.etapa, Ficha.Etapa.LECTIVA)
        self.assertEqual(resultado['avanzadas'], 0)
        self.assertEqual(resultado['transicionadas'], 0)

    def test_avanza_trimestre_cuando_el_periodo_actual_ya_termino(self):
        # 3 trimestres (12 semanas c/u + 1 de receso): con fecha_inicio de
        # hace 200 días, el trimestre 1 (semanas 0-12) quedó muy atrás en
        # el pasado, pero la ficha sigue en trimestre 1 (avance manual
        # pendiente, exactamente el escenario que debe resolver la tarea).
        programa = make_programa(trimestres_totales=3)
        version  = make_version(programa=programa, vigente=True)
        ficha = make_ficha(
            version=version,
            trimestre=1,
            fecha_inicio=date.today() - timedelta(days=200),
        )

        resultado = avanzar_fichas_automaticamente()

        ficha.refresh_from_db()
        self.assertEqual(ficha.trimestre, 2)
        self.assertEqual(ficha.etapa, Ficha.Etapa.LECTIVA)
        self.assertEqual(resultado['avanzadas'], 1)
        self.assertEqual(resultado['transicionadas'], 0)

    def test_transiciona_a_productiva_al_terminar_el_ultimo_trimestre(self):
        programa = make_programa(trimestres_totales=1)
        version  = make_version(programa=programa, vigente=True)
        ficha = make_ficha(
            version=version,
            trimestre=1,
            fecha_inicio=date.today() - timedelta(days=200),
        )

        resultado = avanzar_fichas_automaticamente()

        ficha.refresh_from_db()
        self.assertEqual(ficha.etapa, Ficha.Etapa.PRODUCTIVA)
        self.assertEqual(ficha.trimestre, 1)  # el trimestre no se toca al transicionar
        self.assertEqual(resultado['transicionadas'], 1)

        # El cambio de etapa queda auditado igual que uno manual, con
        # cambiado_por=None (cambio del sistema).
        historial = HistorialEtapa.objects.get(ficha=ficha)
        self.assertEqual(historial.etapa_anterior, Ficha.Etapa.LECTIVA)
        self.assertEqual(historial.etapa_nueva, Ficha.Etapa.PRODUCTIVA)
        self.assertIsNone(historial.cambiado_por)

    def test_ignora_fichas_ya_en_etapa_productiva_o_inactivas(self):
        programa = make_programa(trimestres_totales=1)
        version  = make_version(programa=programa, vigente=True)
        ficha_productiva = make_ficha(
            version=version,
            trimestre=1,
            etapa=Ficha.Etapa.PRODUCTIVA,
            fecha_inicio=date.today() - timedelta(days=400),
        )
        ficha_inactiva = make_ficha(
            version=version,
            trimestre=1,
            estado=Ficha.Estado.INACTIVA,
            fecha_inicio=date.today() - timedelta(days=400),
        )

        resultado = avanzar_fichas_automaticamente()

        self.assertEqual(resultado['avanzadas'], 0)
        self.assertEqual(resultado['transicionadas'], 0)
        ficha_productiva.refresh_from_db()
        ficha_inactiva.refresh_from_db()
        self.assertEqual(ficha_productiva.trimestre, 1)
        self.assertEqual(ficha_inactiva.trimestre, 1)
