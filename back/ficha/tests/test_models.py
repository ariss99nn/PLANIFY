# ficha/tests/test_models.py
from datetime import date
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db.models.deletion import ProtectedError

from ficha.models.ficha_model import Ficha
from ficha.models.ficha_estudiante_model import FichaEstudiante
from ficha.models.ficha_historial_etapa_model import HistorialEtapa
from ficha.tests.factories import make_ficha, make_ficha_estudiante
from users.tests.factories import make_estudiante
from docentes.tests.factories import make_docente


class FichaModelTest(TestCase):

    def test_str_contiene_codigo_y_programa(self):
        ficha = make_ficha()
        s = str(ficha)
        self.assertIn(ficha.codigo_ficha, s)

    def test_estado_default_activa(self):
        self.assertEqual(make_ficha().estado, Ficha.Estado.ACTIVA)
        self.assertEqual(make_ficha().estado, 'ACTIVA')

    def test_etapa_default_lectiva(self):
        self.assertEqual(make_ficha().etapa, Ficha.Etapa.LECTIVA)

    def test_cadena_formacion_default_false(self):
        self.assertFalse(make_ficha().cadena_formacion)

    def test_codigo_ficha_unico(self):
        make_ficha(codigo='UNICO-001')
        with self.assertRaises(Exception):
            Ficha.objects.create(
                codigo_ficha='UNICO-001',
                version=make_ficha().version,
                jornada=Ficha.Jornada.MANANA,
                numero_estudiantes_estimado=20,
                horas_semanales_objetivo=40,
                trimestre=1,
                fecha_inicio=date(2024, 1, 1),
            )

    def test_jefe_grupo_es_docente_no_user(self):
        """jefe_grupo es FK a Docente, no a User."""
        docente = make_docente(email='jefe@test.com')
        ficha = make_ficha(jefe_grupo=docente)
        self.assertEqual(ficha.jefe_grupo, docente)
        self.assertNotEqual(ficha.jefe_grupo, docente.user)

    def test_jefe_grupo_opcional(self):
        ficha = make_ficha(jefe_grupo=None)
        self.assertIsNone(ficha.jefe_grupo)

    def test_jefe_grupo_inactivo_invalido(self):
        docente = make_docente(email='inactive_jefe@test.com', estado=False)
        with self.assertRaises(ValidationError) as ctx:
            Ficha.objects.create(
                codigo_ficha='INACT-JEFE',
                version=make_ficha().version,
                jornada=Ficha.Jornada.MANANA,
                numero_estudiantes_estimado=20,
                horas_semanales_objetivo=40,
                trimestre=1,
                fecha_inicio=date(2024, 1, 1),
                jefe_grupo=docente,
            )
        self.assertIn('jefe_grupo', ctx.exception.message_dict)

    def test_fecha_finalizacion_anterior_a_inicio_invalida(self):
        ficha = make_ficha()
        ficha.fecha_finalizacion = date(2023, 1, 1)
        with self.assertRaises(ValidationError) as ctx:
            ficha.full_clean()
        self.assertIn('fecha_finalizacion', ctx.exception.message_dict)

    def test_trimestre_supera_maximo_invalido(self):
        """trimestre no puede superar programa.trimestres_totales (default=6)."""
        ficha = make_ficha(trimestre=5)
        ficha.trimestre = 99
        with self.assertRaises(ValidationError) as ctx:
            ficha.full_clean()
        self.assertIn('trimestre', ctx.exception.message_dict)

    def test_numero_estudiantes_real_cuenta_solo_activos(self):
        ficha = make_ficha()
        est1 = make_estudiante(email='nr1@test.com')
        est2 = make_estudiante(email='nr2@test.com')
        est3 = make_estudiante(email='nr3@test.com')
        make_ficha_estudiante(ficha=ficha, estudiante=est1, activo=True)
        make_ficha_estudiante(ficha=ficha, estudiante=est2, activo=True)
        make_ficha_estudiante(
            ficha=ficha, estudiante=est3, activo=False,
            fecha_retiro=date(2024, 3, 1),
            motivo_retiro=FichaEstudiante.MotivoRetiro.DESERCION,
        )
        self.assertEqual(ficha.numero_estudiantes_real, 2)

    def test_trimestres_restantes_en_lectiva(self):
        ficha = make_ficha(trimestre=2, etapa=Ficha.Etapa.LECTIVA)
        # programa.trimestres_totales=6, trimestre=2 → restantes=4
        self.assertEqual(ficha.trimestres_restantes, 4)

    def test_trimestres_restantes_en_productiva_es_cero(self):
        ficha = make_ficha(trimestre=6, etapa=Ficha.Etapa.PRODUCTIVA)
        self.assertEqual(ficha.trimestres_restantes, 0)

    def test_avanzar_trimestre_incrementa_en_uno(self):
        ficha = make_ficha(trimestre=1)
        ficha.avanzar_trimestre()
        ficha.refresh_from_db()
        self.assertEqual(ficha.trimestre, 2)

    def test_avanzar_trimestre_en_tope_lanza_error(self):
        ficha = make_ficha(trimestre=6)  # ya en el máximo (trimestres_totales=6)
        with self.assertRaises(ValidationError):
            ficha.avanzar_trimestre()

    def test_ordering_por_fecha_inicio_desc(self):
        make_ficha(fecha_inicio=date(2024, 1, 1))
        make_ficha(fecha_inicio=date(2024, 6, 1))
        make_ficha(fecha_inicio=date(2024, 3, 1))
        fechas = list(Ficha.objects.values_list('fecha_inicio', flat=True))
        self.assertEqual(fechas, sorted(fechas, reverse=True))

    def test_version_protegida_al_eliminar(self):
        ficha = make_ficha()
        with self.assertRaises(ProtectedError):
            ficha.version.delete()


class FichaEstudianteModelTest(TestCase):

    def setUp(self):
        self.ficha = make_ficha()

    def test_str_contiene_nombre_y_codigo_ficha(self):
        est = make_estudiante(email='fe1@test.com', nombre='Carlos')
        fe = make_ficha_estudiante(ficha=self.ficha, estudiante=est)
        s = str(fe)
        self.assertIn('Carlos', s)
        self.assertIn(self.ficha.codigo_ficha, s)

    def test_activo_default_true(self):
        fe = make_ficha_estudiante(ficha=self.ficha)
        self.assertTrue(fe.activo)

    def test_unique_together_ficha_estudiante(self):
        est = make_estudiante(email='unique_fe@test.com')
        make_ficha_estudiante(ficha=self.ficha, estudiante=est)
        with self.assertRaises(Exception):
            FichaEstudiante.objects.create(
                ficha=self.ficha, estudiante=est, activo=True,
            )

    def test_estudiante_ya_tiene_ficha_activa_invalido(self):
        """Un estudiante no puede tener dos fichas activas."""
        est = make_estudiante(email='doble_fe@test.com')
        ficha2 = make_ficha()
        make_ficha_estudiante(ficha=self.ficha, estudiante=est, activo=True)
        with self.assertRaises(ValidationError) as ctx:
            FichaEstudiante.objects.create(
                ficha=ficha2, estudiante=est, activo=True,
            )
        self.assertIn('ficha activa', str(ctx.exception))

    def test_cadena_no_coincide_con_ficha_invalido(self):
        """es_cadena del estudiante debe coincidir con ficha.cadena_formacion."""
        est = make_estudiante(email='cadena_fe@test.com')
        # ficha.cadena_formacion=False pero es_cadena=True → inválido
        with self.assertRaises(ValidationError) as ctx:
            FichaEstudiante.objects.create(
                ficha=self.ficha,   # cadena_formacion=False
                estudiante=est,
                activo=True,
                es_cadena=True,     # incompatible
            )
        self.assertIn('es_cadena', ctx.exception.message_dict)

    def test_desactivar_sin_fecha_retiro_invalido(self):
        est = make_estudiante(email='fecha_fe@test.com')
        fe = make_ficha_estudiante(ficha=self.ficha, estudiante=est)
        fe.activo = False
        fe.motivo_retiro = FichaEstudiante.MotivoRetiro.DESERCION
        with self.assertRaises(ValidationError) as ctx:
            fe.full_clean()
        self.assertIn('fecha_retiro', ctx.exception.message_dict)

    def test_desactivar_sin_motivo_invalido(self):
        est = make_estudiante(email='motivo_fe@test.com')
        fe = make_ficha_estudiante(ficha=self.ficha, estudiante=est)
        fe.activo = False
        fe.fecha_retiro = date(2024, 6, 1)
        with self.assertRaises(ValidationError) as ctx:
            fe.full_clean()
        self.assertIn('motivo_retiro', ctx.exception.message_dict)

    def test_desactivar_con_datos_completos_valido(self):
        est = make_estudiante(email='ok_fe@test.com')
        fe = make_ficha_estudiante(ficha=self.ficha, estudiante=est)
        fe.activo = False
        fe.fecha_retiro = date(2024, 6, 1)
        fe.motivo_retiro = FichaEstudiante.MotivoRetiro.RETIRO_VOLUNTARIO
        fe.full_clean()
        fe.save()
        fe.refresh_from_db()
        self.assertFalse(fe.activo)
        self.assertEqual(fe.motivo_retiro, FichaEstudiante.MotivoRetiro.RETIRO_VOLUNTARIO)


class HistorialEtapaModelTest(TestCase):

    def test_str_contiene_etapas_y_fecha(self):
        ficha = make_ficha(etapa=Ficha.Etapa.LECTIVA)
        h = HistorialEtapa.objects.create(
            ficha=ficha,
            etapa_anterior=Ficha.Etapa.LECTIVA,
            etapa_nueva=Ficha.Etapa.PRODUCTIVA,
            trimestre=3,
        )
        s = str(h)
        self.assertIn(ficha.codigo_ficha, s)
        self.assertIn('LECTIVA', s)
        self.assertIn('PRODUCTIVA', s)

    def test_etapa_anterior_igual_etapa_nueva_invalido(self):
        ficha = make_ficha()
        h = HistorialEtapa(
            ficha=ficha,
            etapa_anterior=Ficha.Etapa.LECTIVA,
            etapa_nueva=Ficha.Etapa.LECTIVA,  # igual → inválido
            trimestre=1,
        )
        with self.assertRaises(ValidationError) as ctx:
            h.full_clean()
        self.assertIn('etapa_nueva', ctx.exception.message_dict)

    def test_signal_crea_historial_al_cambiar_etapa(self):
        ficha = make_ficha(etapa=Ficha.Etapa.LECTIVA)
        self.assertEqual(HistorialEtapa.objects.filter(ficha=ficha).count(), 0)
        ficha.etapa = Ficha.Etapa.PRODUCTIVA
        ficha.save()
        self.assertEqual(HistorialEtapa.objects.filter(ficha=ficha).count(), 1)
        h = HistorialEtapa.objects.get(ficha=ficha)
        self.assertEqual(h.etapa_anterior, Ficha.Etapa.LECTIVA)
        self.assertEqual(h.etapa_nueva, Ficha.Etapa.PRODUCTIVA)

    def test_signal_no_crea_historial_si_etapa_no_cambia(self):
        ficha = make_ficha(etapa=Ficha.Etapa.LECTIVA)
        ficha.horas_semanales_objetivo = 35
        ficha.save()
        self.assertEqual(HistorialEtapa.objects.filter(ficha=ficha).count(), 0)

    def test_signal_registra_trimestre_actual(self):
        ficha = make_ficha(etapa=Ficha.Etapa.LECTIVA, trimestre=4)
        ficha.etapa = Ficha.Etapa.PRODUCTIVA
        ficha.save()
        h = HistorialEtapa.objects.get(ficha=ficha)
        self.assertEqual(h.trimestre, 4)