# analitica/tests/test_snapshot_list.py
from datetime import date, timedelta

from django.test import TestCase
from rest_framework.test import APIClient

from users.tests.factories import make_coordinador, get_auth_header
from analitica.models.analitica_snapshot_model import AnaliticaSnapshot

BASE = '/api/analitica'


class SnapshotListFechaFilterTest(TestCase):
    """
    MODIFICACIÓN (Módulo 6 - Analítica): antes /snapshots/ solo permitía
    "traer los N más recientes" -- no había forma de acotar por rango de
    fechas, a pesar de que el módulo pide explícitamente "permitir
    análisis por fechas".
    """

    def setUp(self):
        self.client = APIClient()
        self.coord = make_coordinador(email='coord_snap@t.com')
        hoy = date.today()
        for i in range(10):
            AnaliticaSnapshot.objects.create(
                fecha=hoy - timedelta(days=i),
                fichas_activas=i,
            )

    def test_sin_filtro_devuelve_todos_hasta_el_limite(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BASE}/snapshots/?limite=100', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data), 10)

    def test_filtra_por_fecha_desde(self):
        hoy = date.today()
        desde = (hoy - timedelta(days=3)).isoformat()
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BASE}/snapshots/?limite=100&fecha_desde={desde}', **headers)
        self.assertEqual(r.status_code, 200)
        # días 0,1,2,3 desde hoy -> 4 snapshots
        self.assertEqual(len(r.data), 4)

    def test_filtra_por_rango_completo(self):
        hoy = date.today()
        desde = (hoy - timedelta(days=5)).isoformat()
        hasta = (hoy - timedelta(days=2)).isoformat()
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(
            f'{BASE}/snapshots/?limite=100&fecha_desde={desde}&fecha_hasta={hasta}',
            **headers,
        )
        self.assertEqual(r.status_code, 200)
        # días 2,3,4,5 -> 4 snapshots
        self.assertEqual(len(r.data), 4)

    def test_fecha_desde_mayor_que_hasta_retorna_400(self):
        hoy = date.today()
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(
            f'{BASE}/snapshots/?fecha_desde={hoy.isoformat()}'
            f'&fecha_hasta={(hoy - timedelta(days=1)).isoformat()}',
            **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_fecha_formato_invalido_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BASE}/snapshots/?fecha_desde=03-07-2026', **headers)
        self.assertEqual(r.status_code, 400)
