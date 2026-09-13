from rest_framework import serializers


class BloqueDeleteSerializer(serializers.Serializer):
    """
    Elimina PERMANENTEMENTE un bloque. Exige doble confirmación (mismo
    patrón "escribe el nombre para confirmar" que UserDeleteSerializer):

    1. `confirmacion`: bool, debe ser True.
    2. `confirmar_codigo`: debe coincidir exactamente con el código del
       bloque a eliminar (ej. "C").
    """

    confirmacion     = serializers.BooleanField(write_only=True)
    confirmar_codigo = serializers.CharField(write_only=True)

    def validate_confirmacion(self, value):
        if value is not True:
            raise serializers.ValidationError('Debe confirmar la eliminación del bloque.')
        return value

    def validate(self, data):
        codigo_ingresado = data.get('confirmar_codigo', '').strip().upper()
        if codigo_ingresado != self.instance.codigo.upper():
            raise serializers.ValidationError({
                'confirmar_codigo': 'El código no coincide con el del bloque a eliminar.',
            })
        return data
