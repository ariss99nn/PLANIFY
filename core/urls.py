from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)
from users.urls import auth_urlpatterns, user_urlpatterns
from docentes.urls.docente_urls import docente_urlpatterns
from aulas.urls.aulas_urls import (
    bloque_urlpatterns, 
    equipamiento_urlpatterns, 
    aula_urlpatterns
    )

from programa.urls.programa_urls import (
    programa_urlpatterns,
    version_urlpatterns,
    modulo_urlpatterns,
)

from competencia.urls.competencia_urls import (
    asignatura_urlpatterns,
    competencia_urlpatterns,
    rap_urlpatterns,
)

from ficha.urls.ficha_urls import ficha_urlpatterns

from bhorario.urls.bhorario_urls import bhorario_urlpatterns

from alertas.urls.alertas_urls import alertas_urlpatterns
from notificaciones.urls.notificaciones_urls import notificaciones_urlpatterns

from reportes.urls.reportes_urls import reportes_urlpatterns, novedad_urlpatterns

from planificacion.urls.planificacion_urls import (
    plan_urlpatterns,
    item_urlpatterns,
    bloque_competencia_urlpatterns,
)

from analitica.urls.analitica_urls import analitica_urlpatterns
from core.views.sync_view import SyncView
from core.views.cron_view import CronTaskView
from exportacion.urls.exportacion_urls import exportacion_urlpatterns
from auditoria.urls.auditoria_urls import auditoria_urlpatterns




urlpatterns = [
    # Health check liviano para Render (u otra plataforma). NO usar
    # /api/schema/ para esto: genera la documentación completa de la API en
    # cada chequeo (lento) y comparte el rate limit de 'anonymous'. Esta
    # ruta está además excluida explícitamente en RolBasedRateLimitMiddleware.
    path('healthz/', lambda request: JsonResponse({'status': 'ok'})),

    path('admin/', admin.site.urls),
    path('api/chatbot/', include('chatbot.urls')),
    path('api/internal/cron/<str:task_name>/', CronTaskView.as_view(), name='cron-task'),

    #====================================================================================
    #========RUTAS DEL MODULO USUARIO====================================================
    #====================================================================================

    path('api/auth/', include((auth_urlpatterns, 'auth'))),
    path('api/users/', include((user_urlpatterns, 'users'))),

    #====================================================================================
    #=======RUTAS DE MODULO DOCENTE======================================================
    #====================================================================================

    path('api/docentes/', include((docente_urlpatterns, 'docentes'))),

    #====================================================================================
    #======RUTAS DE MODULO AULAS=========================================================
    #====================================================================================

    path('api/aulas/',          include((aula_urlpatterns, 'aulas'))),
    path('api/bloques/',        include((bloque_urlpatterns, 'bloques'))),
    path('api/equipamiento/',   include((equipamiento_urlpatterns, 'equipamiento'))),

    #====================================================================================
    #=======RUTAS DEL MODULO PROGRAMA====================================================
    #====================================================================================

    path('api/programas/',        include((programa_urlpatterns, 'programas'))),
    path('api/versiones/',        include((version_urlpatterns, 'versiones'))),
    path('api/modulos/',          include((modulo_urlpatterns, 'modulos'))),

    #=====================================================================================
    #========RUTAS DE MODULO COMPETENCIA==================================================
    #=====================================================================================

    path('api/competencias/',          include((asignatura_urlpatterns, 'competencias-asignaturas'))),
    path('api/competencias/',         include((competencia_urlpatterns, 'competencias-competencias'))),
    path('api/competencias/',           include((rap_urlpatterns, 'competencias-resultados'))),

    #======================================================================================
    #========RUTAS DE MODULO FICHA=========================================================
    #======================================================================================

    path('api/fichas/', include((ficha_urlpatterns, 'fichas'))),

    #======================================================================================
    #========RUTAS DE MODULO BLOQUE HORARIO================================================
    #======================================================================================

    path('api/horarios/', include((bhorario_urlpatterns, 'horarios'))),

    #======================================================================================
    #========RUTAS DE MODULO ALERTAS========================================================
    #======================================================================================

    path('api/alertas/',  include((alertas_urlpatterns, 'alertas'))),

    #======================================================================================
    #========RUTAS DE MODULO NOTIFICACIONES=================================================
    # CORRECCIÓN (jul/2026): el módulo existía completo (modelo, tareas
    # Celery, vista) pero nunca se conectó a ninguna URL. El frontend ya no
    # usa WebSocket (ws/alertas/) — ahora hace polling contra este endpoint.
    #======================================================================================

    path('api/notificaciones/', include((notificaciones_urlpatterns, 'notificaciones'))),

    #======================================================================================
    #========RUTAS DE MODULO REPORTES======================================================
    #======================================================================================

    path('api/reportes/', include((reportes_urlpatterns, 'reportes'))),
    path('api/novedades/', include((novedad_urlpatterns, 'novedades'))),

    #======================================================================================
    #========RUTAS DE MODULO PLANIFICACION=================================================
    #======================================================================================
    
    path('api/planes/',             include((plan_urlpatterns, 'planes'))),
    path('api/items-plan/',         include((item_urlpatterns, 'items-plan'))),
    path('api/bloques-competencia/',include((bloque_competencia_urlpatterns, 'bloques-competencia'))),

    #======================================================================================
    #========RUTAS DE ANALITICA=============================================================
    #======================================================================================

    path('api/analitica/', include((analitica_urlpatterns, 'analitica'))),

    #=====================================================================================
    #========RUTAS DE API DOCUMENTACION===================================================
    #=====================================================================================

    path('api/schema/',         SpectacularAPIView.as_view(),                          name='schema'),
    path('api/schema/swagger/', SpectacularSwaggerView.as_view(url_name='schema'),     name='swagger-ui'),
    path('api/schema/redoc/',   SpectacularRedocView.as_view(url_name='schema'),       name='redoc'),

    #======================================================================================
    #========RUTAS DE SINCRONIZACION========================================================
    #======================================================================================

    path('api/sync/',    SyncView.as_view(),   name='sync'),
    #======================================================================================
    #========RUTAS DE AUDITORIA=============================================================
    #======================================================================================
    path('api/auditoria/', include((auditoria_urlpatterns, 'auditoria'))),
    # NOTA: exportacion_urlpatterns ya define sus propias rutas completas
    # ('exportar/', 'exportaciones/log/'), por eso se monta en 'api/' y no
    # en 'api/exportar/' (evita el doble prefijo /api/exportar/exportar/).
    path('api/', include((exportacion_urlpatterns, 'exportacion'))),
]

if not settings.USE_CLOUDINARY:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)