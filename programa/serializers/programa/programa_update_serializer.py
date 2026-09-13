# programa/serializers/programa/programa_update_serializer.py
from rest_framework import serializers
from programa.models.programa_model import Programa


class ProgramaUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Programa
        fields = [
            'nombre', 'descripcion', 'nivel',
            'horas_lectivas', 'horas_practicas', 'estado',
            'trimestres_totales', 'tipo_formacion', 'trimestres_cadena',
            'trimestres_productivos',
        ]

    def validate(self, data):
        horas_lectivas = data.get(
            'horas_lectivas',
            self.instance.horas_lectivas if self.instance else 0
        )
        horas_practicas = data.get(
            'horas_practicas',
            self.instance.horas_practicas if self.instance else 0
        )
        if horas_lectivas <= 0:
            raise serializers.ValidationError(
                {'horas_lectivas': 'Las horas lectivas deben ser mayores a 0.'}
            )
        if horas_practicas < 0:
            raise serializers.ValidationError(
                {'horas_practicas': 'Las horas prácticas no pueden ser negativas.'}
            )

        tipo_formacion = data.get(
            'tipo_formacion',
            self.instance.tipo_formacion if self.instance else Programa.TipoFormacion.POR_OFERTA
        )
        nivel = data.get(
            'nivel',
            self.instance.nivel if self.instance else Programa.Nivel.TECNICO
        )
        trimestres_totales = data.get(
            'trimestres_totales',
            self.instance.trimestres_totales if self.instance else 6
        )
        trimestres_cadena = data.get(
            'trimestres_cadena',
            self.instance.trimestres_cadena if self.instance else None
        )

        if tipo_formacion == Programa.TipoFormacion.CADENA_FORMACION:
            if nivel != Programa.Nivel.TECNOLOGIA:
                raise serializers.ValidationError(
                    {'tipo_formacion': 'La cadena de formación solo aplica para programas de nivel Tecnología.'}
                )
            if not trimestres_cadena:
                raise serializers.ValidationError(
                    {'trimestres_cadena': 'Requerido para cadena de formación.'}
                )
            if trimestres_cadena >= trimestres_totales:
                raise serializers.ValidationError(
                    {'trimestres_cadena': 'Debe ser menor que trimestres_totales.'}
                )

        if nivel == Programa.Nivel.CURSO_CORTO:
            preset = Programa.PRESETS[Programa.Nivel.CURSO_CORTO]
            minimo, maximo = preset['horas_lectivas_min'], preset['horas_lectivas_max']
            if not (minimo <= horas_lectivas <= maximo):
                raise serializers.ValidationError(
                    {'horas_lectivas': f'Un curso corto debe tener entre {minimo} y {maximo} horas lectivas.'}
                )
        return data