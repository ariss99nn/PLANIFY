# alertas/tests/test_models.py
"""
Tests del modelo Alerta.
"""
from datetime import timedelta
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone

from alertas.models.alerta_model import Alerta
from users.tests.factories import make_docente, make_coordinador, make_estudiante


def _make_alerta(tipo=Alerta.TipoAlerta.DISPONIBILIDAD,
                 destinatario=None, **kwargs):
    """Helper: crea Alerta simple."""
    if destinatario is None:
        destinatario = make_docente(email=f'dest_{Alerta.objects.count()}@t.com')
    return Alerta.objects.create(
        tipo=tipo,
        descripcion='Test alerta',
        formato_alerta=Alerta.FormatoAlerta.APP,
        destinatario=destinatario,
        **kwargs,
    )


class AlertaModelTest(TestCase):

    def setUp(self):
        self.docente = make_docente(email='doc_alerta@t.com')

    # ── __str__ ────────────────────────────────────────────────────────────────

    def test_str_contiene_tipo_y_estado(self):
        alerta = _make_alerta(destinatario=self.docente)
        s = str(alerta)
        self.assertIn('Disponibilidad', s)
        self.assertIn('Pendiente', s)

    # ── Valores por defecto ────────────────────────────────────────────────────

    def test_estado_default_pendiente(self):
        alerta = _make_alerta(destinatario=self.docente)
        self.assertEqual(alerta.estado, Alerta.EstadoAlerta.PENDIENTE)

    def test_formato_default_app(self):
        alerta = _make_alerta(destinatario=self.docente)
        self.assertEqual(alerta.formato_alerta, Alerta.FormatoAlerta.APP)

    def test_fecha_lectura_none_por_defecto(self):
        alerta = _make_alerta(destinatario=self.docente)
        self.assertIsNone(alerta.fecha_lectura)

    # ── Validaciones clean() ───────────────────────────────────────────────────

    def test_conflicto_sin_bloque_origen_invalido(self):
        """Alerta CONFLICTO requiere bloque_origen."""
        with self.assertRaises(ValidationError) as ctx:
            Alerta.objects.create(
                tipo=Alerta.TipoAlerta.CONFLICTO,
                descripcion='Sin bloque',
                destinatario=self.docente,
                bloque_origen=None,
            )
        self.assertIn('bloque_origen', ctx.exception.message_dict)

    def test_disponibilidad_sin_destinatario_invalido(self):
        """Alertas no-SISTEMA requieren destinatario."""
        with self.assertRaises(ValidationError) as ctx:
            Alerta.objects.create(
                tipo=Alerta.TipoAlerta.DISPONIBILIDAD,
                descripcion='Sin dest',
                destinatario=None,
            )
        self.assertIn('destinatario', ctx.exception.message_dict)

    def test_sistema_sin_destinatario_es_valido(self):
        """Alertas de SISTEMA pueden no tener destinatario."""
        alerta = Alerta.objects.create(
            tipo=Alerta.TipoAlerta.SISTEMA,
            descripcion='Mantenimiento programado.',
        )
        self.assertIsNone(alerta.destinatario)
        self.assertIsNotNone(alerta.pk)

    # ── marcar_leida() ────────────────────────────────────────────────────────

    def test_marcar_leida_cambia_estado_y_fecha(self):
        alerta = _make_alerta(destinatario=self.docente)
        alerta.marcar_leida()
        alerta.refresh_from_db()
        self.assertEqual(alerta.estado, Alerta.EstadoAlerta.LEIDA)
        self.assertIsNotNone(alerta.fecha_lectura)
        self.assertLessEqual(
            alerta.fecha_lectura, timezone.now() + timedelta(seconds=1)
        )

    def test_marcar_leida_idempotente(self):
        """Llamar marcar_leida() dos veces no cambia fecha_lectura."""
        alerta = _make_alerta(destinatario=self.docente)
        alerta.marcar_leida()
        alerta.refresh_from_db()
        primera = alerta.fecha_lectura

        alerta.marcar_leida()  # segunda llamada
        alerta.refresh_from_db()
        self.assertEqual(alerta.fecha_lectura, primera)

    def test_marcar_leida_ya_leida_no_actualiza(self):
        alerta = _make_alerta(
            destinatario=self.docente,
            estado=Alerta.EstadoAlerta.LEIDA,
        )
        # La primera vez ya está leída; no debe cambiar fecha_lectura si ya la tiene
        alerta.marcar_leida()
        alerta.refresh_from_db()
        self.assertEqual(alerta.estado, Alerta.EstadoAlerta.LEIDA)

    # ── Ordering ──────────────────────────────────────────────────────────────

    def test_ordering_por_fecha_creacion_desc(self):
        a1 = _make_alerta(destinatario=self.docente)
        a2 = _make_alerta(destinatario=self.docente)
        ids = list(Alerta.objects.values_list('pk', flat=True))
        # La más reciente primero
        self.assertEqual(ids[0], a2.pk)


class AlertaSignalTest(TestCase):
    """
    Tests de la señal detectar_conflictos_horario.
    No se necesita mock del channel layer porque la señal
    solo crea objetos en BD y delega WS a notificaciones_signals.
    """

    def setUp(self):
        from docentes.tests.factories import make_docente as make_docente_profile
        from aulas.tests.factories import make_aula
        from ficha.tests.factories import make_ficha

        self.docente = make_docente_profile(email='sig_doc@t.com')
        self.aula    = make_aula()
        self.ficha   = make_ficha()

    def test_crear_bloque_sin_colision_no_crea_alerta(self):
        from bhorario.services.bloque_service import BloqueHorarioService
        from bhorario.models.bloque_horario_model import BloqueHorario
        from datetime import time

        BloqueHorarioService.crear_bloque({
            'dia_semana':  BloqueHorario.DiaSemana.LUNES,
            'hora_inicio': time(6, 0), 'hora_fin': time(8, 0),
            'jornada':     BloqueHorario.Jornada.MANANA,
            'docente':     self.docente,
        })
        # Sin conflictos → sin alertas
        self.assertEqual(
            Alerta.objects.filter(tipo=Alerta.TipoAlerta.CONFLICTO).count(), 0
        )

    def test_update_bloque_no_dispara_senal(self):
        """La señal solo actúa en created=True."""
        from bhorario.tests.factories import make_bloque
        from bhorario.models.bloque_horario_model import BloqueHorario

        bloque = make_bloque(docente=self.docente)
        count_antes = Alerta.objects.count()

        # Update no debe crear alertas adicionales
        bloque.jornada = BloqueHorario.Jornada.TARDE
        bloque.save(update_fields=['jornada'])

        self.assertEqual(Alerta.objects.count(), count_antes)

    def test_bloque_sin_docente_no_dispara_senal(self):
        """Si el bloque no tiene docente, la señal no hace nada."""
        from bhorario.tests.factories import make_bloque

        count_antes = Alerta.objects.count()
        make_bloque(docente=None)  # sin docente
        self.assertEqual(Alerta.objects.count(), count_antes)