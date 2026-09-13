# ficha/signals/ficha_signals.py
# FIX: import correcto (sin prefijo back.) a nivel de módulo, sin import diferido.
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from ficha.models.ficha_historial_etapa_model import HistorialEtapa


@receiver(pre_save, sender='ficha.Ficha')
def registrar_cambio_etapa(sender, instance, **kwargs):
    """
    Crea un HistorialEtapa cada vez que Ficha.etapa cambia.
    Se captura en pre_save para poder leer el valor anterior desde la BD.
    El trimestre grabado es el del estado ANTERIOR al cambio.
    """
    if not instance.pk:
        return  # Instancia nueva — nada que comparar

    try:
        anterior = sender.objects.get(pk=instance.pk)
    except sender.DoesNotExist:
        return

    # Solo registrar si la ETAPA cambió (cambios de trimestre u otros campos se ignoran)
    if anterior.etapa == instance.etapa:
        return

    HistorialEtapa.objects.create(
        ficha          = instance,
        etapa_anterior = anterior.etapa,
        etapa_nueva    = instance.etapa,
        trimestre      = anterior.trimestre,
        cambiado_por   = getattr(instance, '_cambiado_por', None),
    )


@receiver(post_save, sender='ficha.FichaEstudiante')
def registrar_bloqueo_por_retiro(sender, instance, created, **kwargs):
    """
    Al retirar a un estudiante por deserción o cancelación por rendimiento,
    genera automáticamente su bloqueo temporal (ver EstudianteBloqueo).
    No aplica a retiros por graduación, retiro voluntario o reasignación:
    esos no son faltas del estudiante.
    """
    if instance.activo or not instance.motivo_retiro:
        return

    from ficha.models.ficha_estudiante_model import FichaEstudiante
    from ficha.models.estudiante_bloqueo_model import EstudianteBloqueo

    motivos_bloqueables = {
        FichaEstudiante.MotivoRetiro.DESERCION,
        FichaEstudiante.MotivoRetiro.CANCELADO,
    }
    if instance.motivo_retiro not in motivos_bloqueables:
        return

    ya_existe = EstudianteBloqueo.objects.filter(origen=instance).exists()
    if ya_existe:
        return

    EstudianteBloqueo.objects.create(
        estudiante=instance.estudiante,
        origen=instance,
        motivo=instance.motivo_retiro,
    )