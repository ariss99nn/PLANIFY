# aulas/tests/test_views.py
"""
Tests de las vistas del módulo aulas.

CORRECCIONES:
- URL base /api/ (sin /v1/).
- make_aula incluye piso=1 correctamente.
- Aula.Estado y TipoAula usan valores cortos.
- Estudiantes NO tienen acceso a aulas (CanManageAula).
"""
from django.test import TestCase
from rest_framework.test import APIClient

from users.tests.factories import (
    make_coordinador, make_docente, make_estudiante, get_auth_header,
)
from aulas.tests.factories import make_aula, make_bloque, make_equipamiento
from aulas.models.aula_model import Aula
from aulas.models.bloque_model import Bloque
from aulas.models.equipamiento_model import Equipamiento

BLOQUES = '/api/bloques'
EQUIP   = '/api/equipamiento'
AULAS   = '/api/aulas'


class BloqueViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_bl@t.com')
        self.docente = make_docente(email='doc_bl@t.com')
        self.est     = make_estudiante(email='est_bl@t.com')
        self.bloque  = make_bloque(nombre='Bloque A')

    def test_coordinador_lista_bloques(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BLOQUES}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_docente_lista_bloques(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.get(f'{BLOQUES}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_estudiante_no_puede_listar(self):
        headers = get_auth_header(self.client, self.est)
        r = self.client.get(f'{BLOQUES}/', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(self.client.get(f'{BLOQUES}/').status_code, 401)

    def test_coordinador_crea_bloque(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{BLOQUES}/create/', {
            'nombre': 'Bloque Nuevo',
            'pisos': 4,
            'capacidad_maxima': 300,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)
        # El código se autogenera a partir del nombre (ignora "Bloque").
        self.assertEqual(r.data['codigo'], 'N')

    def test_codigo_se_autogenera_con_iniciales_ignorando_palabras_vacias(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{BLOQUES}/create/', {
            'nombre': 'Bloque Test de Verificacion',
            'pisos': 1,
            'capacidad_maxima': 50,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['codigo'], 'TV')

    def test_codigo_duplicado_agrega_sufijo_numerico(self):
        headers = get_auth_header(self.client, self.coord)
        # Crea un primer bloque cuyo código autogenerado será 'N'.
        r1 = self.client.post(f'{BLOQUES}/create/', {
            'nombre': 'Bloque Norte', 'pisos': 1, 'capacidad_maxima': 50,
        }, format='json', **headers)
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r1.data['codigo'], 'N')
        # Un segundo bloque cuyas iniciales también resuelven a 'N' debe
        # recibir el siguiente código disponible ('N2').
        r2 = self.client.post(f'{BLOQUES}/create/', {
            'nombre': 'Nuevo', 'pisos': 1, 'capacidad_maxima': 50,
        }, format='json', **headers)
        self.assertEqual(r2.status_code, 201)
        self.assertEqual(r2.data['codigo'], 'N2')

    def test_docente_no_puede_crear(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.post(f'{BLOQUES}/create/', {
            'nombre': 'Intento',
            'pisos': 2,
            'capacidad_maxima': 100,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_nombre_duplicado_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{BLOQUES}/create/', {
            'nombre': 'Bloque A',  # ya existe
            'pisos': 2,
            'capacidad_maxima': 100,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_detalle_bloque(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{BLOQUES}/{self.bloque.pk}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_actualiza_bloque(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{BLOQUES}/{self.bloque.pk}/update/',
            {'pisos': 5},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)


class EquipamientoViewTest(TestCase):

    def setUp(self):
        self.client      = APIClient()
        self.coord       = make_coordinador(email='coord_eq@t.com')
        self.docente     = make_docente(email='doc_eq@t.com')
        self.equipamiento = make_equipamiento(nombre='Proyector Test')

    def test_coordinador_lista(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{EQUIP}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_docente_lista(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.get(f'{EQUIP}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(self.client.get(f'{EQUIP}/').status_code, 401)

    def test_crea_equipamiento(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{EQUIP}/create/', {
            'nombre': 'Monitor 24"',
            'cantidad': 10,
            'estado': Equipamiento.Estado.FUNCIONAL,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)

    def test_docente_no_puede_crear(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.post(f'{EQUIP}/create/', {
            'nombre': 'Intento',
            'cantidad': 1,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_detalle(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{EQUIP}/{self.equipamiento.pk}/', **headers)
        self.assertEqual(r.status_code, 200)


class AulaViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_au@t.com')
        self.docente = make_docente(email='doc_au@t.com')
        self.est     = make_estudiante(email='est_au@t.com')
        self.bloque  = make_bloque(nombre='Bloque Aulas Test')
        self.aula    = make_aula(bloque=self.bloque, codigo='AU101')

    def test_coordinador_lista(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{AULAS}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_docente_lista(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.get(f'{AULAS}/', **headers)
        self.assertEqual(r.status_code, 200)

    def test_estudiante_no_puede_listar(self):
        headers = get_auth_header(self.client, self.est)
        r = self.client.get(f'{AULAS}/', **headers)
        self.assertEqual(r.status_code, 403)

    def test_sin_autenticacion_retorna_401(self):
        self.assertEqual(self.client.get(f'{AULAS}/').status_code, 401)

    def test_coordinador_crea_aula(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{AULAS}/create/', {
            'codigo_aula': 'AU201',
            'capacidad': 35,
            'tipo_aula': Aula.TipoAula.LABORATORIO,  # 'LAB'
            'bloque': self.bloque.pk,
            'piso': 2,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)

    def test_docente_no_puede_crear(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.post(f'{AULAS}/create/', {
            'codigo_aula': 'AU999',
            'capacidad': 30,
            'tipo_aula': Aula.TipoAula.TEORICA,
            'bloque': self.bloque.pk,
            'piso': 1,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 403)

    def test_piso_supera_pisos_bloque_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{AULAS}/create/', {
            'codigo_aula': 'AU-ALTO',
            'capacidad': 30,
            'tipo_aula': Aula.TipoAula.TEORICA,
            'bloque': self.bloque.pk,
            'piso': 99,  # bloque tiene 3 pisos
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_detalle_aula_incluye_equipamiento(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.get(f'{AULAS}/{self.aula.pk}/', **headers)
        self.assertEqual(r.status_code, 200)
        self.assertIn('equipamiento', r.data)

    def test_actualiza_aula(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{AULAS}/{self.aula.pk}/update/',
            {'capacidad': 50},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)
        self.aula.refresh_from_db()
        self.assertEqual(self.aula.capacidad, 50)

    def test_inexistente_retorna_404(self):
        headers = get_auth_header(self.client, self.coord)
        self.assertEqual(
            self.client.get(f'{AULAS}/99999/', **headers).status_code, 404
        )


class AulaEstadoViewTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.coord  = make_coordinador(email='coord_est@t.com')
        self.est    = make_estudiante(email='est_est@t.com')
        self.aula   = make_aula(codigo='EST101')

    def test_coordinador_cambia_estado_a_mantenimiento(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{AULAS}/{self.aula.pk}/estado/',
            {'estado': Aula.Estado.MANTENIMIENTO},  # 'MANT'
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)
        self.aula.refresh_from_db()
        self.assertEqual(self.aula.estado, Aula.Estado.MANTENIMIENTO)

    def test_estudiante_no_puede_cambiar_estado(self):
        headers = get_auth_header(self.client, self.est)
        r = self.client.patch(
            f'{AULAS}/{self.aula.pk}/estado/',
            {'estado': Aula.Estado.INACTIVA},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 403)

    def test_estado_invalido_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.patch(
            f'{AULAS}/{self.aula.pk}/estado/',
            {'estado': 'INVALIDO'},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)


class AulaCodigoManualTest(TestCase):
    """El código de aula se puede fijar manualmente (nombre propio, ej.
    'Biblioteca') o dejar en automático (ver AulaCreateSerializer/UpdateSerializer)."""

    def setUp(self):
        self.client = APIClient()
        self.coord  = make_coordinador(email='coord_man@t.com')
        self.bloque = make_bloque(nombre='Bloque Sistemas')

    def test_codigo_manual_se_respeta_en_creacion(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{AULAS}/create/', {
            'codigo_aula': 'Biblioteca',
            'capacidad': 40, 'tipo_aula': Aula.TipoAula.OTRO,
            'bloque': self.bloque.pk, 'piso': 1,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['codigo_aula'], 'Biblioteca')

    def test_sin_codigo_manual_se_autogenera(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.post(f'{AULAS}/create/', {
            'capacidad': 20, 'tipo_aula': Aula.TipoAula.TEORICA,
            'bloque': self.bloque.pk, 'piso': 1,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['codigo_aula'], f'{self.bloque.codigo}-1')

    def test_codigo_manual_duplicado_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        make_aula(bloque=self.bloque, codigo='Audiovisuales')
        r = self.client.post(f'{AULAS}/create/', {
            'codigo_aula': 'Audiovisuales',
            'capacidad': 20, 'tipo_aula': Aula.TipoAula.OTRO,
            'bloque': self.bloque.pk, 'piso': 1,
        }, format='json', **headers)
        self.assertEqual(r.status_code, 400)

    def test_actualizar_con_codigo_manual_renombra_el_aula(self):
        headers = get_auth_header(self.client, self.coord)
        aula = make_aula(bloque=self.bloque, codigo='TEMP-1')
        r = self.client.patch(
            f'{AULAS}/{aula.pk}/update/',
            {'codigo_aula': 'Sala de Cómputo'},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)
        aula.refresh_from_db()
        self.assertEqual(aula.codigo_aula, 'Sala de Cómputo')

    def test_actualizar_sin_codigo_no_lo_modifica(self):
        headers = get_auth_header(self.client, self.coord)
        aula = make_aula(bloque=self.bloque, codigo='PERSIST-1')
        r = self.client.patch(
            f'{AULAS}/{aula.pk}/update/',
            {'capacidad': 99},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 200)
        aula.refresh_from_db()
        self.assertEqual(aula.codigo_aula, 'PERSIST-1')
        self.assertEqual(aula.capacidad, 99)


class BloqueDeleteViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_bd@t.com')
        self.docente = make_docente(email='doc_bd@t.com')
        self.bloque  = make_bloque(nombre='Bloque Borrable')

    def test_coordinador_elimina_bloque(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{BLOQUES}/{self.bloque.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_codigo': self.bloque.codigo},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 204)
        self.assertFalse(Bloque.objects.filter(pk=self.bloque.pk).exists())

    def test_codigo_de_confirmacion_incorrecto_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{BLOQUES}/{self.bloque.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_codigo': 'NOEXISTE'},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)
        self.assertTrue(Bloque.objects.filter(pk=self.bloque.pk).exists())

    def test_sin_confirmacion_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{BLOQUES}/{self.bloque.pk}/eliminar/',
            {'confirmacion': False, 'confirmar_codigo': self.bloque.codigo},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_bloque_con_aulas_no_se_puede_eliminar(self):
        make_aula(bloque=self.bloque)
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{BLOQUES}/{self.bloque.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_codigo': self.bloque.codigo},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 409)
        self.assertTrue(Bloque.objects.filter(pk=self.bloque.pk).exists())

    def test_docente_no_puede_eliminar_bloque(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.delete(
            f'{BLOQUES}/{self.bloque.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_codigo': self.bloque.codigo},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 403)

    def test_bloque_inexistente_retorna_404(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{BLOQUES}/99999/eliminar/',
            {'confirmacion': True, 'confirmar_codigo': 'X'},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 404)


class AulaDeleteViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_ad@t.com')
        self.docente = make_docente(email='doc_ad@t.com')
        self.aula    = make_aula(codigo='BORRAR-1')

    def test_coordinador_elimina_aula(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{AULAS}/{self.aula.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_codigo': self.aula.codigo_aula},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 204)
        self.assertFalse(Aula.objects.filter(pk=self.aula.pk).exists())

    def test_codigo_de_confirmacion_incorrecto_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{AULAS}/{self.aula.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_codigo': 'NOEXISTE'},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)

    def test_aula_referenciada_en_horario_no_se_puede_eliminar(self):
        from bhorario.tests.factories import make_bloque as make_bloque_horario
        make_bloque_horario(aula=self.aula)
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{AULAS}/{self.aula.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_codigo': self.aula.codigo_aula},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 409)
        self.assertTrue(Aula.objects.filter(pk=self.aula.pk).exists())

    def test_docente_no_puede_eliminar_aula(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.delete(
            f'{AULAS}/{self.aula.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_codigo': self.aula.codigo_aula},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 403)


class EquipamientoDeleteViewTest(TestCase):

    def setUp(self):
        self.client  = APIClient()
        self.coord   = make_coordinador(email='coord_ed@t.com')
        self.docente = make_docente(email='doc_ed@t.com')
        self.equipo  = make_equipamiento(nombre='Proyector Borrable')

    def test_coordinador_elimina_equipamiento(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{EQUIP}/{self.equipo.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_nombre': self.equipo.nombre},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 204)
        self.assertFalse(Equipamiento.objects.filter(pk=self.equipo.pk).exists())

    def test_se_quita_de_las_aulas_relacionadas_al_eliminar(self):
        aula = make_aula()
        aula.equipamiento.add(self.equipo)
        self.assertEqual(aula.equipamiento.count(), 1)

        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{EQUIP}/{self.equipo.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_nombre': self.equipo.nombre},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 204)
        aula.refresh_from_db()
        self.assertEqual(aula.equipamiento.count(), 0)

    def test_nombre_de_confirmacion_incorrecto_retorna_400(self):
        headers = get_auth_header(self.client, self.coord)
        r = self.client.delete(
            f'{EQUIP}/{self.equipo.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_nombre': 'Otro nombre'},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 400)
        self.assertTrue(Equipamiento.objects.filter(pk=self.equipo.pk).exists())

    def test_docente_no_puede_eliminar_equipamiento(self):
        headers = get_auth_header(self.client, self.docente)
        r = self.client.delete(
            f'{EQUIP}/{self.equipo.pk}/eliminar/',
            {'confirmacion': True, 'confirmar_nombre': self.equipo.nombre},
            format='json', **headers,
        )
        self.assertEqual(r.status_code, 403)