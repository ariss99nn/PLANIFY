from django.conf import settings
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class AsignacionPermiso(models.Model):
    """
    Asignación individual y TEMPORAL de un permiso a un usuario puntual,
    por fuera de lo que ya le da su rol/grupo (ver
    users.services.role_service.sync_user_group) -- pensada para casos
    especiales o fortuitos: por ejemplo un docente o el vocero de una
    ficha que necesita, por un periodo acotado, un permiso que
    normalmente no le corresponde por su rol.

    El permiso se otorga de verdad sobre `usuario.user_permissions` (no
    es solo un registro informativo), así que `request.user.has_perm(...)`
    ya lo refleja mientras esté vigente. Vence solo: un scheduler externo
    (GitHub Actions / cron-job.org, ver core/views/cron_view.py -- este
    proyecto no usa Celery Beat) llama periódicamente al management
    command `revocar_permisos_expirados`.
    """

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='permisos_asignados',
        help_text='Usuario que recibe el permiso temporal.',
    )
    permiso = models.ForeignKey(
        Permission,
        on_delete=models.PROTECT,
        related_name='asignaciones_temporales',
    )
    motivo = models.TextField(
        help_text='Justificación del caso especial (ej. "Vocero de la ficha 2536402").',
    )
    asignado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='permisos_que_asigno',
    )
    fecha_asignacion = models.DateTimeField(auto_now_add=True)
    fecha_expiracion = models.DateTimeField(
        help_text='Fecha/hora en que el permiso se revoca automáticamente.',
    )

    activo = models.BooleanField(default=True, db_index=True)
    revocado_en = models.DateTimeField(null=True, blank=True)
    revocado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='permisos_que_revoco',
        help_text='Quién lo revocó manualmente. Vacío si expiró solo.',
    )

    class Meta:
        verbose_name        = 'Asignación de permiso temporal'
        verbose_name_plural = 'Asignaciones de permisos temporales'
        ordering = ['-fecha_asignacion']
        indexes = [
            models.Index(fields=['usuario', 'activo']),
            models.Index(fields=['activo', 'fecha_expiracion']),
        ]

    def __str__(self):
        estado = 'activo' if self.activo else 'revocado'
        return f"{self.usuario} — {self.permiso.codename} ({estado})"

    def clean(self):
        if self.asignado_por_id and self.usuario_id and self.asignado_por_id == self.usuario_id:
            raise ValidationError('No puedes asignarte un permiso a ti mismo.')
        if self.fecha_expiracion and self.fecha_expiracion <= timezone.now():
            raise ValidationError({
                'fecha_expiracion': 'Debe ser una fecha futura -- el permiso es temporal.',
            })

    def save(self, *args, **kwargs):
        if not kwargs.get('update_fields'):
            self.full_clean()
        super().save(*args, **kwargs)

    @property
    def esta_vigente(self) -> bool:
        return self.activo and timezone.now() < self.fecha_expiracion

    def revocar(self, usuario=None) -> None:
        """
        Revoca el permiso real y marca el registro. `usuario=None`
        significa revocación automática (el cron detectó que expiró).
        """
        if not self.activo:
            return
        self.usuario.user_permissions.remove(self.permiso)
        self.activo       = False
        self.revocado_en  = timezone.now()
        self.revocado_por = usuario
        self.save(update_fields=['activo', 'revocado_en', 'revocado_por'])
