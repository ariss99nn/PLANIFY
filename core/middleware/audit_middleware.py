import logging
import time

logger = logging.getLogger('audit')

METODOS_AUDITABLES = {'POST', 'PATCH', 'PUT', 'DELETE'}


def _get_client_ip(request) -> str:
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


class AuditMiddleware:
    """
    Registra operaciones de escritura con usuario, endpoint, duración y status.

    ANTES: solo escribía a un logger de texto — útil para debugging en
    el servidor, pero nada consultable desde la app.
    AHORA: además persiste cada operación en `auditoria.AuditLog`, para
    que coordinación pueda consultar "quién cambió qué" desde el admin
    o desde GET /api/auditoria/. La escritura a BD está protegida con
    try/except: si por lo que sea la BD de auditoría fallara, el
    request del usuario NUNCA se ve afectado — solo se pierde ese
    registro puntual de auditoría.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        inicio = time.time()
        response = self.get_response(request)
        duracion = round((time.time() - inicio) * 1000, 2)

        if request.method in METODOS_AUDITABLES:
            usuario = 'anónimo'
            usuario_obj = None
            if hasattr(request, 'user') and request.user.is_authenticated:
                usuario = request.user.email
                usuario_obj = request.user

            logger.info(
                "AUDIT | %s | %s | %s | %sms | %s",
                request.method,
                request.path,
                usuario,
                duracion,
                response.status_code,
            )

            try:
                from auditoria.models import AuditLog
                AuditLog.objects.create(
                    usuario=usuario_obj,
                    metodo=request.method,
                    path=request.path[:255],
                    status_code=response.status_code,
                    duracion_ms=duracion,
                    ip=_get_client_ip(request),
                )
            except Exception:
                logger.exception('No se pudo persistir el AuditLog (no afecta el request).')

        return response