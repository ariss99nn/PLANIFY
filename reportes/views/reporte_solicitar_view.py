# reportes/views/reporte_solicitar_view.py
import logging

from kombu.exceptions import OperationalError as KombuOperationalError
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from reportes.models.reporte_generado_model import ReporteGenerado
from reportes.serializers.reporte_generado_serializer import (
    ReporteGeneradoCreateSerializer,
    ReporteGeneradoListSerializer,
)
from reportes.permissions.reportes_permissions import ROLES_GESTION
from reportes.tasks.reportes_tasks import generar_reporte

logger = logging.getLogger(__name__)


class SolicitarReporteView(APIView):
    """
    POST /api/reportes/solicitar/
    Gestión: cualquier tipo registrado en el factory.
    Docente: solo FICHAS y HORARIOS (validado en el serializer).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ReporteGeneradoCreateSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)

        reporte = ReporteGenerado.objects.create(
            tipo=serializer.validated_data['tipo'],
            filtros=serializer.validated_data.get('filtros', {}),
            usuario=request.user,
        )

        # IMPORTANTE — corrección de bug crítico: `generar_reporte.delay(...)`
        # publica el mensaje en el broker (Redis) de forma síncrona. Si Redis
        # o el worker de Celery no están disponibles, kombu lanza una
        # excepción de conexión que no es un ApiException/DRF exception, así
        # que Django la devuelve como una página HTML de error 500. El
        # frontend detecta que la respuesta no es JSON y muestra
        # "Respuesta inesperada del servidor: no es JSON" — este era el
        # origen real de que el módulo de reportes "no funcionara". Ahora se
        # captura el fallo de despacho, se marca el reporte como ERROR en
        # BD (en vez de dejarlo huérfano en PENDIENTE) y se responde con un
        # JSON 503 claro y accionable.
        try:
            task = generar_reporte.delay(reporte_id=reporte.pk)
        except KombuOperationalError as exc:
            logger.error(
                'No se pudo despachar la tarea de reporte %s: %s',
                reporte.pk, exc,
            )
            reporte.estado = ReporteGenerado.EstadoReporte.ERROR
            reporte.error_mensaje = (
                'No se pudo conectar con el servicio de generación de '
                'reportes (Celery/Redis). Contacta al administrador del '
                'sistema.'
            )
            reporte.save(update_fields=['estado', 'error_mensaje', 'updated_at'])
            return Response(
                {
                    'detail': (
                        'El servicio de generación de reportes no está '
                        'disponible en este momento. Intenta de nuevo en '
                        'unos minutos.'
                    ),
                    'reporte_id': reporte.pk,
                    'code': 'report_worker_unavailable',
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        reporte.tarea_id = task.id
        reporte.save(update_fields=['tarea_id', 'updated_at'])

        return Response(
            ReporteGeneradoListSerializer(reporte, context={'request': request}).data,
            status=status.HTTP_202_ACCEPTED,
        )


class EstadoReporteView(APIView):
    """GET /api/reportes/{id}/ — consulta estado/resultado de un reporte."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        qs = ReporteGenerado.objects.filter(pk=pk)
        if request.user.rol not in ROLES_GESTION:
            qs = qs.filter(usuario=request.user)

        reporte = qs.first()
        if not reporte:
            return Response(
                {'detail': 'Reporte no encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            ReporteGeneradoListSerializer(reporte, context={'request': request}).data
        )