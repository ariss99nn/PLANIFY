import re
from django.db import models
from django.core.exceptions import ValidationError
from core.shared.validators import validate_imagen_5mb

# Palabras genéricas que no aportan identidad al bloque y se ignoran al
# generar el código automático (ver Bloque.generar_codigo).
_PALABRAS_VACIAS = {
    'bloque', 'edificio', 'modulo', 'módulo', 'torre', 'zona', 'sede',
    'de', 'del', 'la', 'las', 'el', 'los', 'y', 'en', 'a', 'un', 'una',
}


class Bloque(models.Model):
    class Estado(models.TextChoices):
        ACTIVO        = 'ACT',  'Activo'
        MANTENIMIENTO = 'MANT', 'Mantenimiento'
        INACTIVO      = 'INAC', 'Inactivo'

    nombre           = models.CharField(max_length=50, unique=True)
    codigo           = models.CharField(
        max_length=8,
        unique=True,
        help_text='Código corto autogenerado a partir del nombre (ej. "Bloque C" -> '
                   '"C", "Bloque Test de Verificación" -> "TV"), usado como prefijo '
                   'para generar el código de sus aulas (ej. C-1, C-2).',
    )
    pisos            = models.PositiveIntegerField(
        help_text='Número de pisos del bloque.',
    )
    capacidad_maxima = models.PositiveIntegerField(
        help_text='Capacidad total de personas en el bloque.',
    )
    # CORRECCIÓN: se elimina db_index=True del campo porque ya existe
    # models.Index(fields=['estado']) en Meta → índice duplicado.
    estado      = models.CharField(
        max_length=10,
        choices=Estado.choices,
        default=Estado.ACTIVO,
    )
    descripcion = models.TextField(blank=True)
    imagen      = models.ImageField(
        upload_to='bloques/',
        null=True,
        blank=True,
        validators=[validate_imagen_5mb],
    )

    class Meta:
        verbose_name        = 'Bloque'
        verbose_name_plural = 'Bloques'
        ordering            = ['nombre']
        indexes = [
            models.Index(fields=['estado']),
        ]

    def __str__(self):
        return self.nombre

    @staticmethod
    def generar_codigo(nombre, excluir_pk=None):
        """
        Deriva un código corto e identificable a partir del nombre del bloque:
        toma la inicial de cada palabra "significativa" (ignora palabras
        genéricas como "Bloque", "de", "del"...). Ej.:
          "Bloque C"                     -> "C"
          "bloque B"                     -> "B"
          "Bloque Test de Verificación"  -> "TV"
        Si el resultado ya existe, agrega un sufijo numérico ("TV2", "TV3"...).
        """
        palabras = re.findall(r"[^\W\d_]+|\d+", nombre, flags=re.UNICODE)
        significativas = [p for p in palabras if p.lower() not in _PALABRAS_VACIAS]
        if not significativas:
            significativas = palabras or ['B']

        base = ''.join(p[0] for p in significativas).upper()[:6] or 'B'

        qs = Bloque.objects.all()
        if excluir_pk:
            qs = qs.exclude(pk=excluir_pk)
        existentes = set(qs.values_list('codigo', flat=True))

        candidato = base
        sufijo = 1
        while candidato in existentes:
            sufijo += 1
            candidato = f'{base}{sufijo}'
        return candidato

    def clean(self):
        errors = {}
        if self.codigo:
            self.codigo = self.codigo.strip().upper()
            if not self.codigo.isalnum():
                errors['codigo'] = 'El código solo puede contener letras y números (sin espacios ni guiones).'
        if self.capacidad_maxima is not None and self.capacidad_maxima <= 0:
            errors['capacidad_maxima'] = 'La capacidad debe ser mayor a 0.'
        if self.pisos is not None and self.pisos <= 0:
            errors['pisos'] = 'El número de pisos debe ser mayor a 0.'
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if not kwargs.get('update_fields'):
            self.full_clean()
        super().save(*args, **kwargs)