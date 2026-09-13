# shared/validators.py
import logging
import re

from django.core.exceptions import ValidationError as DjangoValidationError
from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

logger = logging.getLogger(__name__)


def validate_horas_positivas(horas_lectivas=None, horas_practicas=None):
    """Validación reutilizable para campos de horas en modelos Django."""
    errors = {}
    if horas_lectivas is not None and horas_lectivas <= 0:
        errors['horas_lectivas'] = 'Las horas lectivas deben ser mayores a 0.'
    if horas_practicas is not None and horas_practicas < 0:
        errors['horas_practicas'] = 'Las horas prácticas no pueden ser negativas.'
    if errors:
        raise DjangoValidationError(errors)


def validate_horas_serializer(horas_lectivas=None, horas_practicas=None):
    """Versión para serializers DRF."""
    errors = {}
    if horas_lectivas is not None and horas_lectivas <= 0:
        errors['horas_lectivas'] = 'Las horas lectivas deben ser mayores a 0.'
    if horas_practicas is not None and horas_practicas < 0:
        errors['horas_practicas'] = 'Las horas prácticas no pueden ser negativas.'
    if errors:
        raise serializers.ValidationError(errors)


# ── Teléfono ─────────────────────────────────────────────────────────────────

_TELEFONO_RE = re.compile(r'^[0-9+\-\s()]{6,20}$')


def validate_telefono(value: str) -> None:
    """Validación laxa: solo forma (dígitos, +, -, espacios, paréntesis).

    No se valida contra un país/formato específico a propósito -- la
    institución recibe estudiantes y docentes con números de distintos
    países/formatos, y una regex estricta terminaría rechazando números
    válidos.
    """
    if value and not _TELEFONO_RE.match(value):
        raise DjangoValidationError(
            'Ingresa un teléfono válido (solo dígitos, espacios, +, - y paréntesis).'
        )


# ── Imágenes ─────────────────────────────────────────────────────────────────

_ALLOWED_FORMATS = {'jpeg', 'png', 'webp'}
_ALLOWED_LABEL   = 'JPG, PNG o WEBP'


def _validate_image_base(image, max_mb: int) -> None:
    """Validación compartida de tamaño y formato real para imágenes."""

    # 1. Tamaño
    # NOTA: full_clean() revalida TODOS los campos en cada save(), incluso
    # los que un PATCH parcial no está tocando. Si el archivo ya guardado
    # fue borrado del disco (o el media root cambió, p.ej. al clonar el
    # repo en otra máquina), acceder a `image.size` dispara un
    # FileNotFoundError/OSError que antes no se capturaba y tumbaba
    # cualquier update posterior a ese registro con un 500 crudo.
    # Si el archivo no está en disco, no hay nada que validar aquí:
    # se deja pasar en vez de bloquear el guardado de campos no
    # relacionados con la imagen.
    try:
        size = image.size
    except (FileNotFoundError, OSError) as exc:
        logger.warning(
            'No se pudo acceder al archivo de imagen "%s" para validar tamaño '
            '(posiblemente borrado del disco): %s', getattr(image, 'name', image), exc,
        )
        return

    if size > max_mb * 1024 * 1024:
        raise DjangoValidationError(f'La imagen no puede superar {max_mb} MB.')

    # 2. Formato real via Pillow (no confiar en extensión ni Content-Type)
    try:
        img = Image.open(image)
        fmt = (img.format or '').lower()
        if fmt not in _ALLOWED_FORMATS:
            raise DjangoValidationError(
                f'Formato no permitido. Solo se aceptan imágenes {_ALLOWED_LABEL}.'
            )
    except DjangoValidationError:
        # Re-lanzar ValidationError tal cual — no silenciar errores de negocio.
        raise
    except UnidentifiedImageError:
        # Pillow no pudo identificar el formato — el archivo no es una imagen.
        raise DjangoValidationError('El archivo no es una imagen válida.')
    except (OSError, IOError) as exc:
        # Archivo corrupto o ilegible.
        logger.warning('Error al abrir imagen para validación: %s', exc)
        raise DjangoValidationError('No se pudo leer el archivo de imagen.')
    finally:
        image.seek(0)  # Resetear cursor para que Django pueda guardar el archivo


def validate_imagen(image) -> None:
    """Validador para fotos de perfil de usuario (máx. 2 MB)."""
    _validate_image_base(image, max_mb=2)


def validate_imagen_5mb(image) -> None:
    """Validador para imágenes de aulas, bloques, equipamiento y docentes (máx. 5 MB)."""
    _validate_image_base(image, max_mb=5)