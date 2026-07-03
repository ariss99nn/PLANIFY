from core.settings.settings_base import *  # noqa: F401, F403
from django.core.exceptions import ImproperlyConfigured

# ──────────────────────────────────────────────────────────────────────────────
# DEBUG — siempre False en producción
# ──────────────────────────────────────────────────────────────────────────────
DEBUG = False

# ──────────────────────────────────────────────────────────────────────────────
# ALLOWED_HOSTS
# SEGURIDAD: default vacío — el deploy DEBE definir la variable.
# ──────────────────────────────────────────────────────────────────────────────
ALLOWED_HOSTS = config('ALLOWED_HOSTS', cast=Csv(), default='')
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        "ALLOWED_HOSTS no está configurado. "
        "Define la variable de entorno ALLOWED_HOSTS en producción."
    )

# ──────────────────────────────────────────────────────────────────────────────
# CACHÉ / CHANNELS
#
# Si NO hay REDIS_URL configurado, se usa un caché respaldado por Postgres
# (DatabaseCache) y un channel layer en memoria del proceso. Esto evita que
# el proyecto dependa de un servicio de Redis de pago solo para que el rate
# limiting y el ETag middleware funcionen.
#
# Limitación a tener en cuenta: DatabaseCache y InMemoryChannelLayer NO se
# comparten entre múltiples instancias/procesos si en el futuro escalas a
# más de un worker/dyno. Si eso pasa, o si quieres notificaciones en tiempo
# real consistentes entre varios workers, define REDIS_URL (por ejemplo con
# un Redis gratuito de Upstash o Redis Cloud) y este archivo cambia
# automáticamente a los backends de Redis sin tocar nada más.
# ──────────────────────────────────────────────────────────────────────────────
REDIS_URL = config('REDIS_URL', default='')

if REDIS_URL:
    CACHES = {
        'default': {
            'BACKEND':  'django.core.cache.backends.redis.RedisCache',
            'LOCATION': REDIS_URL,
            'KEY_PREFIX': 'backend_cache',
            'TIMEOUT':    300,
        }
    }
    CHANNEL_LAYERS = {
        'default': {
            'BACKEND': 'channels_redis.core.RedisChannelLayer',
            'CONFIG': {
                'hosts': [REDIS_URL],
                'capacity': 1500,
                'expiry': 10,
            },
        },
    }
else:
    # Caché respaldado por la tabla `django_cache` en Postgres (ya la tienes
    # disponible). Requiere correr una vez:
    #   python manage.py createcachetable
    CACHES = {
        'default': {
            'BACKEND':  'django.core.cache.backends.db.DatabaseCache',
            'LOCATION': 'django_cache',
            'KEY_PREFIX': 'backend_cache',
            'TIMEOUT':    300,
        }
    }
    CHANNEL_LAYERS = {
        'default': {
            'BACKEND': 'channels.layers.InMemoryChannelLayer',
        },
    }

# ──────────────────────────────────────────────────────────────────────────────
# HTTP SECURITY HEADERS
# ──────────────────────────────────────────────────────────────────────────────
SECURE_HSTS_SECONDS            = 31_536_000       # 1 año
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD            = True
SECURE_SSL_REDIRECT            = True
SECURE_PROXY_SSL_HEADER        = ('HTTP_X_FORWARDED_PROTO', 'https')

SESSION_COOKIE_SECURE  = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'

CSRF_COOKIE_SECURE   = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'

SECURE_CONTENT_TYPE_NOSNIFF  = True
SECURE_BROWSER_XSS_FILTER    = True   # compatibilidad con IE11
X_FRAME_OPTIONS               = 'DENY'

# ──────────────────────────────────────────────────────────────────────────────
# CORS — solo orígenes explícitos en producción
# ──────────────────────────────────────────────────────────────────────────────
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS   = config('CORS_ALLOWED_ORIGINS', cast=Csv(), default='')

if not CORS_ALLOWED_ORIGINS:
    raise ImproperlyConfigured(
        "CORS_ALLOWED_ORIGINS no está configurado. "
        "Define los orígenes permitidos en producción."
    )

CORS_ALLOW_CREDENTIALS = config('CORS_ALLOW_CREDENTIALS', cast=bool, default=False)

# ──────────────────────────────────────────────────────────────────────────────
# EMAIL — en producción se usa Anymail (API HTTP de Resend) en vez de SMTP
# directo a Gmail. Gmail SMTP desde IPs de datacenter (Render) es lento e
# inestable: el request se quedaba colgado esperando la conexión SMTP hasta
# que el propio gateway de Render lo mataba. Una API HTTP (puerto 443)
# responde en ~1s y no sufre ese problema.
# ──────────────────────────────────────────────────────────────────────────────
EMAIL_BACKEND = 'anymail.backends.resend.EmailBackend'
ANYMAIL = {
    'RESEND_API_KEY': config('RESEND_API_KEY'),
}
INSTALLED_APPS += ['anymail']
CRON_SECRET = config('CRON_SECRET')
# ──────────────────────────────────────────────────────────────────────────────
# LOGGING — structured JSON en producción (integra con Datadog/CloudWatch)
# ──────────────────────────────────────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'json': {
            '()': 'pythonjsonlogger.jsonlogger.JsonFormatter',
            'format': '%(asctime)s %(levelname)s %(name)s %(message)s %(pathname)s %(lineno)d',
        },
        'verbose': {
            'format': '[{levelname}] {asctime} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class':     'logging.StreamHandler',
            'formatter': 'json',
        },
    },
    'root': {
        'handlers': ['console'],
        'level':    config('LOG_LEVEL', default='WARNING'),
    },
    'loggers': {
        'django':         {'handlers': ['console'], 'level': 'ERROR',   'propagate': False},
        'django.security': {'handlers': ['console'], 'level': 'INFO',    'propagate': False},
        'users':          {'handlers': ['console'], 'level': 'INFO',    'propagate': False},
        'audit':          {'handlers': ['console'], 'level': 'INFO',    'propagate': False},
        'celery':         {'handlers': ['console'], 'level': 'WARNING', 'propagate': False},
    },
}