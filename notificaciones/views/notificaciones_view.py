# notificaciones/views/notificacion_view.py
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from alertas.models.alerta_model import Alerta
from notificaciones.models import Notificacion
from users.models.user import User

ROLES_GESTION = (User.Rol.COORDINADOR, User.Rol.ADMINISTRATIVO)


class NotificacionListView(APIView):
    """
    GET /api/notificaciones/
    Gestión ve todas. Docente y estudiante ven solo las suyas.

    CORRECCIÓN (jul/2026): se eliminó el canal WebSocket
    (ws/alertas/) — el frontend ahora hace polling sobre este
    endpoint. Se agregaron los campos 'tipo_notificacion',
    'tipo_alerta', 'descripcion', 'mensaje' y 'bloque_id' para
    mantener paridad con el payload que antes emitía el socket
    (ver antiguo WsMensajeModel en el frontend).

    Filtro opcional 'desde_id': solo notificaciones con id mayor al
    indicado. Permite al cliente pedir únicamente lo nuevo desde su
    último poll en vez de traer la lista completa cada vez.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        qs = Notificacion.objects.select_related(
            'alerta', 'destinatario'
        ).order_by('-fecha_creacion')

        if user.rol not in ROLES_GESTION:
            qs = qs.filter(destinatario=user)

        estado    = request.query_params.get('estado')
        canal     = request.query_params.get('canal')
        desde_id  = request.query_params.get('desde_id')
        if estado:
            qs = qs.filter(estado=estado)
        if canal:
            qs = qs.filter(canal=canal)
        if desde_id:
            try:
                qs = qs.filter(pk__gt=int(desde_id))
            except (TypeError, ValueError):
                pass

        data = [
            {
                'id': n.pk,
                'alerta_id': n.alerta_id,
                'tipo_notificacion': (
                    'conflicto_horario'
                    if n.alerta.tipo == Alerta.TipoAlerta.CONFLICTO
                    else 'alerta_nueva'
                ),
                'tipo_alerta': n.alerta.tipo,
                'descripcion': n.alerta.descripcion,
                'mensaje': n.alerta.descripcion,
                'bloque_id': n.alerta.bloque_origen_id,
                'canal': n.canal,
                'estado': n.estado,
                'intentos': n.intentos,
                'fecha_creacion': n.fecha_creacion,
                'fecha_envio': n.fecha_envio,
            }
            for n in qs
        ]
        return Response(data)