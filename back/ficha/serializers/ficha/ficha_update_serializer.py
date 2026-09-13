# ficha/serializers/ficha/ficha_update_serializer.py
from rest_framework import serializers
from django.contrib.auth import get_user_model
from ficha.models.ficha_model import Ficha
from ficha.services.ficha_calculo_service import calcular_fecha_finalizacion

User = get_user_model()


class FichaUpdateSerializer(serializers.ModelSerializer):
    """
    Actualización general de ficha.
    El cambio de etapa tiene su propio serializer (FichaEtapaUpdateSerializer)
    para garantizar que se registre el historial correctamente.

    Campos que NO se editan aquí (por diseño):
      - 'numero_estudiantes_estimado': el cupo queda fijo desde la
        creación. Lo que sí cambia con el tiempo es
        'numero_estudiantes_real' (estudiantes activos), que se calcula
        solo y nunca se edita a mano.
      - 'trimestre': solo avanza mediante Ficha.avanzar_trimestre(), nunca
        se fija manualmente desde un formulario general.
      - 'horas_semanales_objetivo': se calculó automáticamente al crear la
        ficha en función de las horas del programa; no se recalcula por
        edición manual de otros campos.
      - 'cadena_formacion': una ficha ya creada no puede cambiar de
        modalidad (cadena de formación se define solo al crear).
      - 'fecha_finalizacion': se recalcula automáticamente si cambia
        'fecha_inicio', según el nivel del programa.

    Cambiar el jefe de grupo de una ficha que ya tenía uno asignado exige
    'confirmar_cambio_docente=true' explícito en el payload — evita que
    una edición accidental de otro campo reemplace al docente responsable
    sin que quien edita se dé cuenta. No se exige confirmación cuando la
    ficha no tenía jefe de grupo (asignación inicial) ni cuando se está
    quitando (jefe_grupo=null), solo cuando se reemplaza uno por otro.
    """

    confirmar_cambio_docente = serializers.BooleanField(
        required=False, default=False, write_only=True,
    )

    class Meta:
        model  = Ficha
        fields = [
            'jornada', 'estado', 'jefe_grupo', 'fecha_inicio',
            'confirmar_cambio_docente',
        ]

    # ── Validadores de campo ───────────────────────────────────────────────

    def validate_jefe_grupo(self, docente):
        if docente is None:
            return docente
        if not docente.estado:
            raise serializers.ValidationError(
                'El jefe de grupo no puede ser un docente inactivo.'
            )
        return docente

    # ── Validador cruzado ──────────────────────────────────────────────────

    def validate(self, data):
        if 'jefe_grupo' in data:
            actual = self.instance.jefe_grupo_id
            nuevo  = data['jefe_grupo'].id if data['jefe_grupo'] else None
            reemplazo = actual is not None and nuevo is not None and actual != nuevo
            if reemplazo and not data.get('confirmar_cambio_docente'):
                raise serializers.ValidationError({
                    'confirmar_cambio_docente': (
                        'Esta ficha ya tiene un jefe de grupo asignado. '
                        'Confirma el cambio para reemplazarlo.'
                    )
                })
        return data

    # ── Persistencia ─────────────────────────────────────────────────────

    def update(self, instance, validated_data):
        validated_data.pop('confirmar_cambio_docente', None)
        if 'fecha_inicio' in validated_data:
            nueva_fecha_inicio = validated_data['fecha_inicio']
            if nueva_fecha_inicio != instance.fecha_inicio:
                validated_data['fecha_finalizacion'] = calcular_fecha_finalizacion(
                    nueva_fecha_inicio, instance.version, instance.cadena_formacion,
                )
        return super().update(instance, validated_data)
