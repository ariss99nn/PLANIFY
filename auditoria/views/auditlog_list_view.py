from rest_framework.generics import ListAPIView

from auditoria.models import AuditLog
from auditoria.permissions import CanViewAuditoria
from auditoria.serializers import AuditLogSerializer


class AuditLogListView(ListAPIView):
    """
    GET /api/v1/auditoria/?metodo=DELETE&usuario=3&path=/api/v1/ficha

    Antes esta información solo existía en logs de texto del servidor;
    ahora es consultable desde el frontend (pantalla de auditoría para
    coordinación/administrativo).
    """
    serializer_class = AuditLogSerializer
    permission_classes = [CanViewAuditoria]
    filterset_fields = ['metodo', 'usuario', 'status_code']

    def get_queryset(self):
        qs = AuditLog.objects.select_related('usuario').all()
        path = self.request.query_params.get('path')
        if path:
            qs = qs.filter(path__icontains=path)
        return qs
