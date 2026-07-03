from django.conf import settings
from django.db import models
from django.utils import timezone
from datetime import timedelta


class PasswordReset(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='password_resets',
    )
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Restablecimiento de contraseña'
        verbose_name_plural = 'Restablecimientos de contraseña'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'code']),
            models.Index(fields=['used']),
        ]

    def __str__(self):
        return f'PasswordReset({self.user_id}, used={self.used})'

    @staticmethod
    def get_expiration_time(hours=None):
        hours = hours or getattr(settings, 'PASSWORD_RESET_EXPIRY_HOURS', 2)
        return timezone.now() + timedelta(hours=hours)

    def is_expired(self):
        return timezone.now() > self.expires_at

    def is_valid(self):
        """Un código es válido si no fue usado ni expiró."""
        return not self.used and not self.is_expired()

    def mark_as_used(self):
        self.used = True
        self.save(update_fields=['used'])

    @classmethod
    def invalidate_previous_codes(cls, user):
        """Invalida todos los códigos pendientes del usuario."""
        cls.objects.filter(user=user, used=False).update(used=True)