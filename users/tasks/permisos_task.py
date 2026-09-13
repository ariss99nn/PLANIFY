import logging

from django.utils import timezone

from users.models.asignacion_permiso import AsignacionPermiso

logger = logging.getLogger(__name__)


def revocar_permisos_expirados() -> dict:
    """
    Revoca (quita el Permission real + marca el registro) todas las
    AsignacionPermiso activas cuya fecha_expiracion ya pasó.

    Reemplazo del CELERY_BEAT_SCHEDULE (ver core/views/cron_view.py --
    el proyecto no usa Celery Beat en producción). Configurar en el
    scheduler externo con una frecuencia razonable, por ejemplo cada
    hora: 0 * * * *
    """
    vencidas = AsignacionPermiso.objects.select_related('usuario', 'permiso').filter(
        activo=True,
        fecha_expiracion__lte=timezone.now(),
    )

    revocadas = 0
    errores = 0
    for asignacion in vencidas:
        try:
            asignacion.revocar(usuario=None)  # None = revocación automática
            revocadas += 1
        except Exception:
            errores += 1
            logger.exception(
                'Error al revocar automáticamente la asignación de permiso %s',
                asignacion.pk,
            )

    logger.info(
        'Permisos temporales revocados automáticamente: %s. Errores: %s.',
        revocadas, errores,
    )
    return {'revocadas': revocadas, 'errores': errores}
