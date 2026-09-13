import copy
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from aulas.models.aula_model import Aula
from aulas.models.bloque_model import Bloque


class AulaCreateSerializer(serializers.ModelSerializer):
    # Por defecto el código se autogenera a partir del bloque (ej. "C-1",
    # "C-2"...). Si el cliente envía uno explícito (generación automática
    # desactivada desde el frontend), se usa ese en su lugar -- útil para
    # aulas con nombre propio ("Biblioteca", "Audiovisuales") en vez de
    # un código secuencial.
    codigo_aula = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model  = Aula
        fields = [
            'codigo_aula', 'capacidad', 'tipo_aula',
            'estado', 'bloque', 'piso',
            'descripcion', 'imagen', 'equipamiento',
        ]

    def validate_codigo_aula(self, value):
        value = value.strip()
        if not value:
            return value
        if Aula.objects.filter(codigo_aula=value).exists():
            raise serializers.ValidationError('Ya existe un aula con este código.')
        return value

    def create(self, validated_data):
        codigo_manual = validated_data.get('codigo_aula')
        if codigo_manual:
            return super().create(validated_data)
        # Lock de la fila del bloque para evitar que dos creaciones
        # concurrentes en el mismo bloque generen el mismo código.
        with transaction.atomic():
            bloque = Bloque.objects.select_for_update().get(pk=validated_data['bloque'].pk)
            validated_data['codigo_aula'] = Aula.generar_siguiente_codigo(bloque)
            return super().create(validated_data)

    def validate(self, attrs):
        # CORRECCIÓN: usar copy + setattr para respetar datos existentes en update,
        # y capturar únicamente DjangoValidationError (no Exception genérico).
        temp = copy.copy(self.instance) if self.instance else Aula()
        for key, val in attrs.items():
            if key == 'equipamiento':   # M2M — no aplica a clean()
                continue
            setattr(temp, key, val)

        try:
            temp.clean()
        except DjangoValidationError as e:
            raise serializers.ValidationError(
                e.message_dict if hasattr(e, 'message_dict')
                else {'non_field_errors': e.messages}
            )
        return attrs