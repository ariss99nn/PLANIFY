from rest_framework import serializers


class UserDeleteSerializer(serializers.Serializer):
    """
    Elimina PERMANENTEMENTE a un usuario del sistema (no es un soft-delete
    como la desactivación). Exige doble confirmación para evitar borrados
    accidentales de una acción tan destructiva e irreversible:

    1. `confirmacion`: bool, debe ser True.
    2. `confirmar_email`: debe coincidir exactamente con el email del
       usuario a eliminar (el mismo patrón "escribe el nombre para
       confirmar" usado en GitHub/GitLab para acciones destructivas).
    """

    confirmacion = serializers.BooleanField(write_only=True)
    confirmar_email = serializers.CharField(write_only=True)

    def validate_confirmacion(self, value):
        if value is not True:
            raise serializers.ValidationError(
                'Debe confirmar la eliminación del usuario.'
            )
        return value

    def validate(self, data):
        email_ingresado = data.get('confirmar_email', '').strip().lower()
        if email_ingresado != self.instance.email.lower():
            raise serializers.ValidationError({
                'confirmar_email': (
                    'El correo no coincide con el del usuario a eliminar.'
                ),
            })
        return data
