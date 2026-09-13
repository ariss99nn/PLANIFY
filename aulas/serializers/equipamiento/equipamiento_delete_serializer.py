from rest_framework import serializers


class EquipamientoDeleteSerializer(serializers.Serializer):
    """
    Elimina PERMANENTEMENTE un equipo. Exige doble confirmación (mismo
    patrón "escribe el nombre para confirmar" que los demás *DeleteSerializer*
    del módulo):

    1. `confirmacion`: bool, debe ser True.
    2. `confirmar_nombre`: debe coincidir exactamente con el nombre del
       equipo a eliminar.

    A diferencia de Bloque/Aula, un Equipamiento no tiene relaciones
    protegidas: si está asignado a aulas (ManyToMany), Django simplemente
    quita esas filas de la tabla intermedia al eliminarlo -- no bloquea la
    operación. El frontend informa esa cantidad antes de pedir esta
    confirmación para que la decisión sea informada.
    """

    confirmacion     = serializers.BooleanField(write_only=True)
    confirmar_nombre = serializers.CharField(write_only=True)

    def validate_confirmacion(self, value):
        if value is not True:
            raise serializers.ValidationError('Debe confirmar la eliminación del equipo.')
        return value

    def validate(self, data):
        nombre_ingresado = data.get('confirmar_nombre', '').strip().lower()
        if nombre_ingresado != self.instance.nombre.strip().lower():
            raise serializers.ValidationError({
                'confirmar_nombre': 'El nombre no coincide con el del equipo a eliminar.',
            })
        return data
