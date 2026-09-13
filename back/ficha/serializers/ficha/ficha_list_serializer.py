# ficha/serializers/ficha/ficha_list_serializer.py
from rest_framework import serializers
from ficha.models.ficha_model import Ficha


class FichaListSerializer(serializers.ModelSerializer):
    # FIX: eliminado `qs = Ficha.objects.select_related(...)` a nivel de clase.
    # Ejecutaba una query en la importación del módulo, nunca era usado por el
    # serializer, y podía romper en entornos sin migraciones aplicadas.
    # La optimización de queryset corresponde al ViewSet (get_queryset).

    programa_nombre = serializers.CharField(
        source='version.programa.nombre', read_only=True
    )
    version_numero = serializers.IntegerField(
        source='version.numero', read_only=True
    )
    jornada_display = serializers.CharField(
        source='get_jornada_display', read_only=True
    )
    etapa_display = serializers.CharField(
        source='get_etapa_display', read_only=True
    )
    # Lee el valor anotado en la queryset (get_queryset del view), evitando
    # así N+1 queries; el campo expuesto en la API sigue llamándose igual.
    numero_estudiantes_real = serializers.IntegerField(
        source='numero_estudiantes_anotado', read_only=True
    )
    # FIX: Docente no expone campo 'nombre' (solo la @property
    # 'nombre_completo', delegada a user.nombre_completo). El source
    # anterior apuntaba a un atributo inexistente y siempre devolvía el
    # `default=None`, dejando "sin jefe de grupo" incluso cuando la ficha
    # sí tenía uno asignado.
    jefe_grupo_nombre = serializers.CharField(
        source='jefe_grupo.nombre_completo', read_only=True, default=None
    )
    programa_nivel = serializers.CharField(
        source='version.programa.get_nivel_display', read_only=True
    )
    programa_tipo_formacion = serializers.CharField(
        source='version.programa.tipo_formacion', read_only=True
    )

    class Meta:
        model  = Ficha
        fields = [
            'id', 'codigo_ficha',
            'programa_nombre', 'programa_nivel', 'programa_tipo_formacion',
            'version_numero',
            'jornada', 'jornada_display',
            'etapa', 'etapa_display',
            'trimestre', 'estado',
            'cadena_formacion',
            'numero_estudiantes_estimado',
            'numero_estudiantes_real',
            'jefe_grupo_nombre',
            'fecha_inicio', 'fecha_finalizacion', 'fecha_paso_etapa_productiva',
        ]