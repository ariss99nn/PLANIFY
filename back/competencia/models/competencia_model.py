# competencia/models/competencia_model.py
from django.db import models
from django.core.exceptions import ValidationError
from competencia.models.asignatura_model import Asignatura


class Competencia(models.Model):

    class TipoCompetencia(models.TextChoices):
        PRINCIPAL    = 'PRINCIPAL',    'Principal'
        TRANSVERSAL  = 'TRANSVERSAL',  'Transversal'

    asignatura = models.ForeignKey(
        Asignatura,
        on_delete=models.PROTECT,
        related_name='competencias',
        null=True,
        blank=True,
        help_text='Null si es transversal (pertenece al centro, no a un módulo).',
    )
    tipo = models.CharField(
        max_length=15,
        choices=TipoCompetencia.choices,
        default=TipoCompetencia.PRINCIPAL,
        db_index=True,
    )
    es_induccion = models.BooleanField(
        default=False,
        help_text='Marca esta competencia transversal como inducción obligatoria en trimestre 1.',
    )
    induccion_activa = models.BooleanField(
        default=True,
        help_text='Permite al administrador desactivar la inducción.',
    )
    codigo = models.CharField(
        max_length=20,
        unique=True,
        help_text='Código único. Ej: COMP-001.',
    )
    nombre      = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)

    horas_trimestre_transversal = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text='Solo aplica para competencias transversales.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Competencia'
        verbose_name_plural = 'Competencias'
        ordering            = ['tipo', 'codigo']
        
    def __str__(self):
        return f"[{self.get_tipo_display()}] {self.codigo} — {self.nombre}"

    def clean(self):
        if self.tipo == self.TipoCompetencia.PRINCIPAL:
            if not self.asignatura_id:
                raise ValidationError(
                    {'asignatura': 'Las competencias principales deben tener una asignatura.'}
                )
            # CORRECCIÓN: horas_trimestre_transversal debe ser null para principales
            if self.horas_trimestre_transversal is not None:
                raise ValidationError(
                    {'horas_trimestre_transversal': 'Este campo solo aplica a competencias transversales.'}
                )

        if self.tipo == self.TipoCompetencia.TRANSVERSAL:
            if self.asignatura_id:
                raise ValidationError(
                    {'asignatura': 'Las competencias transversales no pertenecen a una asignatura.'}
                )
            # CORRECCIÓN: transversales deben definir sus horas
            if self.horas_trimestre_transversal is None:
                raise ValidationError(
                    {'horas_trimestre_transversal': 'Las competencias transversales deben tener horas definidas.'}
                )
        if self.es_induccion and self.tipo != self.TipoCompetencia.TRANSVERSAL:
            raise ValidationError({'es_induccion': 'Solo competencias transversales pueden ser inducción.'})
    
    def save(self, *args, **kwargs):
        if not kwargs.get('update_fields'):
            self.full_clean()
        super().save(*args, **kwargs)

    @property
    def horas_estimadas(self):
        """
        MODIFICACIÓN (Módulo 8 - Competencias, backend): horas estimadas de
        la competencia, con una única fuente de verdad reutilizable por
        cualquier consumidor (reportes, analítica, exportación) en vez de
        que cada uno reimplemente el cálculo por su cuenta.

        - TRANSVERSAL: usa directamente `horas_trimestre_transversal`
          (dato propio de la competencia).
        - PRINCIPAL: las competencias principales no guardan horas propias
          (se definen a nivel de asignatura); se estiman repartiendo
          `asignatura.total_horas` en partes iguales entre todas las
          competencias principales de esa asignatura. Esta es la misma
          regla que ya usaba `planificacion.distribucion_service` de forma
          inline — se centraliza aquí para que ambos lugares (y cualquier
          reporte futuro) queden sincronizados por construcción.
        """
        if self.tipo == self.TipoCompetencia.TRANSVERSAL:
            return self.horas_trimestre_transversal or 0

        if not self.asignatura_id:
            return 0
        total_principales = self.asignatura.competencias.filter(
            tipo=self.TipoCompetencia.PRINCIPAL,
        ).count()
        if not total_principales:
            return 0
        return max(1, self.asignatura.total_horas // total_principales)