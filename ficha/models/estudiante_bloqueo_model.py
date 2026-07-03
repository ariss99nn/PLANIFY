# ficha/models/estudiante_bloqueo_model.py
from datetime import timedelta
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

# Duración estándar del bloqueo: ~1 año, según política del programa para
# estudiantes que desertan o son cancelados por rendimiento.
DIAS_BLOQUEO_POR_DEFECTO = 365


class EstudianteBloqueo(models.Model):
    """
    Bloqueo temporal que impide asignar un estudiante a una nueva ficha
    (alta directa o reasignación) tras una deserción o cancelación por
    rendimiento. Se crea automáticamente (ver ficha_signals.py) al
    retirar a un estudiante con esos motivos, y dura
    DIAS_BLOQUEO_POR_DEFECTO días salvo que un administrador lo levante
    antes de tiempo.
    """

    class MotivoBloqueo(models.TextChoices):
        DESERCION = 'DESERCION', 'Deserción'
        CANCELADO = 'CANCELADO', 'Cancelado por rendimiento'
        MANUAL    = 'MANUAL',    'Bloqueo manual'

    estudiante = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='bloqueos',
        limit_choices_to={'rol': 'ESTUDIANTE'},
    )
    origen = models.ForeignKey(
        'ficha.FichaEstudiante',
        on_delete=models.SET_NULL,
        related_name='bloqueos_generados',
        null=True,
        blank=True,
        help_text='Retiro de ficha que originó el bloqueo, si aplica.',
    )
    motivo = models.CharField(
        max_length=20,
        choices=MotivoBloqueo.choices,
    )
    activo = models.BooleanField(
        default=True,
        db_index=True,
        help_text='False = fue levantado manualmente antes de tiempo.',
    )
    fecha_inicio = models.DateField(auto_now_add=True)
    fecha_fin = models.DateField(
        help_text='Fecha en la que el bloqueo expira por sí solo.'
    )
    desbloqueado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='desbloqueos_realizados',
        null=True,
        blank=True,
    )
    fecha_desbloqueo = models.DateTimeField(null=True, blank=True)
    observacion_desbloqueo = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Bloqueo de estudiante'
        verbose_name_plural = 'Bloqueos de estudiante'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['activo']),
            models.Index(fields=['estudiante', 'activo']),
        ]

    def __str__(self):
        return f"{self.estudiante.nombre_completo} — {self.get_motivo_display()}"

    def clean(self):
        if self.fecha_fin and self.fecha_inicio and self.fecha_fin < self.fecha_inicio:
            raise ValidationError({'fecha_fin': 'No puede ser anterior a fecha_inicio.'})

    def save(self, *args, **kwargs):
        if not self.fecha_fin:
            base = self.fecha_inicio or timezone.now().date()
            self.fecha_fin = base + timedelta(days=DIAS_BLOQUEO_POR_DEFECTO)
        if not kwargs.get('update_fields'):
            self.full_clean()
        super().save(*args, **kwargs)

    @property
    def vigente(self):
        """True si el bloqueo sigue activo y aún no expiró por fecha."""
        return self.activo and self.fecha_fin >= timezone.now().date()

    def levantar(self, usuario, observacion=''):
        self.activo = False
        self.desbloqueado_por = usuario
        self.fecha_desbloqueo = timezone.now()
        self.observacion_desbloqueo = observacion
        self.save(update_fields=[
            'activo', 'desbloqueado_por', 'fecha_desbloqueo', 'observacion_desbloqueo',
        ])

    @classmethod
    def bloqueo_vigente(cls, estudiante):
        """Devuelve el bloqueo vigente del estudiante, o None."""
        hoy = timezone.now().date()
        return cls.objects.filter(
            estudiante=estudiante, activo=True, fecha_fin__gte=hoy,
        ).order_by('-created_at').first()
