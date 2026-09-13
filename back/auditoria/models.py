from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """
    Registro persistente y consultable de operaciones de escritura.

    ANTES: `core/middleware/audit_middleware.py` solo escribía estas
    operaciones a un logger de texto (`logger.info("AUDIT | ...")`).
    Funciona para debugging en el servidor, pero no hay forma de que un
    coordinador pregunte "¿quién modificó esta ficha y cuándo?" sin
    entrar a grepear logs a mano.

    AHORA: el mismo middleware también crea uno de estos registros,
    consultable desde el admin de Django o desde el endpoint
    GET /api/v1/auditoria/ (ver auditoria/views/).
    """

    METODO_CHOICES = [
        ('POST', 'POST'),
        ('PATCH', 'PATCH'),
        ('PUT', 'PUT'),
        ('DELETE', 'DELETE'),
    ]

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='audit_logs',
        help_text='Null si la operación fue anónima.',
    )
    metodo = models.CharField(max_length=10, choices=METODO_CHOICES, db_index=True)
    path = models.CharField(max_length=255, db_index=True)
    status_code = models.PositiveSmallIntegerField()
    duracion_ms = models.FloatField()
    ip = models.GenericIPAddressField(null=True, blank=True)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Registro de auditoría'
        verbose_name_plural = 'Registros de auditoría'
        ordering = ['-fecha']
        indexes = [
            models.Index(fields=['usuario', 'fecha']),
            models.Index(fields=['path', 'fecha']),
        ]

    def __str__(self):
        quien = self.usuario.email if self.usuario_id else 'anónimo'
        return f'{self.metodo} {self.path} — {quien} ({self.status_code})'
