from rest_framework import serializers


class AulaDeleteSerializer(serializers.Serializer):
    """
    Elimina PERMANENTEMENTE un aula. Exige doble confirmación (mismo patrón
    "escribe el código para confirmar" que UserDeleteSerializer/BloqueDeleteSerializer):

    1. `confirmacion`: bool, debe ser True.
    2. `confirmar_codigo`: debe coincidir exactamente con el codigo_aula
       del aula a eliminar (ej. "C-1" o "Biblioteca").
    """

    confirmacion     = serializers.BooleanField(write_only=True)
    confirmar_codigo = serializers.CharField(write_only=True)

    def validate_confirmacion(self, value):
        if value is not True:
            raise serializers.ValidationError('Debe confirmar la eliminación del aula.')
        return value

    def validate(self, data):
        codigo_ingresado = data.get('confirmar_codigo', '').strip().upper()
        if codigo_ingresado != self.instance.codigo_aula.upper():
            raise serializers.ValidationError({
                'confirmar_codigo': 'El código no coincide con el del aula a eliminar.',
            })
        return data
