# ficha/serializers/ficha/ficha_etapa_update_serializer.py
from rest_framework import serializers
from ficha.models.ficha_model import Ficha


class FichaEtapaUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer exclusivo para cambiar la etapa de una ficha.
    Inyecta _cambiado_por en la instancia para que la señal
    pre_save registre quién hizo el cambio en HistorialEtapa.

    'trimestre' no es editable aquí: solo avanza mediante
    Ficha.avanzar_trimestre(), preservando la coherencia con
    'trimestres_restantes' usada para validar el paso a Productiva.
    """

    class Meta:
        model  = Ficha
        fields = ['etapa']

    def validate(self, data):
        if self.instance and 'etapa' in data:
            etapa_actual = self.instance.etapa
            etapa_nueva  = data['etapa']

            # No permitir revertir PRODUCTIVA → LECTIVA
            if (
                etapa_actual == Ficha.Etapa.PRODUCTIVA
                and etapa_nueva  == Ficha.Etapa.LECTIVA
            ):
                raise serializers.ValidationError({
                    'etapa': 'No se puede revertir de Productiva a Lectiva.'
                })

            # Solo se permite pasar a Productiva si el tiempo de la etapa
            # lectiva ya se cumplió (no quedan trimestres pendientes).
            if (
                etapa_nueva == Ficha.Etapa.PRODUCTIVA
                and etapa_actual != Ficha.Etapa.PRODUCTIVA
            ):
                restantes = self.instance.trimestres_restantes
                if restantes is None or restantes > 0:
                    raise serializers.ValidationError({
                        'etapa': (
                            'No se puede pasar a etapa Productiva: aún no se '
                            'ha cumplido el tiempo de la etapa lectiva '
                            f'(quedan {restantes if restantes is not None else "N/D"} '
                            'trimestre(s)).'
                        )
                    })

        return data

    def save(self, **kwargs):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            self.instance._cambiado_por = request.user
        return super().save(**kwargs)
