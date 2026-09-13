# ficha/serializers/estudiante_bloqueo/estudiante_bloqueo_list_serializer.py
from rest_framework import serializers
from ficha.models.estudiante_bloqueo_model import EstudianteBloqueo


class EstudianteBloqueoListSerializer(serializers.ModelSerializer):
    estudiante_nombre = serializers.CharField(
        source='estudiante.nombre_completo', read_only=True
    )
    estudiante_email = serializers.CharField(
        source='estudiante.email', read_only=True
    )
    motivo_display = serializers.CharField(
        source='get_motivo_display', read_only=True
    )
    ficha_origen_codigo = serializers.CharField(
        source='origen.ficha.codigo_ficha', read_only=True, default=None
    )
    vigente = serializers.BooleanField(read_only=True)
    desbloqueado_por_nombre = serializers.CharField(
        source='desbloqueado_por.nombre_completo', read_only=True, default=None
    )

    class Meta:
        model = EstudianteBloqueo
        fields = [
            'id', 'estudiante', 'estudiante_nombre', 'estudiante_email',
            'motivo', 'motivo_display', 'ficha_origen_codigo',
            'activo', 'vigente',
            'fecha_inicio', 'fecha_fin',
            'desbloqueado_por_nombre', 'fecha_desbloqueo', 'observacion_desbloqueo',
            'created_at',
        ]
