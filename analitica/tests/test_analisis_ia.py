# analitica/tests/test_analisis_ia.py
from datetime import date, timedelta
from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from users.tests.factories import make_coordinador, make_docente as make_user_docente, get_auth_header
from analitica.models.analitica_snapshot_model import AnaliticaSnapshot
from analitica.services.analisis_ia_service import generar_analisis_dashboard

BASE = '/api/analitica'


def _crear_snapshot(fecha, **overrides):
    datos = dict(
        fichas_activas=10, fichas_lectiva=8, fichas_productiva=2,
        estudiantes_activos=200, deserciones_mes=1, graduados_mes=0,
        reasignaciones_mes=0, docentes_activos=15, docentes_sobrecargados=1,
        aulas_activas=20, aulas_mantenimiento=1, aulas_inactivas=0,
        planes_aprobados=5, planes_pendientes=1, alertas_pendientes=2,
        conflictos_horario_mes=0,
    )
    datos.update(overrides)
    return AnaliticaSnapshot.objects.create(fecha=fecha, **datos)


class AnalisisIAServiceTest(TestCase):

    def test_sin_snapshots_devuelve_none(self):
        self.assertIsNone(generar_analisis_dashboard())

    def test_con_snapshots_calcula_tendencias_reales(self):
        hoy = date.today()
        _crear_snapshot(hoy - timedelta(days=2), estudiantes_activos=180)
        _crear_snapshot(hoy - timedelta(days=1), estudiantes_activos=190)
        _crear_snapshot(hoy, estudiantes_activos=200)

        resultado = generar_analisis_dashboard(dias_ventana=14)

        self.assertIsNotNone(resultado)
        self.assertEqual(resultado['fecha_snapshot'], hoy)
        self.assertEqual(resultado['snapshots_analizados'], 3)
        self.assertIn('analisis', resultado)
        self.assertIsInstance(resultado['analisis'], str)
        self.assertTrue(len(resultado['analisis']) > 0)

    def test_detecta_anomalia_en_metrica_con_pico(self):
        hoy = date.today()
        # Ventana estable en 1 docente sobrecargado...
        for i in range(5, 0, -1):
            _crear_snapshot(hoy - timedelta(days=i), docentes_sobrecargados=1)
        # ...y hoy se dispara a 8 -> debe marcarse como posible anomalía.
        _crear_snapshot(hoy, docentes_sobrecargados=8)

        resultado = generar_analisis_dashboard(dias_ventana=14)

        campos_anomalos = {a['campo'] for a in resultado['anomalias']}
        self.assertIn('docentes_sobrecargados', campos_anomalos)

    def test_no_marca_anomalia_en_cambio_gradual(self):
        hoy = date.today()
        for i in range(5, -1, -1):
            _crear_snapshot(hoy - timedelta(days=i), docentes_sobrecargados=1)

        resultado = generar_analisis_dashboard(dias_ventana=14)

        campos_anomalos = {a['campo'] for a in resultado['anomalias']}
        self.assertNotIn('docentes_sobrecargados', campos_anomalos)

    def test_detecta_mejora_en_metrica_positiva(self):
        """
        MODIFICACIÓN (Módulo 6 - Analítica): el módulo pide detectar
        mejoras, no solo anomalías -- un salto notable hacia arriba en
        una métrica "buena" (estudiantes activos) debe marcarse.
        """
        hoy = date.today()
        for i in range(5, 0, -1):
            _crear_snapshot(hoy - timedelta(days=i), estudiantes_activos=100)
        _crear_snapshot(hoy, estudiantes_activos=180)

        resultado = generar_analisis_dashboard(dias_ventana=14)

        campos_mejora = {m['campo'] for m in resultado['mejoras']}
        self.assertIn('estudiantes_activos', campos_mejora)

    def test_detecta_mejora_en_metrica_inversa_que_baja(self):
        """Una caída notable en deserciones (métrica inversa) es una mejora."""
        hoy = date.today()
        for i in range(5, 0, -1):
            _crear_snapshot(hoy - timedelta(days=i), deserciones_mes=6)
        _crear_snapshot(hoy, deserciones_mes=0)

        resultado = generar_analisis_dashboard(dias_ventana=14)

        campos_mejora = {m['campo'] for m in resultado['mejoras']}
        self.assertIn('deserciones_mes', campos_mejora)


class AnalisisIAViewTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.coord = make_coordinador(email='coord_ia@t.com')
        self.docente_user = make_user_docente(email='doc_ia@t.com')

    def test_sin_snapshots_responde_200_con_mensaje(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BASE}/analisis-ia/', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertIn('mensaje', r.data)

    def test_docente_no_accede(self):
        headers = get_auth_header(self.client, self.docente_user)
        r = self.client.get(f'{BASE}/analisis-ia/', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(self.client.get(f'{BASE}/analisis-ia/').status_code, 401)

    @patch('reportes.services.ia_narrativa.generar_analisis_estadistico')
    def test_con_snapshot_devuelve_analisis(self, mock_generar):
        mock_generar.return_value = (
            'RESUMEN EJECUTIVO\nTexto de prueba generado por el mock.'
        )
        _crear_snapshot(date.today())

        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BASE}/analisis-ia/', **headers)

        self.assertEqual(r.status_code, 200)
        self.assertIn('RESUMEN EJECUTIVO', r.data['analisis'])
        mock_generar.assert_called_once()
