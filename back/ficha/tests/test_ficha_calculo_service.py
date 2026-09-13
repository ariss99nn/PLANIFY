# ficha/tests/test_ficha_calculo_service.py
"""
Tests para las funciones nuevas de generación automática de código de
ficha (Módulo 1 - Fichas). El resto de `ficha_calculo_service.py` (cálculo
de horas, fechas, calendario) no tenía cobertura previa; no se agrega
aquí para mantener el alcance acotado a lo que se modificó en esta ronda.
"""
from django.test import TestCase

from ficha.models.ficha_model import Ficha
from ficha.services.ficha_calculo_service import (
    CODIGO_FICHA_BASE,
    generar_codigo_ficha,
    generar_codigo_ficha_unico,
)
from ficha.tests.factories import make_ficha


class GenerarCodigoFichaTest(TestCase):

    def test_sin_fichas_previas_usa_el_valor_base(self):
        self.assertEqual(generar_codigo_ficha(), str(CODIGO_FICHA_BASE))

    def test_incrementa_a_partir_del_codigo_numerico_mas_alto(self):
        make_ficha(codigo=str(CODIGO_FICHA_BASE + 41))
        make_ficha(codigo=str(CODIGO_FICHA_BASE + 7))
        self.assertEqual(generar_codigo_ficha(), str(CODIGO_FICHA_BASE + 42))

    def test_ignora_codigos_historicos_no_numericos(self):
        # Una ficha antigua con código manual no estándar no debe romper
        # ni desviar el secuencial numérico.
        make_ficha(codigo='FICHA-LEGACY-001')
        self.assertEqual(generar_codigo_ficha(), str(CODIGO_FICHA_BASE))

    def test_generar_codigo_ficha_unico_reintenta_ante_colision(self):
        """
        Simula una colisión (p.ej. una carrera de condición entre el
        cálculo y el save() de otra petición concurrente) forzando que
        `generar_codigo_ficha` devuelva primero un código ya ocupado; el
        reintento debe recuperarse y devolver uno disponible.
        """
        from unittest.mock import patch

        ocupado = str(CODIGO_FICHA_BASE)
        make_ficha(codigo=ocupado)
        disponible = str(CODIGO_FICHA_BASE + 1)

        with patch(
            'ficha.services.ficha_calculo_service.generar_codigo_ficha',
            side_effect=[ocupado, disponible],
        ):
            codigo = generar_codigo_ficha_unico()

        self.assertEqual(codigo, disponible)
