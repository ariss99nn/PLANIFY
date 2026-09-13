# programa/serializers/modulo/modulo_create_serializer.py
from django.db.models import Max
from rest_framework import serializers
from programa.models.modulo_model import Modulo


class ModuloCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Modulo
        fields = [
            'version', 'nombre', 'descripcion', 'orden',
            'horas_lectivas', 'horas_practicas', 'estado',
        ]
        extra_kwargs = {
            'orden': {'required': False},
        }

    def get_unique_together_validators(self):
        # DRF agrega automáticamente un UniqueTogetherValidator por el
        # unique_together=('version', 'orden') del modelo, y ese validador
        # fuerza 'orden' a required=True sin importar extra_kwargs (es
        # comportamiento documentado de DRF). Se desactiva porque la
        # unicidad ya se valida a mano abajo, permitiendo omitir 'orden'
        # para que se autoasigne.
        return []

    def validate(self, data):
        version = data.get('version')
        orden = data.get('orden')

        if orden is None:
            # Sin orden explícito: se asigna automáticamente la siguiente
            # posición libre dentro de la versión.
            ultimo = Modulo.objects.filter(version=version).aggregate(
                Max('orden')
            )['orden__max']
            data['orden'] = (ultimo or 0) + 1
        elif Modulo.objects.filter(version=version, orden=orden).exists():
            raise serializers.ValidationError({
                'orden': (
                    f'Ya existe un módulo con orden {orden} '
                    f'en la versión {version}.'
                )
            })
        if data.get('horas_lectivas', 0) <= 0:
            raise serializers.ValidationError(
                {'horas_lectivas': 'Las horas lectivas deben ser mayores a 0.'}
            )
        if data.get('horas_practicas', 0) < 0:
            raise serializers.ValidationError(
                {'horas_practicas': 'Las horas prácticas no pueden ser negativas.'}
            )
        return data