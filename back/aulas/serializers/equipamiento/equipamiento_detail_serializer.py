from rest_framework import serializers
from aulas.models.equipamiento_model import Equipamiento


class EquipamientoDetailSerializer(serializers.ModelSerializer):
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    # Cantidad de aulas donde está asignado (M2M) -- informativo para avisar
    # antes de eliminar que se quitará de esas relaciones.
    total_aulas = serializers.IntegerField(source='aulas.count', read_only=True)

    class Meta:
        model  = Equipamiento
        fields = [
            'id', 'nombre', 'descripcion', 'cantidad',
            'numero_serie', 'fecha_adquisicion',
            'estado', 'estado_display', 'imagen', 'total_aulas',
        ]