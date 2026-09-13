# ficha/serializers/ficha_estudiante/ficha_estudiante_create_serializer.py
from rest_framework import serializers
from django.contrib.auth import get_user_model
from ficha.models.ficha_model import Ficha
from ficha.models.ficha_estudiante_model import FichaEstudiante

User = get_user_model()


class FichaEstudianteCreateSerializer(serializers.ModelSerializer):
    """
    'es_cadena' no se solicita al usuario: se deriva automáticamente de
    'ficha.cadena_formacion' para mantener la coherencia exigida por
    FichaEstudiante.clean() — si la ficha es de cadena, el estudiante
    también lo es; si no, no lo es.
    """

    class Meta:
        model  = FichaEstudiante
        fields = ['ficha', 'estudiante']

    # ── Validadores de campo ───────────────────────────────────────────────

    def validate_estudiante(self, user):
        if user.rol != User.Rol.ESTUDIANTE:
            raise serializers.ValidationError(
                'El usuario debe tener rol ESTUDIANTE.'
            )
        if not user.estado:
            raise serializers.ValidationError(
                'No se puede asignar un estudiante inactivo.'
            )
        from ficha.models.estudiante_bloqueo_model import EstudianteBloqueo
        bloqueo = EstudianteBloqueo.bloqueo_vigente(user)
        if bloqueo is not None:
            raise serializers.ValidationError(
                f'Este estudiante está bloqueado hasta {bloqueo.fecha_fin} '
                f'por {bloqueo.get_motivo_display().lower()}. '
                f'Un administrador debe reactivarlo antes de asignarlo.'
            )
        return user

    # ── Validador cruzado ──────────────────────────────────────────────────

    def validate(self, data):
        ficha      = data.get('ficha')
        estudiante = data.get('estudiante')

        # FIX: validación de estado de la ficha — faltaba completamente.
        if ficha.estado != Ficha.Estado.ACTIVA:
            raise serializers.ValidationError({
                'ficha': f'La ficha {ficha.codigo_ficha} no está activa.'
            })

        # Unicidad: el estudiante no puede estar ya en esta ficha (activo o no)
        if FichaEstudiante.objects.filter(ficha=ficha, estudiante=estudiante).exists():
            raise serializers.ValidationError(
                'Este estudiante ya está asignado a esta ficha.'
            )

        # FIX: unicidad de ficha activa consistente con FichaEstudiante.clean().
        activa_qs = FichaEstudiante.objects.filter(
            estudiante=estudiante, activo=True
        )
        if activa_qs.exists():
            codigo_activa = activa_qs.first().ficha.codigo_ficha
            raise serializers.ValidationError(
                f'El estudiante ya tiene una ficha activa ({codigo_activa}). '
                f'Use reasignación para cambiarlo.'
            )

        return data

    # ── Coherencia cadena automática ────────────────────────────────────────

    def create(self, validated_data):
        ficha = validated_data['ficha']
        validated_data['es_cadena'] = ficha.cadena_formacion
        return FichaEstudiante.objects.create(**validated_data)
