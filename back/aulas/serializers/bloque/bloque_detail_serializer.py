from rest_framework import serializers
from aulas.models.bloque_model import Bloque
from aulas.models.aula_model import Aula


class BloqueDetailSerializer(serializers.ModelSerializer):
    # CORRECCIÓN: se agregan estado y estado_display (faltaban en la versión original).
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

   # se usa el valor anotado; si no, cae a la query (retrocompatible).
    total_aulas = serializers.SerializerMethodField()
    siguiente_codigo_aula = serializers.SerializerMethodField()

    class Meta:
        model  = Bloque
        fields = [
            'id', 'nombre', 'codigo', 'pisos', 'capacidad_maxima',
            'estado', 'estado_display',
            'descripcion', 'imagen', 'total_aulas', 'siguiente_codigo_aula',
        ]

    def get_total_aulas(self, obj):
        if hasattr(obj, 'total_aulas'):
            return obj.total_aulas
        return obj.aulas.count()

    def get_siguiente_codigo_aula(self, obj):
        return Aula.generar_siguiente_codigo(obj)