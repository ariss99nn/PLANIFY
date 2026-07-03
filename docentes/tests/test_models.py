# docentes/tests/test_models.py
"""
Tests del módulo docentes: Docente, HabilitacionDocente, Disponibilidad.
"""
from datetime import date, time
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from docentes.models.docente_model import Docente
from docentes.models.docente_habilitacion_model import HabilitacionDocente
from docentes.models.docente_disponibilidad_model import Disponibilidad
from docentes.tests.factories import make_docente, make_docente_user, make_docente_inactivo
from competencia.tests.factories import make_asignatura
from programa.tests.factories import make_modulo


class DocenteModelTest(TestCase):

    def test_str_contiene_nombre_completo_y_especialidad(self):
        d = make_docente(email='str@test.com', especialidad='Redes')
        s = str(d)
        self.assertIn('Redes', s)
        self.assertIn(d.user.nombre, s)

    def test_estado_default_true(self):
        self.assertTrue(make_docente().estado)

    def test_imagen_es_opcional(self):
        self.assertFalse(bool(make_docente().imagen))

    def test_horas_max_semanales_default_40(self):
        self.assertEqual(make_docente().horas_max_semanales, 40)

    def test_permite_horas_extra_default_false(self):
        self.assertFalse(make_docente().permite_horas_extra)

    def test_horas_extra_autorizadas_default_0(self):
        self.assertEqual(make_docente().horas_extra_autorizadas, 0)

    def test_horas_max_efectivas_sin_extra(self):
        d = make_docente()
        d.horas_max_semanales = 40
        d.permite_horas_extra = False
        d.horas_extra_autorizadas = 0
        self.assertEqual(d.horas_max_efectivas, 40)

    def test_horas_max_efectivas_con_extra(self):
        d = make_docente()
        d.horas_max_semanales = 40
        d.permite_horas_extra = True
        d.horas_extra_autorizadas = 8
        self.assertEqual(d.horas_max_efectivas, 48)

    def test_horas_extra_sin_permite_extra_invalido(self):
        d = Docente(
            user=make_docente_user(email='hce@test.com'),
            especialidad='Test',
            horas_max_semanales=40,
            permite_horas_extra=False,
            horas_extra_autorizadas=4,
        )
        with self.assertRaises(ValidationError) as ctx:
            d.full_clean()
        self.assertIn('horas_extra_autorizadas', ctx.exception.message_dict)

    def test_permite_extra_sin_horas_invalido(self):
        d = Docente(
            user=make_docente_user(email='pew@test.com'),
            especialidad='Test',
            horas_max_semanales=40,
            permite_horas_extra=True,
            horas_extra_autorizadas=0,
        )
        with self.assertRaises(ValidationError) as ctx:
            d.full_clean()
        self.assertIn('horas_extra_autorizadas', ctx.exception.message_dict)

    def test_one_to_one_user_unico(self):
        user = make_docente_user(email='uno@test.com')
        make_docente(user=user)
        with self.assertRaises(Exception):
            Docente.objects.create(
                user=user,
                especialidad='Segunda',
                horas_max_semanales=20,
            )

    def test_ordering_por_apellido_y_nombre(self):
        make_docente(email='z@test.com', nombre='Zara')
        make_docente(email='a@test.com', nombre='Ana')
        apellidos = list(
            Docente.objects.values_list('user__apellido', flat=True)
        )
        self.assertEqual(apellidos, sorted(apellidos))

    def test_nombre_completo_via_user(self):
        user = make_docente_user(
            email='nc@test.com', nombre='María', apellido='González'
        )
        d = make_docente(user=user)
        self.assertEqual(d.user.nombre_completo, 'María González')


class HabilitacionDocenteModelTest(TestCase):

    def setUp(self):
        self.docente    = make_docente(email='hab@test.com')
        self.asignatura = make_asignatura()
        self.modulo     = make_modulo()

    def test_habilitacion_por_asignatura(self):
        h = HabilitacionDocente.objects.create(
            docente=self.docente,
            nivel=HabilitacionDocente.Nivel.ASIGNATURA,
            asignatura=self.asignatura,
            activo=True,
            fecha_desde=date(2024, 1, 1),
        )
        self.assertEqual(h.nivel, HabilitacionDocente.Nivel.ASIGNATURA)
        self.assertTrue(h.activo)

    def test_habilitacion_por_modulo(self):
        h = HabilitacionDocente.objects.create(
            docente=self.docente,
            nivel=HabilitacionDocente.Nivel.MODULO,
            modulo=self.modulo,
            activo=True,
            fecha_desde=date(2024, 1, 1),
        )
        self.assertEqual(h.nivel, HabilitacionDocente.Nivel.MODULO)

    def test_nivel_asignatura_sin_asignatura_invalido(self):
        h = HabilitacionDocente(
            docente=self.docente,
            nivel=HabilitacionDocente.Nivel.ASIGNATURA,
            asignatura=None,
            fecha_desde=date(2024, 1, 1),
        )
        with self.assertRaises(ValidationError) as ctx:
            h.full_clean()
        self.assertIn('asignatura', ctx.exception.message_dict)

    def test_nivel_modulo_sin_modulo_invalido(self):
        h = HabilitacionDocente(
            docente=self.docente,
            nivel=HabilitacionDocente.Nivel.MODULO,
            modulo=None,
            fecha_desde=date(2024, 1, 1),
        )
        with self.assertRaises(ValidationError) as ctx:
            h.full_clean()
        self.assertIn('modulo', ctx.exception.message_dict)

    def test_fecha_hasta_anterior_a_desde_invalida(self):
        h = HabilitacionDocente(
            docente=self.docente,
            nivel=HabilitacionDocente.Nivel.ASIGNATURA,
            asignatura=self.asignatura,
            fecha_desde=date(2024, 6, 1),
            fecha_hasta=date(2024, 1, 1),
        )
        with self.assertRaises(ValidationError) as ctx:
            h.full_clean()
        self.assertIn('fecha_hasta', ctx.exception.message_dict)

    def test_activo_default_true(self):
        h = HabilitacionDocente.objects.create(
            docente=self.docente,
            nivel=HabilitacionDocente.Nivel.ASIGNATURA,
            asignatura=self.asignatura,
            fecha_desde=date(2024, 1, 1),
        )
        self.assertTrue(h.activo)


class DisponibilidadModelTest(TestCase):

    def setUp(self):
        self.docente = make_docente(email='disp@test.com')

    def _make_disp(self, **kwargs):
        defaults = {
            'docente':     self.docente,
            'dia_semana':  Disponibilidad.DiaSemana.LUNES,
            'hora_inicio': time(6, 0),
            'hora_fin':    time(8, 0),
            'disponible':  True,
            'tipo_restriccion': Disponibilidad.TipoRestriccion.PERMANENTE,
        }
        defaults.update(kwargs)
        return Disponibilidad.objects.create(**defaults)

    def test_crear_disponibilidad_permanente(self):
        d = self._make_disp()
        self.assertEqual(d.tipo_restriccion, Disponibilidad.TipoRestriccion.PERMANENTE)
        self.assertTrue(d.disponible)

    def test_hora_inicio_mayor_hora_fin_invalido(self):
        with self.assertRaises(ValidationError) as ctx:
            self._make_disp(hora_inicio=time(10, 0), hora_fin=time(8, 0))
        self.assertIn('hora_fin', ctx.exception.message_dict)

    def test_hora_inicio_igual_hora_fin_invalido(self):
        with self.assertRaises(ValidationError) as ctx:
            self._make_disp(hora_inicio=time(8, 0), hora_fin=time(8, 0))
        self.assertIn('hora_fin', ctx.exception.message_dict)

    def test_no_disponible_requiere_motivo(self):
        with self.assertRaises(ValidationError) as ctx:
            self._make_disp(disponible=False, motivo='')
        self.assertIn('motivo', ctx.exception.message_dict)

    def test_no_disponible_con_motivo_valido(self):
        d = self._make_disp(
            disponible=False, motivo='Compromiso familiar permanente'
        )
        self.assertFalse(d.disponible)
        self.assertTrue(d.motivo)

    def test_temporal_requiere_fechas(self):
        with self.assertRaises(ValidationError) as ctx:
            self._make_disp(
                tipo_restriccion=Disponibilidad.TipoRestriccion.TEMPORAL,
                # Sin fecha_inicio_restriccion ni fecha_fin_restriccion
            )
        self.assertIn('tipo_restriccion', ctx.exception.message_dict)

    def test_temporal_con_fechas_valido(self):
        d = self._make_disp(
            tipo_restriccion=Disponibilidad.TipoRestriccion.TEMPORAL,
            fecha_inicio_restriccion=date(2024, 1, 1),
            fecha_fin_restriccion=date(2024, 3, 31),
        )
        self.assertEqual(d.tipo_restriccion, Disponibilidad.TipoRestriccion.TEMPORAL)