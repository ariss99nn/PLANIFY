# programa/models/programa_model.py
from django.db import models
from django.core.exceptions import ValidationError

class Programa(models.Model):
    class Nivel(models.TextChoices):
        TECNICO     = 'TECNICO',     'Tecnico'
        TECNOLOGIA  = 'TECNOLOGIA',  'Tecnologia'
        CURSO_CORTO = 'CURSO_CORTO', 'Curso Corto'
    class Estado(models.TextChoices):
        ACTIVO     = 'ACTIVO',     'Activo'
        INACTIVO   = 'INACTIVO',   'Inactivo'
        EN_REVISION= 'EN_REVISION','En revision'
    class TipoFormacion(models.TextChoices):
        POR_OFERTA       = 'POR_OFERTA',       'Por Oferta'
        CADENA_FORMACION = 'CADENA_FORMACION', 'Cadena de Formación'
        OTRO         = 'OTRO',         'Otro'
    nombre      = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    nivel = models.CharField(
        max_length=20, choices=Nivel.choices,
        default=Nivel.TECNICO, db_index=True,
    )
    horas_lectivas  = models.PositiveIntegerField()
    horas_practicas = models.PositiveIntegerField()
    estado = models.CharField(
        max_length=20, choices=Estado.choices,
        default=Estado.ACTIVO, db_index=True,
    )
    trimestres_totales = models.PositiveIntegerField(
        default=6,
        help_text='Total de trimestres antes de etapa productiva.',
    )
    tipo_formacion = models.CharField(
        max_length=20,
        choices=TipoFormacion.choices,
        default=TipoFormacion.POR_OFERTA,
        db_index=True,
    )
    trimestres_cadena = models.PositiveIntegerField(
        null=True, blank=True,
        help_text='Trimestres en etapa lectiva para cadena de formación. Menor a trimestres_totales.',
    )
    # MODIFICACIÓN (Módulo 7 - Programas): antes la duración de la etapa
    # productiva vivía únicamente como una constante fija en semanas dentro
    # de ficha_calculo_service (26 semanas para todos los niveles). Se
    # formaliza aquí como dato del programa para que:
    #   - Sea versionable/editable por programa (un programa puntual puede
    #     diferir del estándar SENA).
    #   - "Fecha estimada de paso a etapa productiva" y "Fecha estimada de
    #     finalización" puedan calcularse por separado, en trimestres, con
    #     la misma unidad que la etapa lectiva.
    # Si queda en None, se usa el valor de referencia SENA de PRESETS
    # según el nivel (ver trimestres_productivos_efectivos).
    trimestres_productivos = models.PositiveIntegerField(
        null=True, blank=True,
        help_text=(
            'Trimestres de etapa productiva (práctica/contrato de '
            'aprendizaje). Si se deja vacío se usa el valor de referencia '
            'SENA del nivel (ver PRESETS).'
        ),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Valores de referencia aproximados por nivel, usados como sugerencia
    # de autocompletado en el formulario (fuente única de verdad para que
    # backend y frontend no se desincronicen). No son límites estrictos
    # salvo donde se indica explícitamente en clean().
    # MODIFICACIÓN: se agrega la clave uniforme 'trimestres_productivos' en
    # los tres niveles (antes solo Tecnología la tenía, con otro nombre:
    # 'trimestres_practicos'), para que exista un único campo consistente
    # que el backend pueda leer sin importar el nivel. Ejemplo oficial SENA
    # usado como referencia: Tecnólogo = 9 trimestres totales
    # (7 lectivos + 2 productivos).
    PRESETS = {
        Nivel.TECNOLOGIA: {
            'trimestres_totales': 7,       # trimestres lectivos
            'trimestres_practicos': 2,     # alias legado, se mantiene por compatibilidad
            'trimestres_productivos': 2,   # trimestres en etapa productiva
            'horas_lectivas': 3120,
            'horas_practicas': 864,
            'duracion_meses_aprox': 27,
            'permite_cadena_formacion': True,
        },
        Nivel.TECNICO: {
            'trimestres_totales': 2,       # ≈ 6 meses lectivos (2 trimestres)
            'trimestres_productivos': 2,   # ≈ 6 meses productivos (2 trimestres)
            'meses_lectivo_aprox': 6,
            'meses_productivo_aprox': 6,
            'duracion_meses_aprox': 12,
            'permite_cadena_formacion': False,
        },
        Nivel.CURSO_CORTO: {
            'trimestres_totales': 1,
            'trimestres_productivos': 0,   # los cursos cortos no tienen etapa productiva
            'horas_lectivas_min': 40,
            'horas_lectivas_max': 80,
            'horas_practicas': 0,
            'permite_cadena_formacion': False,
        },
    }

    class Meta:
        verbose_name        = 'Programa'
        verbose_name_plural = 'Programas'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} ({self.get_nivel_display()})"
    
    def clean(self):
        if self.tipo_formacion == self.TipoFormacion.CADENA_FORMACION:
            if self.nivel != self.Nivel.TECNOLOGIA:
                raise ValidationError({
                    'tipo_formacion': 'La cadena de formación solo aplica para programas de nivel Tecnología.',
                })
            if not self.trimestres_cadena:
                raise ValidationError({'trimestres_cadena': 'Requerido para cadena de formación.'})
            if self.trimestres_cadena >= self.trimestres_totales:
                raise ValidationError({'trimestres_cadena': 'Debe ser menor que trimestres_totales.'})
        else:
            # Limpiar el campo si no aplica
            self.trimestres_cadena = None

        if self.nivel == self.Nivel.CURSO_CORTO:
            preset = self.PRESETS[self.Nivel.CURSO_CORTO]
            minimo, maximo = preset['horas_lectivas_min'], preset['horas_lectivas_max']
            if self.horas_lectivas is not None and not (minimo <= self.horas_lectivas <= maximo):
                raise ValidationError({
                    'horas_lectivas': f'Un curso corto debe tener entre {minimo} y {maximo} horas lectivas.',
                })
            
    def save(self, *args, **kwargs):
        if not kwargs.get('update_fields'):
            self.full_clean()
        super().save(*args, **kwargs)
        
    @property
    def total_horas(self):
        return self.horas_lectivas + self.horas_practicas

    @property
    def trimestres_productivos_efectivos(self):
        """
        MODIFICACIÓN (Módulo 7): valor de trimestres de etapa productiva a
        usar en los cálculos. Prioriza el override explícito del programa
        (`trimestres_productivos`); si no está definido, cae al valor de
        referencia SENA de PRESETS según el nivel. Curso Corto siempre es 0
        aunque no tenga preset explícito.
        """
        if self.trimestres_productivos is not None:
            return self.trimestres_productivos
        preset = self.PRESETS.get(self.nivel, {})
        return preset.get('trimestres_productivos', 0)

    @property
    def trimestres_formacion_totales(self):
        """
        Trimestres totales de la formación (lectiva + productiva), p.ej.
        7 + 2 = 9 para Tecnólogo, siguiendo el ejemplo oficial del SENA.
        """
        return self.trimestres_totales + self.trimestres_productivos_efectivos