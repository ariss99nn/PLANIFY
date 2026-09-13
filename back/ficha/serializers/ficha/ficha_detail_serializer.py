# ficha/serializers/ficha/ficha_detail_serializer.py
from rest_framework import serializers
from ficha.models.ficha_model import Ficha
from ficha.services.ficha_calculo_service import (
    calendario_trimestres,
    calendario_trimestres_productivos,
    distribucion_semanal,
    trimestres_correspondientes,
)


class FichaDetailSerializer(serializers.ModelSerializer):

    programa_nombre = serializers.CharField(
        source='version.programa.nombre', read_only=True
    )

    programa_nivel = serializers.SerializerMethodField()
    programa_tipo_formacion = serializers.CharField(
        source='version.programa.tipo_formacion', read_only=True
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
    numero_estudiantes_real = serializers.IntegerField(read_only=True)
    cupo_disponible = serializers.SerializerMethodField()
    trimestres_restantes = serializers.IntegerField(read_only=True)
    trimestres_totales_modalidad = serializers.SerializerMethodField()
    trimestres_ahorrados_cadena = serializers.SerializerMethodField()

    # FIX: Docente no expone campo 'nombre' (solo la @property
    # 'nombre_completo'). El source anterior apuntaba a un atributo
    # inexistente y siempre devolvía default=None, aun con jefe_grupo
    # asignado — esto rompía tanto el detalle de ficha como el
    # pre-cargado del selector de docente en "Editar ficha".
    jefe_grupo_nombre = serializers.CharField(
        source='jefe_grupo.nombre_completo', read_only=True, default=None
    )
    jefe_grupo_email = serializers.CharField(
        source='jefe_grupo.email', read_only=True, default=None
    )
    jefe_grupo_especialidad = serializers.CharField(
        source='jefe_grupo.especialidad', read_only=True, default=None
    )
    historial_etapas_reciente = serializers.SerializerMethodField()

    # Calendario/carga sugerida — informativos, no se persisten. Permiten
    # que la interfaz explique de dónde salen horas/semana y fechas sin
    # que el usuario tenga que calcularlo a mano.
    distribucion_semanal_sugerida = serializers.SerializerMethodField()
    calendario_trimestres = serializers.SerializerMethodField()
    # MODIFICACIÓN (Módulo 7): calendario informativo de la etapa
    # productiva, análogo al de la etapa lectiva.
    calendario_trimestres_productivos = serializers.SerializerMethodField()

    class Meta:
        model = Ficha
        fields = [
            'id', 'codigo_ficha',
            'version', 'programa_nombre', 'programa_nivel',
            'programa_tipo_formacion', 'version_numero',
            'jornada', 'jornada_display',
            'etapa', 'etapa_display',
            'trimestre', 'trimestres_restantes',
            'trimestres_totales_modalidad', 'trimestres_ahorrados_cadena',
            'horas_semanales_objetivo',
            'estado', 'cadena_formacion',
            'numero_estudiantes_estimado',
            'numero_estudiantes_real',
            'cupo_disponible',
            'jefe_grupo', 'jefe_grupo_nombre', 'jefe_grupo_email',
            'jefe_grupo_especialidad',
            'fecha_inicio', 'fecha_finalizacion', 'fecha_paso_etapa_productiva',
            'distribucion_semanal_sugerida', 'calendario_trimestres',
            'calendario_trimestres_productivos',
            'historial_etapas_reciente',
            'created_at', 'updated_at',
        ]

    def get_historial_etapas_reciente(self, obj):
        from ficha.serializers.historial_etapa.historial_etapa_list_serializer import (
            HistorialEtapaListSerializer,
        )
        return HistorialEtapaListSerializer(
            obj.historial_etapas.all()[:5], many=True
        ).data

    def get_programa_nivel(self, obj):
        return obj.version.programa.get_nivel_display()

    def get_cupo_disponible(self, obj):
        """Cupo estimado (fijo desde la creación) menos estudiantes reales
        activos. Nunca negativo de cara al usuario."""
        return max(0, obj.numero_estudiantes_estimado - obj.numero_estudiantes_real)

    def get_trimestres_totales_modalidad(self, obj):
        return trimestres_correspondientes(obj.version.programa, obj.cadena_formacion)

    def get_trimestres_ahorrados_cadena(self, obj):
        """Trimestres que se ahorra esta ficha frente a la oferta estándar
        del programa por ir en cadena de formación (0 si no aplica)."""
        programa = obj.version.programa
        if not obj.cadena_formacion or not programa.trimestres_cadena:
            return 0
        return max(0, programa.trimestres_totales - programa.trimestres_cadena)

    def get_distribucion_semanal_sugerida(self, obj):
        return distribucion_semanal(obj.horas_semanales_objetivo, obj.jornada)

    def get_calendario_trimestres(self, obj):
        return calendario_trimestres(
            obj.fecha_inicio, obj.version.programa, obj.cadena_formacion,
        )

    def get_calendario_trimestres_productivos(self, obj):
        return calendario_trimestres_productivos(
            obj.fecha_inicio, obj.version, obj.cadena_formacion,
        )
