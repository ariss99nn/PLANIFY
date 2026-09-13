# ficha/serializers/ficha/ficha_create_serializer.py
from django.utils import timezone
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from django.contrib.auth import get_user_model
from ficha.models.ficha_model import Ficha
from ficha.services.ficha_calculo_service import (
    calcular_horas_semanales,
    calcular_fecha_finalizacion,
    calcular_fecha_paso_etapa_productiva,
    puede_usar_cadena_formacion,
    validar_fecha_inicio_periodo,
    generar_codigo_ficha_unico,
)

User = get_user_model()


class FichaCreateSerializer(serializers.ModelSerializer):
    """
    Al crear una ficha:
      - 'codigo_ficha' se genera automáticamente en el servidor siguiendo
        el patrón numérico del SENA (ver
        `ficha_calculo_service.generar_codigo_ficha_unico`); no se acepta
        desde el cliente — queda como campo de solo lectura en la
        respuesta.
      - 'trimestre' siempre inicia en 1 (no se solicita al usuario).
      - 'horas_semanales_objetivo' se calcula automáticamente distribuyendo
        las horas del programa/versión (competencias/módulos) a lo largo
        de los trimestres correspondientes.
      - 'fecha_finalizacion' se calcula automáticamente según el nivel de
        formación del programa (Técnico, Tecnólogo o Curso Corto).
      - 'fecha_inicio' es opcional; si no se envía, se usa la fecha actual.
        Solo se acepta un mes de corte de matrícula (enero/marzo/julio/
        octubre).
      - 'cadena_formacion' solo se define aquí, en la creación; una vez
        creada la ficha no puede cambiar de modalidad. Solo aplica a
        programas de Tecnología configurados explícitamente para ello.
      - 'numero_estudiantes_estimado' queda fijo desde la creación: no es
        editable después (ver FichaUpdateSerializer). Lo que sí varía con
        el tiempo es 'numero_estudiantes_real', calculado de los
        estudiantes activos.
    """

    fecha_inicio = serializers.DateField(required=False)
    codigo_ficha = serializers.CharField(read_only=True)

    class Meta:
        model  = Ficha
        fields = [
            'codigo_ficha', 'version', 'jornada',
            'numero_estudiantes_estimado', 'etapa',
            'estado', 'cadena_formacion',
            'jefe_grupo', 'fecha_inicio',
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

    def validate_numero_estudiantes_estimado(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                'El número de estudiantes estimado debe ser mayor a 0.'
            )
        return value

    def validate_fecha_inicio(self, value):
        try:
            validar_fecha_inicio_periodo(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages[0])
        return value

    # ── Validador cruzado ──────────────────────────────────────────────────

    def validate(self, data):
        version = data.get('version')
        cadena  = data.get('cadena_formacion', False)

        # Versión vigente
        if version and not version.vigente:
            raise serializers.ValidationError({
                'version': 'Solo se pueden crear fichas sobre versiones vigentes.'
            })

        if version:
            programa = version.programa

            # Cadena coherente con el programa: mensaje explícito de por qué,
            # en vez de dejar que la excepción genérica del modelo suba sin
            # contexto (el frontend puede mostrar esto mismo antes de
            # siquiera dejar activar el interruptor).
            if cadena and not puede_usar_cadena_formacion(programa):
                if programa.nivel != programa.Nivel.TECNOLOGIA:
                    detalle = 'la cadena de formación solo aplica a programas de nivel Tecnología.'
                elif not programa.trimestres_cadena:
                    detalle = 'el programa no tiene configurados trimestres de cadena de formación.'
                else:
                    detalle = 'el programa no está configurado como cadena de formación.'
                raise serializers.ValidationError({
                    'cadena_formacion': f'Esta ficha no puede ser de cadena de formación: {detalle}'
                })

        return data

    # ── Cálculo automático ──────────────────────────────────────────────────

    def create(self, validated_data):
        version = validated_data['version']
        cadena  = validated_data.get('cadena_formacion', False)

        fecha_inicio = validated_data.get('fecha_inicio') or timezone.now().date()

        validated_data['codigo_ficha'] = generar_codigo_ficha_unico()
        validated_data['fecha_inicio']                    = fecha_inicio
        validated_data['fecha_finalizacion']              = calcular_fecha_finalizacion(
            fecha_inicio, version, cadena,
        )
        # MODIFICACIÓN (Módulo 7): se persiste también el corte intermedio
        # (fin de la etapa lectiva / inicio de la etapa productiva) como
        # dato propio de la ficha, no solo derivable en el detalle.
        validated_data['fecha_paso_etapa_productiva'] = calcular_fecha_paso_etapa_productiva(
            fecha_inicio, version, cadena,
        )
        validated_data['horas_semanales_objetivo'] = calcular_horas_semanales(
            version, cadena,
        )
        # El trimestre siempre inicia en 1; no se acepta desde el cliente.
        validated_data['trimestre'] = 1

        return Ficha.objects.create(**validated_data)
