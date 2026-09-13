from rest_framework import serializers
from aulas.models.bloque_model import Bloque
from aulas.models.aula_model import Aula

class BloqueListSerializer(serializers.ModelSerializer):
    # CORRECCIÓN: se agrega estado_display (faltaba en la versión original).
    estado_display       = serializers.CharField(source='get_estado_display', read_only=True)
    siguiente_codigo_aula = serializers.SerializerMethodField()

    class Meta:
        model  = Bloque
        fields = [
            'id', 'nombre', 'codigo', 'pisos', 'capacidad_maxima',
            'estado', 'estado_display', 'imagen', 'siguiente_codigo_aula',
        ]

    def get_siguiente_codigo_aula(self, obj):
        return Aula.generar_siguiente_codigo(obj)