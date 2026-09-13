from django.core.management import call_command
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
import logging

logger = logging.getLogger(__name__)

# Whitelist: nombre público en la URL -> management command real.
# Nunca se ejecuta nada que no esté en este mapa.
ALLOWED_TASKS = {
    'generar-snapshot':        'generar_snapshot',
    'limpiar-reportes':        'limpiar_reportes',
    'novedades-planificacion': 'generar_novedades_planificacion',
    'sobrecarga-docentes':     'detectar_sobrecarga',
    'conflictos-aulas':        'detectar_conflictos_aulas',
    'reindexar-chatbot':       'reindexar_chatbot',
    'procesar-pendientes':     'procesar_pendientes',
    # MODIFICACIÓN (Módulo 1 - Fichas): avance automático de trimestre y
    # transición Lectiva -> Productiva. Ver ficha/tasks/ficha_task.py.
    'avanzar-fichas':          'avanzar_fichas',
    # MODIFICACIÓN (Módulo usuarios - Permisos temporales): revoca solas
    # las asignaciones individuales de permiso que ya vencieron. Ver
    # users/tasks/permisos_task.py.
    'revocar-permisos':        'revocar_permisos_expirados',
}


class CronTaskView(APIView):
    """
    POST /api/internal/cron/<task_name>/
    Header requerido: X-Cron-Secret: <CRON_SECRET>

    Reemplaza los Cron Jobs / Workers de pago de Render: un scheduler
    externo gratuito (GitHub Actions, cron-job.org) llama este endpoint
    según el horario que antes vivía en render.yaml / CELERY_BEAT_SCHEDULE.
    """
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, task_name):
        secret = request.headers.get('X-Cron-Secret')
        if not secret or secret != settings.CRON_SECRET:
            return Response({'detail': 'No autorizado.'}, status=status.HTTP_401_UNAUTHORIZED)

        command = ALLOWED_TASKS.get(task_name)
        if not command:
            return Response({'detail': f'Tarea desconocida: {task_name}'}, status=status.HTTP_404_NOT_FOUND)

        try:
            call_command(command)
        except Exception as exc:
            logger.exception('Fallo al ejecutar tarea cron %s', task_name)
            return Response({'detail': str(exc)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({'detail': f'Tarea {task_name} ejecutada correctamente.'})
