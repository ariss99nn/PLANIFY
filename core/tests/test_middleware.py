# core/tests/test_middleware.py
"""
Tests de los middlewares personalizados basados en
el código REAL del proyecto (core/middleware/).

RateLimitMiddleware: lee cache, ip via X-Forwarded-For, retorna 429.
ETagMiddleware: SHA-256 de Last-Modified o body, retorna 304.
"""
from django.test import TestCase, RequestFactory, override_settings
from django.http import HttpResponse
from django.contrib.auth.models import AnonymousUser
from unittest.mock import patch, MagicMock

from users.tests.factories import make_docente, make_coordinador, make_user
from users.models.user import User

from core.middleware.rate_limit_middleware import (
    RolBasedRateLimitMiddleware,
    _get_client_ip,
    RATE_LIMITS,
)
from core.middleware.cache_headers_middleware import ETagMiddleware


# ─────────────────────────────────────────────────────────────────────────────
# _get_client_ip — función pura, sin BD
# ─────────────────────────────────────────────────────────────────────────────

class GetClientIPTest(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

    def test_sin_proxy_retorna_remote_addr(self):
        req = self.factory.get('/')
        req.META['REMOTE_ADDR'] = '192.168.1.10'
        self.assertEqual(_get_client_ip(req), '192.168.1.10')

    def test_con_xff_retorna_primera_ip(self):
        req = self.factory.get('/')
        req.META['HTTP_X_FORWARDED_FOR'] = '203.0.113.1, 10.0.0.1, 172.16.0.1'
        req.META['REMOTE_ADDR'] = '10.0.0.1'
        self.assertEqual(_get_client_ip(req), '203.0.113.1')

    def test_xff_valor_unico(self):
        req = self.factory.get('/')
        req.META['HTTP_X_FORWARDED_FOR'] = '203.0.113.50'
        self.assertEqual(_get_client_ip(req), '203.0.113.50')

    def test_xff_con_espacios_se_limpia(self):
        req = self.factory.get('/')
        req.META['HTTP_X_FORWARDED_FOR'] = '  203.0.113.99  , 10.0.0.1'
        self.assertEqual(_get_client_ip(req), '203.0.113.99')

    def test_sin_nada_retorna_fallback(self):
        req = self.factory.get('/')
        req.META.pop('REMOTE_ADDR', None)
        req.META.pop('HTTP_X_FORWARDED_FOR', None)
        ip = _get_client_ip(req)
        self.assertIsInstance(ip, str)


# ─────────────────────────────────────────────────────────────────────────────
# RolBasedRateLimitMiddleware
# ─────────────────────────────────────────────────────────────────────────────

class RateLimitMiddlewareTest(TestCase):

    def setUp(self):
        self.factory    = RequestFactory()
        get_response    = lambda r: HttpResponse('ok')
        self.middleware = RolBasedRateLimitMiddleware(get_response)
        self.docente    = make_docente(email='rl_doc@t.com')
        self.coord      = make_coordinador(email='rl_coord@t.com')

    def _req(self, user=None, ip='127.0.0.1'):
        req = self.factory.get('/api/fichas/')
        req.META['REMOTE_ADDR'] = ip
        if user:
            req.user = user
        else:
            req.user = AnonymousUser()
        return req

    @override_settings(CACHES={'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'
    }})
    def test_primer_request_pasa(self):
        from django.core.cache import cache
        cache.clear()
        response = self.middleware(self._req(self.docente.user))
        self.assertEqual(response.status_code, 200)

    @override_settings(CACHES={'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'
    }})
    def test_limite_superado_retorna_429(self):
        from django.core.cache import cache
        cache.clear()
        ip  = '5.6.7.8'
        rol = self.docente.user.rol
        # Simular que ya se alcanzó el límite
        cache.set(f'rl:{rol}:{ip}', RATE_LIMITS[rol], 60)
        response = self.middleware(self._req(self.docente.user, ip=ip))
        self.assertEqual(response.status_code, 429)

    @override_settings(CACHES={'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'
    }})
    def test_anonimo_limite_30(self):
        from django.core.cache import cache
        cache.clear()
        ip = '9.10.11.12'
        cache.set(f'rl:anonymous:{ip}', 30, 60)
        response = self.middleware(self._req(user=None, ip=ip))
        self.assertEqual(response.status_code, 429)

    @override_settings(CACHES={'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'
    }})
    def test_coordinador_tiene_limite_300(self):
        from django.core.cache import cache
        cache.clear()
        ip = '1.2.3.4'
        # A 299 no debe bloquearse
        cache.set(f'rl:{self.coord.rol}:{ip}', 299, 60)
        response = self.middleware(self._req(self.coord, ip=ip))
        self.assertEqual(response.status_code, 200)

    @override_settings(CACHES={'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'
    }})
    def test_respuesta_429_tiene_mensaje_correcto(self):
        from django.core.cache import cache
        import json
        cache.clear()
        ip  = '2.3.4.5'
        rol = self.docente.user.rol
        cache.set(f'rl:{rol}:{ip}', RATE_LIMITS[rol], 60)
        response = self.middleware(self._req(self.docente.user, ip=ip))
        data = json.loads(response.content)
        self.assertIn('error',  data)
        self.assertIn('detail', data)
        self.assertEqual(data['error'], 'Too Many Requests')

    def test_rate_limits_contiene_todos_los_roles(self):
        """Verificar que RATE_LIMITS cubre todos los roles del modelo."""
        for rol in User.Rol.values:
            self.assertIn(
                rol, RATE_LIMITS,
                f'Rol {rol} no está en RATE_LIMITS',
            )
        self.assertIn('anonymous', RATE_LIMITS)


# ─────────────────────────────────────────────────────────────────────────────
# ETagMiddleware
# ─────────────────────────────────────────────────────────────────────────────

class ETagMiddlewareTest(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        def _get_response(request):
            return HttpResponse(
                '{"data": "test"}', content_type='application/json'
            )

        self.middleware = ETagMiddleware(_get_response)

    def test_get_200_recibe_etag_header(self):
        req = self.factory.get('/api/fichas/')
        r = self.middleware(req)
        self.assertIn('ETag', r)

    def test_etag_entre_comillas(self):
        req = self.factory.get('/api/fichas/')
        r = self.middleware(req)
        etag = r['ETag']
        self.assertTrue(etag.startswith('"'))
        self.assertTrue(etag.endswith('"'))

    def test_post_no_recibe_etag(self):
        req = self.factory.post('/api/fichas/')
        r = self.middleware(req)
        self.assertNotIn('ETag', r)

    def test_put_no_recibe_etag(self):
        req = self.factory.put('/api/fichas/1/')
        r = self.middleware(req)
        self.assertNotIn('ETag', r)

    def test_delete_no_recibe_etag(self):
        req = self.factory.delete('/api/fichas/1/')
        r = self.middleware(req)
        self.assertNotIn('ETag', r)

    def test_respuesta_no_200_no_recibe_etag(self):
        def _get_404(req):
            return HttpResponse('not found', status=404)
        m = ETagMiddleware(_get_404)
        req = self.factory.get('/api/nada/')
        r = m(req)
        self.assertNotIn('ETag', r)

    def test_if_none_match_igual_devuelve_304(self):
        req = self.factory.get('/api/fichas/')
        r1 = self.middleware(req)
        etag = r1['ETag']

        req2 = self.factory.get('/api/fichas/')
        req2.META['HTTP_IF_NONE_MATCH'] = etag
        r2 = self.middleware(req2)
        self.assertEqual(r2.status_code, 304)

    def test_if_none_match_diferente_devuelve_200(self):
        req = self.factory.get('/api/fichas/')
        req.META['HTTP_IF_NONE_MATCH'] = '"etag_diferente_12345"'
        r = self.middleware(req)
        self.assertEqual(r.status_code, 200)

    def test_last_modified_genera_etag_desde_header(self):
        """Si hay Last-Modified, ETag se genera desde ese header (no del body)."""
        from django.utils.http import http_date

        def _resp_lm(req):
            r = HttpResponse('{}')
            r['Last-Modified'] = http_date(1_000_000)
            return r

        m = ETagMiddleware(_resp_lm)
        r = m(self.factory.get('/api/'))
        self.assertIn('ETag', r)

    def test_mismo_body_mismo_etag(self):
        """Dos respuestas con el mismo body producen el mismo ETag."""
        req1 = self.factory.get('/api/fichas/')
        req2 = self.factory.get('/api/fichas/')
        etag1 = self.middleware(req1)['ETag']
        etag2 = self.middleware(req2)['ETag']
        self.assertEqual(etag1, etag2)

    def test_body_distinto_etag_distinto(self):
        """Cuerpos diferentes → ETags diferentes."""
        def _resp_a(req):
            return HttpResponse('body_a')
        def _resp_b(req):
            return HttpResponse('body_b')

        ma = ETagMiddleware(_resp_a)
        mb = ETagMiddleware(_resp_b)
        etag_a = ma(self.factory.get('/'))['ETag']
        etag_b = mb(self.factory.get('/'))['ETag']
        self.assertNotEqual(etag_a, etag_b)

    def test_304_incluye_etag_header(self):
        """La respuesta 304 también debe incluir el ETag."""
        req1 = self.factory.get('/api/')
        r1   = self.middleware(req1)
        etag = r1['ETag']

        req2 = self.factory.get('/api/')
        req2.META['HTTP_IF_NONE_MATCH'] = etag
        r2 = self.middleware(req2)
        self.assertIn('ETag', r2)


