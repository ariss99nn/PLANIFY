import copy
from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from aulas.models.bloque_model import Bloque


class BloqueCreateSerializer(serializers.ModelSerializer):
    # El código se autogenera a partir del nombre (ver Bloque.generar_codigo),
    # no se recibe del cliente.
    codigo = serializers.CharField(read_only=True)

    class Meta:
        model  = Bloque
        fields = [
            'nombre', 'codigo', 'pisos', 'capacidad_maxima',
            'estado', 'descripcion', 'imagen',
        ]

    def create(self, validated_data):
        # Reintenta ante una colisión de códigos por creación concurrente
        # (Bloque.generar_codigo no bloquea la tabla; el unique constraint
        # de la BD es la última línea de defensa).
        for intento in range(5):
            validated_data['codigo'] = Bloque.generar_codigo(validated_data['nombre'])
            try:
                with transaction.atomic():
                    return super().create(validated_data)
            except IntegrityError:
                if intento == 4:
                    raise
                continue

    def validate_capacidad_maxima(self, value):
        if value <= 0:
            raise serializers.ValidationError('La capacidad máxima debe ser mayor a 0.')
        return value

    def validate_pisos(self, value):
        if value <= 0:
            raise serializers.ValidationError('El número de pisos debe ser mayor a 0.')
        return value

    def validate(self, attrs):
        temp = copy.copy(self.instance) if self.instance else Bloque()
        for key, val in attrs.items():
            setattr(temp, key, val)

        try:
            temp.clean()
        except DjangoValidationError as e:
            raise serializers.ValidationError(
                e.message_dict if hasattr(e, 'message_dict')
                else {'non_field_errors': e.messages}
            )
        return attrs