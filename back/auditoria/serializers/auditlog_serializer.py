from rest_framework import serializers

from auditoria.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    usuario_email = serializers.EmailField(source='usuario.email', read_only=True, default=None)

    class Meta:
        model = AuditLog
        fields = [
            'id', 'metodo', 'path', 'status_code', 'duracion_ms',
            'ip', 'fecha', 'usuario', 'usuario_email',
        ]
        read_only_fields = fields
