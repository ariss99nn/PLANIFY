# ficha/serializers/estudiante_bloqueo/estudiante_bloqueo_desbloquear_serializer.py
from rest_framework import serializers


class EstudianteBloqueoDesbloquearSerializer(serializers.Serializer):
    """
    Reactivar a un estudiante bloqueado exige confirmación explícita:
    es una acción sensible (el estudiante fue bloqueado por deserción o
    bajo rendimiento) y no debe poder dispararse por error.
    """
    confirmar = serializers.BooleanField()
    observacion = serializers.CharField(
        required=False, allow_blank=True, max_length=255, default='',
    )

    def validate_confirmar(self, value):
        if not value:
            raise serializers.ValidationError(
                'Debes confirmar la reactivación del estudiante.'
            )
        return value
