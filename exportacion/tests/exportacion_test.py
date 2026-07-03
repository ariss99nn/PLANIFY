# exportacion/tests/exportacion_test.py
"""
Tests del módulo exportacion.

BUG DE URL: mismo double-prefix que competencia.
core/urls.py monta exportacion_urlpatterns en 'api/exportar/' pero
los patterns tienen 'exportar/' como primer segmento.
URL real del endpoint: /api/exportar/exportar/
"""
from django.test import TestCase
from rest_framework.test import APIClient

from users.tests.factories import (
    make_coordinador, make_docente, get_auth_header,
)
from exportacion.services.exportacion_service import ExportacionService
from exportacion.models.exportacion_model import RegistroExportacion
from ficha.tests.factories import make_ficha, make_ficha_estudiante
from docentes.tests.factories import make_docente as make_docente_profile
from users.tests.factories import make_estudiante

# URL real con doble prefijo (bug de URL structure)
EXP_URL = '/api/exportar/exportar/'
LOG_URL = '/api/exportar/exportaciones/log/'


# ─────────────────────────────────────────────────────────────────────────────
# Tests del Service (unitarios, sin HTTP)
# ─────────────────────────────────────────────────────────────────────────────

class ExportacionServiceTest(TestCase):

    def test_exportar_fichas_retorna_headers_y_rows(self):
        make_ficha()
        headers, rows = ExportacionService.exportar_fichas({})
        self.assertIsInstance(headers, list)
        self.assertGreater(len(headers), 0)
        self.assertIsInstance(rows, list)

    def test_exportar_fichas_headers_correctos(self):
        headers, _ = ExportacionService.exportar_fichas({})
        self.assertIn('codigo_ficha', headers)
        self.assertIn('programa',     headers)
        self.assertIn('estado',       headers)

    def test_exportar_docentes_retorna_headers_y_rows(self):
        make_docente_profile(email='exp_doc@t.com')
        headers, rows = ExportacionService.exportar_docentes({})
        self.assertIsInstance(headers, list)
        self.assertGreater(len(headers), 0)

    def test_exportar_horarios_retorna_headers(self):
        headers, rows = ExportacionService.exportar_horarios({})
        self.assertIsInstance(headers, list)
        self.assertIn('dia',       headers)
        self.assertIn('docente',   headers)

    def test_exportar_estudiantes_retorna_headers(self):
        est   = make_estudiante(email='exp_est@t.com')
        ficha = make_ficha()
        make_ficha_estudiante(ficha=ficha, estudiante=est, activo=True)
        headers, rows = ExportacionService.exportar_estudiantes({})
        self.assertIn('nombre',  headers)
        self.assertIn('email',   headers)
        self.assertIn('ficha',   headers)

    def test_exportar_aulas_retorna_headers(self):
        from aulas.tests.factories import make_aula
        make_aula()
        headers, rows = ExportacionService.exportar_aulas({})
        self.assertIn('codigo_aula', headers)
        self.assertIn('estado',      headers)

    def test_exportar_planes_retorna_headers(self):
        from planificacion.tests.factories import make_plan
        make_plan()
        headers, rows = ExportacionService.exportar_planes({})
        self.assertIn('ficha',     headers)
        self.assertIn('estado',    headers)
        self.assertIn('trimestre', headers)

    def test_exportar_competencias_retorna_headers(self):
        from competencia.tests.factories import make_competencia
        make_competencia()
        headers, rows = ExportacionService.exportar_competencias({})
        self.assertIn('competencia', headers)
        self.assertIn('programa',    headers)

    def test_modulo_invalido_lanza_value_error(self):
        with self.assertRaises(ValueError):
            ExportacionService.exportar('MODULO_INEXISTENTE', {})

    def test_a_csv_retorna_bytes_utf8_bom(self):
        hdrs = ['col1', 'col2']
        rows = [['val1', 'val2']]
        csv_bytes = ExportacionService.a_csv(hdrs, rows)
        self.assertIsInstance(csv_bytes, bytes)
        self.assertTrue(csv_bytes.startswith(b'\xef\xbb\xbf'))  # UTF-8 BOM

    def test_a_csv_sanitiza_formula_injection(self):
        hdrs = ['nombre']
        rows = [['=CMD|EVIL'], ['+hack'], ['-moo'], ['@bad']]
        csv_bytes = ExportacionService.a_csv(hdrs, rows)
        contenido = csv_bytes.decode('utf-8-sig')
        self.assertNotIn('=CMD',  contenido)
        self.assertIn("'=CMD",    contenido)
        self.assertNotIn('+hack', contenido)
        self.assertIn("'+hack",   contenido)

    def test_a_csv_valores_seguros_no_se_escapan(self):
        hdrs = ['valor']
        rows = [['texto normal'], ['123'], ['otro 456']]
        csv_bytes = ExportacionService.a_csv(hdrs, rows)
        contenido = csv_bytes.decode('utf-8-sig')
        self.assertIn('texto normal', contenido)
        self.assertIn('123',          contenido)

    def test_a_excel_retorna_bytes_xlsx(self):
        hdrs = ['col1', 'col2']
        rows = [['val1', 'val2']]
        excel_bytes = ExportacionService.a_excel(hdrs, rows)
        self.assertIsInstance(excel_bytes, bytes)
        # ZIP header de XLSX
        self.assertTrue(excel_bytes.startswith(b'PK'))


# ─────────────────────────────────────────────────────────────────────────────
# Tests de la Vista (integración)
# ─────────────────────────────────────────────────────────────────────────────

class ExportacionViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_exp@t.com')
        self.docente = make_docente(email='doc_exp@t.com')

    def test_exportar_fichas_csv_retorna_200(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(EXP_URL, {
            'modulo':  'FICHAS',
            'formato': 'CSV',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertIn('text/csv', r['Content-Type'])

    def test_exportar_docentes_excel(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(EXP_URL, {
            'modulo':  'DOCENTES',
            'formato': 'EXCEL',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertIn('spreadsheetml', r['Content-Type'])

    def test_exportar_horarios_csv(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(EXP_URL, {
            'modulo':  'HORARIOS',
            'formato': 'CSV',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 200)

    def test_exportar_estudiantes_csv(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(EXP_URL, {
            'modulo':  'ESTUDIANTES',
            'formato': 'CSV',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 200)

    def test_exportar_aulas_csv(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(EXP_URL, {
            'modulo':  'AULAS',
            'formato': 'CSV',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 200)

    def test_exportar_planes_csv(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(EXP_URL, {
            'modulo':  'PLANES',
            'formato': 'CSV',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 200)

    def test_exportar_competencias_csv(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(EXP_URL, {
            'modulo':  'COMPETENCIAS',
            'formato': 'CSV',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 200)

    def test_modulo_invalido_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(EXP_URL, {
            'modulo':  'INVALIDO',
            'formato': 'CSV',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_formato_invalido_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(EXP_URL, {
            'modulo':  'FICHAS',
            'formato': 'DESCONOCIDO',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_docente_no_puede_exportar(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.post(EXP_URL, {
            'modulo':  'FICHAS',
            'formato': 'CSV',
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        r = self.client.post(EXP_URL, {
            'modulo':  'FICHAS',
            'formato': 'CSV',
        }, format='json')
        self.assertEqual(r.status_code, 401)

    def test_exportacion_exitosa_registra_auditoria(self):
        """Exportar crea un RegistroExportacion de auditoría."""
        headers = get_auth_header(self.client, self.coord)
        count_antes = RegistroExportacion.objects.count()
        self.client.post(EXP_URL, {
            'modulo':  'FICHAS',
            'formato': 'CSV',
        }, format='json', **headers)
        self.assertGreater(
            RegistroExportacion.objects.count(), count_antes
        )

    def test_log_exportaciones_solo_gestores(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(LOG_URL, **headers)
        self.assertEqual(r.status_code, 200)

    def test_log_exportaciones_docente_sin_acceso(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.get(LOG_URL, **headers)
        self.assertEqual(r.status_code, 403)


# ─────────────────────────────────────────────────────────────────────────────
# reportes/tests/test_reportes.py
# ─────────────────────────────────────────────────────────────────────────────

class ReporteFactoryTest(TestCase):
    """
    Verifica que todos los TipoReporte declarados en el modelo
    tengan un generador registrado en ReporteFactory.

    En la auditoría se detectó que HORARIOS, COMPETENCIAS y PLANES
    no tenían generador — ahora sí deben tenerlo.
    """

    def test_todos_los_tipos_tienen_generador(self):
        from reportes.services.reporte_factory import ReporteFactory
        from reportes.models.reporte_generado_model import ReporteGenerado

        tipos_declarados = [c[0] for c in ReporteGenerado.TipoReporte.choices]
        for tipo in tipos_declarados:
            try:
                generador = ReporteFactory.obtener(tipo)
                self.assertIsNotNone(
                    generador,
                    f'TipoReporte.{tipo} retornó None del factory.',
                )
            except (KeyError, ValueError) as e:
                self.fail(
                    f'TipoReporte.{tipo} no tiene generador en ReporteFactory: {e}'
                )

    def test_tipo_inexistente_lanza_excepcion(self):
        from reportes.services.reporte_factory import ReporteFactory
        with self.assertRaises((KeyError, ValueError)):
            ReporteFactory.obtener('TIPO_QUE_NO_EXISTE')

    def test_generador_fichas_tiene_headers_y_queryset(self):
        from reportes.services.generators.ficha_generator import FichaReportGenerator
        gen = FichaReportGenerator(filtros={})
        hdrs = gen._get_headers()
        self.assertIsInstance(hdrs, list)
        self.assertGreater(len(hdrs), 0)

    def test_generador_horarios_headers_correctos(self):
        from reportes.services.generators.horario_generator import HorarioReportGenerator
        gen = HorarioReportGenerator(filtros={})
        hdrs = gen._get_headers()
        self.assertIn('Día',     hdrs)
        self.assertIn('Docente', hdrs)
        self.assertIn('Aula',    hdrs)

    def test_generador_competencias_headers_correctos(self):
        from reportes.services.generators.competencia_generator import CompetenciaReportGenerator
        gen = CompetenciaReportGenerator(filtros={})
        hdrs = gen._get_headers()
        self.assertIn('Competencia', hdrs)
        self.assertIn('Programa',    hdrs)

    def test_generador_planes_headers_correctos(self):
        from reportes.services.generators.plan_generator import PlanReportGenerator
        gen = PlanReportGenerator(filtros={})
        hdrs = gen._get_headers()
        self.assertIn('Estado', hdrs)
        self.assertIn('Ficha',  hdrs)


class ReporteSolicitarViewTest(TestCase):
    """
    Tests del endpoint POST /api/reportes/solicitar/
    Genera el reporte via Celery (tarea asíncrona).
    """

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_rep@t.com')
        self.docente = make_docente(email='doc_rep@t.com')

    def test_coordinador_solicita_reporte_fichas(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post('/api/reportes/solicitar/', {
            'tipo':    'FICHAS',
            'filtros': {},
        }, format='json', **headers)
        self.assertIn(r.status_code, [200, 201, 202])

    def test_coordinador_solicita_reporte_horarios(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post('/api/reportes/solicitar/', {
            'tipo':    'HORARIOS',
            'filtros': {},
        }, format='json', **headers)
        self.assertIn(r.status_code, [200, 201, 202])

    def test_tipo_invalido_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post('/api/reportes/solicitar/', {
            'tipo':    'INVALIDO',
            'filtros': {},
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_docente_no_puede_solicitar(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.post('/api/reportes/solicitar/', {
            'tipo':    'FICHAS',
            'filtros': {},
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        r = self.client.post('/api/reportes/solicitar/', {
            'tipo':    'FICHAS',
            'filtros': {},
        }, format='json')
        self.assertEqual(r.status_code, 401)


class NovedadViewTest(TestCase):
    """Tests del endpoint de novedades (/api/reportes/)."""

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_nov@t.com')
        self.docente = make_docente(email='doc_nov@t.com')

    def test_coordinador_lista_novedades(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get('/api/reportes/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_docente_no_puede_listar_novedades(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.get('/api/reportes/', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(
            self.client.get('/api/reportes/').status_code, 401
        )


# ─────────────────────────────────────────────────────────────────────────────
# analitica/tests/test_dashboard.py
# ─────────────────────────────────────────────────────────────────────────────

class DashboardViewTest(TestCase):
    """
    Tests del endpoint de analítica.
    URL real: /api/analitica/ (DashboardView) y /api/analitica/snapshots/
    """

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_dash@t.com')
        self.admin   = make_coordinador(email='admin_dash@t.com')
        self.docente = make_docente(email='doc_dash@t.com')

    def test_coordinador_accede_dashboard(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get('/api/analitica/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_docente_no_accede_dashboard(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.get('/api/analitica/', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(
            self.client.get('/api/analitica/').status_code, 401
        )

    def test_sin_snapshot_respuesta_tiene_datos_vacios_o_mensaje(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get('/api/analitica/', **headers)
        self.assertEqual(r.status_code, 200)
        # La respuesta puede tener snapshot=null o datos en cero
        self.assertTrue(
            'snapshot' in r.data or
            'mensaje'  in r.data or
            'fichas_activas' in r.data
        )

    def test_con_snapshot_retorna_datos(self):
        from analitica.models.analitica_snapshot_model import AnaliticaSnapshot
        from django.utils import timezone
        snap = AnaliticaSnapshot.objects.create(
            fecha=timezone.now().date(),
            fichas_activas=5,
            estudiantes_activos=120,
            docentes_activos=8,
        )
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get('/api/analitica/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_lista_snapshots(self):
        from analitica.models.analitica_snapshot_model import AnaliticaSnapshot
        from django.utils import timezone
        from datetime import timedelta
        AnaliticaSnapshot.objects.create(
            fecha=timezone.now().date() - timedelta(days=1),
            fichas_activas=3,
        )
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get('/api/analitica/snapshots/', **headers)
        self.assertEqual(r.status_code, 200)


class SnapshotTaskTest(TestCase):
    """Tests de la tarea Celery generar_snapshot_diario."""

    def test_snapshot_diario_crea_registro(self):
        from analitica.tasks.analitica_task import generar_snapshot_diario
        from analitica.models.analitica_snapshot_model import AnaliticaSnapshot
        from django.utils import timezone

        hoy = timezone.now().date()
        self.assertFalse(AnaliticaSnapshot.objects.filter(fecha=hoy).exists())
        resultado = generar_snapshot_diario()
        self.assertIsNotNone(resultado)
        self.assertTrue(AnaliticaSnapshot.objects.filter(fecha=hoy).exists())

    def test_snapshot_diario_idempotente(self):
        """Segunda llamada el mismo día retorna None sin duplicar."""
        from analitica.tasks.analitica_task import generar_snapshot_diario
        from analitica.models.analitica_snapshot_model import AnaliticaSnapshot
        from django.utils import timezone

        generar_snapshot_diario()
        resultado2 = generar_snapshot_diario()
        self.assertIsNone(resultado2)
        self.assertEqual(
            AnaliticaSnapshot.objects.filter(fecha=timezone.now().date()).count(),
            1,
        )

    def test_snapshot_campos_inicializan_en_cero(self):
        from analitica.tasks.analitica_task import generar_snapshot_diario
        from analitica.models.analitica_snapshot_model import AnaliticaSnapshot
        from django.utils import timezone

        generar_snapshot_diario()
        snap = AnaliticaSnapshot.objects.get(fecha=timezone.now().date())
        # Sin datos en BD → todo en cero
        self.assertEqual(snap.fichas_activas, 0)
        self.assertEqual(snap.estudiantes_activos, 0)
        self.assertEqual(snap.docentes_activos, 0)

    def test_snapshot_cuenta_fichas_activas(self):
        from analitica.tasks.analitica_task import generar_snapshot_diario
        from analitica.models.analitica_snapshot_model import AnaliticaSnapshot
        from django.utils import timezone
        from ficha.tests.factories import make_ficha
        from ficha.models.ficha_model import Ficha

        make_ficha(estado=Ficha.Estado.ACTIVA)
        make_ficha(estado=Ficha.Estado.ACTIVA)
        make_ficha(estado=Ficha.Estado.INACTIVA)

        generar_snapshot_diario()
        snap = AnaliticaSnapshot.objects.get(fecha=timezone.now().date())
        self.assertEqual(snap.fichas_activas, 2)

    def test_snapshot_cuenta_docentes_activos(self):
        from analitica.tasks.analitica_task import generar_snapshot_diario
        from analitica.models.analitica_snapshot_model import AnaliticaSnapshot
        from django.utils import timezone
        from docentes.tests.factories import make_docente, make_docente_inactivo

        make_docente(email='act1@t.com')
        make_docente(email='act2@t.com')
        make_docente_inactivo(email='inact@t.com')

        generar_snapshot_diario()
        snap = AnaliticaSnapshot.objects.get(fecha=timezone.now().date())
        self.assertEqual(snap.docentes_activos, 2)