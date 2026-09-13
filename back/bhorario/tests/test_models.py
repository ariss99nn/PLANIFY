# bhorario/tests/test_models.py
"""
Tests del modelo BloqueHorario y el BloqueHorarioService.
"""
from datetime import time
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from bhorario.models.bloque_horario_model import BloqueHorario
from bhorario.services.bloque_service import BloqueHorarioService, ColisionError
from bhorario.tests.factories import make_bloque
from docentes.tests.factories import make_docente
from aulas.tests.factories import make_aula
from ficha.tests.factories import make_ficha


class BloqueHorarioModelTest(TestCase):

    def test_str_contiene_dia_y_horas(self):
        b = make_bloque(
            dia=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(8, 0),
            hora_fin=time(10, 0),
        )
        s = str(b)
        self.assertIn('LUNES', s)
        self.assertIn('08:00', s)
        self.assertIn('10:00', s)

    def test_hora_inicio_mayor_hora_fin_invalido(self):
        b = BloqueHorario(
            dia_semana=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(10, 0),
            hora_fin=time(8, 0),
            jornada=BloqueHorario.Jornada.MANANA,
        )
        with self.assertRaises(ValidationError) as ctx:
            b.full_clean()
        self.assertIn('hora_fin', ctx.exception.message_dict)

    def test_hora_inicio_igual_hora_fin_invalido(self):
        b = BloqueHorario(
            dia_semana=BloqueHorario.DiaSemana.MARTES,
            hora_inicio=time(8, 0),
            hora_fin=time(8, 0),
            jornada=BloqueHorario.Jornada.MANANA,
        )
        with self.assertRaises(ValidationError) as ctx:
            b.full_clean()
        self.assertIn('hora_fin', ctx.exception.message_dict)

    def test_conflicto_docente_solapamiento_parcial(self):
        docente = make_docente(email='conf1@test.com')
        make_bloque(
            dia=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(8, 0), hora_fin=time(10, 0),
            docente=docente,
        )
        with self.assertRaises(ValidationError) as ctx:
            BloqueHorario.objects.create(
                dia_semana=BloqueHorario.DiaSemana.LUNES,
                hora_inicio=time(9, 0), hora_fin=time(11, 0),
                jornada=BloqueHorario.Jornada.MANANA,
                docente=docente,
            )
        self.assertIn('docente', ctx.exception.message_dict)

    def test_conflicto_docente_solapamiento_contenido(self):
        docente = make_docente(email='conf2@test.com')
        make_bloque(
            dia=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(6, 0), hora_fin=time(10, 0),
            docente=docente,
        )
        with self.assertRaises(ValidationError) as ctx:
            BloqueHorario.objects.create(
                dia_semana=BloqueHorario.DiaSemana.LUNES,
                hora_inicio=time(7, 0), hora_fin=time(9, 0),
                jornada=BloqueHorario.Jornada.MANANA,
                docente=docente,
            )
        self.assertIn('docente', ctx.exception.message_dict)

    def test_conflicto_aula(self):
        aula = make_aula()
        make_bloque(
            dia=BloqueHorario.DiaSemana.MARTES,
            hora_inicio=time(8, 0), hora_fin=time(10, 0),
            aula=aula,
        )
        with self.assertRaises(ValidationError) as ctx:
            BloqueHorario.objects.create(
                dia_semana=BloqueHorario.DiaSemana.MARTES,
                hora_inicio=time(9, 0), hora_fin=time(11, 0),
                jornada=BloqueHorario.Jornada.MANANA,
                aula=aula,
            )
        self.assertIn('aula', ctx.exception.message_dict)

    def test_conflicto_ficha(self):
        ficha = make_ficha()
        make_bloque(
            dia=BloqueHorario.DiaSemana.MIERCOLES,
            hora_inicio=time(6, 0), hora_fin=time(8, 0),
            ficha=ficha,
        )
        with self.assertRaises(ValidationError) as ctx:
            BloqueHorario.objects.create(
                dia_semana=BloqueHorario.DiaSemana.MIERCOLES,
                hora_inicio=time(7, 0), hora_fin=time(9, 0),
                jornada=BloqueHorario.Jornada.MANANA,
                ficha=ficha,
            )
        self.assertIn('ficha', ctx.exception.message_dict)

    def test_mismo_docente_dias_distintos_es_valido(self):
        docente = make_docente(email='dias@test.com')
        make_bloque(
            dia=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(8, 0), hora_fin=time(10, 0),
            docente=docente,
        )
        # Mismo horario pero diferente día → válido
        b = BloqueHorario(
            dia_semana=BloqueHorario.DiaSemana.MARTES,
            hora_inicio=time(8, 0), hora_fin=time(10, 0),
            jornada=BloqueHorario.Jornada.MANANA,
            docente=docente,
        )
        b.full_clean()  # no debe lanzar

    def test_bloques_contiguos_no_son_conflicto(self):
        """fin de bloque 1 == inicio de bloque 2 no es solapamiento."""
        docente = make_docente(email='cont@test.com')
        make_bloque(
            dia=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(6, 0), hora_fin=time(8, 0),
            docente=docente,
        )
        b = BloqueHorario(
            dia_semana=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(8, 0), hora_fin=time(10, 0),
            jornada=BloqueHorario.Jornada.MANANA,
            docente=docente,
        )
        b.full_clean()  # no debe lanzar

    def test_orden_dia_se_auto_calcula(self):
        b = make_bloque(dia=BloqueHorario.DiaSemana.MIERCOLES)
        self.assertEqual(b.orden_dia, 2)  # 0=Lunes, 1=Martes, 2=Miércoles

    def test_es_recurrente_default_true(self):
        self.assertTrue(make_bloque().es_recurrente)

    def test_ordering_por_dia_y_hora(self):
        make_bloque(
            dia=BloqueHorario.DiaSemana.MIERCOLES,
            hora_inicio=time(14, 0), hora_fin=time(16, 0),
        )
        make_bloque(
            dia=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(6, 0), hora_fin=time(8, 0),
        )
        orden_dias = list(
            BloqueHorario.objects.values_list('orden_dia', flat=True)
        )
        self.assertEqual(orden_dias, sorted(orden_dias))


class BloqueHorarioServiceTest(TestCase):
    """Tests del service corregido que incluye consulta a Disponibilidad."""

    def setUp(self):
        self.docente = make_docente(email='svc@test.com')
        self.aula    = make_aula()
        self.ficha   = make_ficha()

    def test_crear_bloque_exitoso(self):
        bloque = BloqueHorarioService.crear_bloque({
            'dia_semana':  BloqueHorario.DiaSemana.LUNES,
            'hora_inicio': time(6, 0),
            'hora_fin':    time(8, 0),
            'jornada':     BloqueHorario.Jornada.MANANA,
            'docente':     self.docente,
            'aula':        self.aula,
            'ficha':       self.ficha,
        })
        self.assertIsNotNone(bloque.pk)
        self.assertEqual(bloque.docente, self.docente)
        self.assertEqual(bloque.aula, self.aula)

    def test_crear_bloque_con_colision_lanza_colision_error(self):
        BloqueHorarioService.crear_bloque({
            'dia_semana':  BloqueHorario.DiaSemana.LUNES,
            'hora_inicio': time(6, 0), 'hora_fin': time(8, 0),
            'jornada':     BloqueHorario.Jornada.MANANA,
            'docente':     self.docente,
        })
        with self.assertRaises(ColisionError):
            BloqueHorarioService.crear_bloque({
                'dia_semana':  BloqueHorario.DiaSemana.LUNES,
                'hora_inicio': time(7, 0), 'hora_fin': time(9, 0),
                'jornada':     BloqueHorario.Jornada.MANANA,
                'docente':     self.docente,
            })

    def test_verificar_disponibilidad_slot_libre(self):
        resultado = BloqueHorarioService.verificar_disponibilidad(
            dia=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(6, 0), hora_fin=time(8, 0),
            docente=self.docente, aula=self.aula, ficha=self.ficha,
        )
        self.assertTrue(resultado['disponible'])
        self.assertEqual(resultado['conflictos'], [])

    def test_verificar_disponibilidad_docente_ocupado(self):
        BloqueHorarioService.crear_bloque({
            'dia_semana':  BloqueHorario.DiaSemana.LUNES,
            'hora_inicio': time(6, 0), 'hora_fin': time(8, 0),
            'jornada':     BloqueHorario.Jornada.MANANA,
            'docente':     self.docente,
        })
        resultado = BloqueHorarioService.verificar_disponibilidad(
            dia=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(7, 0), hora_fin=time(9, 0),
            docente=self.docente,
        )
        self.assertFalse(resultado['disponible'])
        self.assertFalse(resultado['docente_disponible'])
        self.assertGreater(len(resultado['conflictos']), 0)

    def test_verificar_disponibilidad_respeta_restriccion_disponibilidad(self):
        """Bug #1 resuelto: verificar_disponibilidad consulta modelo Disponibilidad."""
        from docentes.models.docente_disponibilidad_model import Disponibilidad
        Disponibilidad.objects.create(
            docente=self.docente,
            dia_semana='LUNES',
            hora_inicio=time(6, 0),
            hora_fin=time(8, 0),
            disponible=False,
            motivo='No disponible permanentemente',
            tipo_restriccion=Disponibilidad.TipoRestriccion.PERMANENTE,
        )
        resultado = BloqueHorarioService.verificar_disponibilidad(
            dia=BloqueHorario.DiaSemana.LUNES,
            hora_inicio=time(6, 0), hora_fin=time(8, 0),
            docente=self.docente,
        )
        self.assertFalse(resultado['disponible'])
        self.assertFalse(resultado['docente_disponible'])

    def test_actualizar_bloque_exitoso(self):
        bloque = BloqueHorarioService.crear_bloque({
            'dia_semana':  BloqueHorario.DiaSemana.LUNES,
            'hora_inicio': time(6, 0), 'hora_fin': time(8, 0),
            'jornada':     BloqueHorario.Jornada.MANANA,
        })
        actualizado = BloqueHorarioService.actualizar_bloque(
            bloque, {'jornada': BloqueHorario.Jornada.TARDE}
        )
        self.assertEqual(actualizado.jornada, BloqueHorario.Jornada.TARDE)