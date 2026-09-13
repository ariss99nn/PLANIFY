import copy
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from aulas.models.aula_model import Aula
from aulas.models.bloque_model import Bloque


class AulaUpdateSerializer(serializers.ModelSerializer):
    # Inmutable por defecto salvo que el aula cambie de bloque (se regenera
    # para seguir la serie del nuevo bloque). El cliente puede sin embargo
    # enviar un código manual explícito para renombrar el aula libremente
    # (ej. "Biblioteca"), lo que tiene prioridad sobre la regeneración.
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
        qs = Aula.objects.filter(codigo_aula=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Ya existe un aula con este código.')
        return value

    def update(self, instance, validated_data):
        if validated_data.get('codigo_aula'):
            return super().update(instance, validated_data)
        validated_data.pop('codigo_aula', None)  # no pisar con '' si venía vacío
        nuevo_bloque = validated_data.get('bloque')
        if nuevo_bloque and nuevo_bloque.pk != instance.bloque_id:
            with transaction.atomic():
                bloque = Bloque.objects.select_for_update().get(pk=nuevo_bloque.pk)
                validated_data['codigo_aula'] = Aula.generar_siguiente_codigo(bloque)
                return super().update(instance, validated_data)
        return super().update(instance, validated_data)

    def validate(self, attrs):
        # CORRECCIÓN: copy del instance existente antes de aplicar cambios,
        # para que partial=True no deje campos en None y rompa clean().
        temp = copy.copy(self.instance) if self.instance else Aula()
        for key, val in attrs.items():
            if key == 'equipamiento':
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