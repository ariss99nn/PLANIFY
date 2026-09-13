# reportes/signals/novedad_signals.py
"""
Puente Novedad → Alerta.

Antes de esto, `Novedad` (generada por las tareas de detección de
docentes/aulas/planificacion) vivía en un silo: solo se veía entrando
manualmente a /api/novedades/, sin push, sin WebSocket, sin llegar al
destinatario real. Esta señal asegura que TODA Novedad, sin importar el
módulo que la originó, también se propague por el pipeline ya probado
de Alerta → Notificacion → WebSocket:

  - Gestión (coordinador/administrativo) siempre recibe la alerta.
  - Cuando la entidad afectada resuelve a un usuario concreto (el
    docente sobrecargado, el jefe de grupo de la ficha sin plan...)
    ese usuario también la recibe directamente.

`clave_dedup` reutiliza el mismo formato que las reglas en tiempo real
de alertas/signals/reglas_docentes.py y reglas_aulas.py, así que si el
mismo problema ya fue notificado por el camino rápido (signal directo),
esta señal no lo duplica.
"""
import logging
from django.db.models.signals import post_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)

# Novedad.tipo -> (Alerta.TipoAlerta, prefijo de clave_dedup)
_MAPEO_TIPO = {
    'FICHA_SIN_PLAN':       ('FICHA_SIN_PLAN', 'ficha-sin-plan'),
    'DOCENTE_SOBRECARGADO': ('DOCENTE_SOBRECARGADO', 'docente-sobrecarga'),
    'AULA_CONFLICTO':       ('AULA_MANTENIMIENTO', 'aula-mant'),
    'PLAN_SIN_DOCENTE':     ('PLAN_SIN_DOCENTE', 'plan-sin-docente'),
    'FICHA_SIN_HORARIO':    ('FICHA_SIN_HORARIO', 'ficha-sin-horario'),
    'AVANCE_BAJO':          ('OTRA', 'avance-bajo'),
    'ESTUDIANTE_EN_RIESGO': ('OTRA', 'estudiante-riesgo'),
    'OTRA':                 ('OTRA', 'novedad-otra'),
}


def _resolver_destinatario_directo(novedad):
    """
    Intenta resolver el usuario directamente afectado por la novedad,
    además de gestión. Devuelve None si no aplica o no se puede resolver
    (nunca falla — una novedad sin destinatario directo simplemente solo
    llega a gestión, que es el comportamiento previo).
    """
    if novedad.entidad_afectada is None:
        return None
    try:
        modelo = novedad.content_type.model
        entidad = novedad.entidad_afectada

        if modelo == 'docente':
            return entidad.user
        if modelo == 'itemplan':
            return entidad.docente.user if entidad.docente_id else None
        if modelo == 'ficha':
            return entidad.jefe_grupo.user if entidad.jefe_grupo_id else None
    except Exception as exc:  # noqa: BLE001 — nunca debe romper la creación de la Novedad
        logger.warning("No se pudo resolver destinatario directo de Novedad %s: %s", novedad.pk, exc)
    return None


@receiver(post_save, sender='reportes.Novedad')
def emitir_alerta_desde_novedad(sender, instance, created, **kwargs):
    # MODIFICACIÓN: `alertas.services.alerta_engine` (emitir_alerta /
    # emitir_alerta_gestores) no existe en el repo -- probablemente un
    # rediseño que quedó a medias. Sin este try/except, CUALQUIER
    # creación de Novedad en toda la app (docentes_task, aulas_task,
    # planificacion_task, y ahora también la asignación de permisos
    # temporales) tumbaba con ModuleNotFoundError, silenciosamente hasta
    # que algo intentaba crear una Novedad. Mismo principio que ya
    # declara este archivo para _resolver_destinatario_directo: "nunca
    # debe romper la creación de la Novedad".
    try:
        if created:
            _crear_alertas_desde_novedad_nueva(instance)
        elif instance.atendida:
            _resolver_alertas_de_novedad_atendida(instance)
    except Exception:
        logger.exception(
            'No se pudo propagar la Novedad %s al pipeline de alertas.',
            instance.pk,
        )


def _crear_alertas_desde_novedad_nueva(instance):
    from alertas.services.alerta_engine import emitir_alerta, emitir_alerta_gestores

    tipo_alerta, prefijo = _MAPEO_TIPO.get(instance.tipo, ('OTRA', 'novedad'))
    clave = f'{prefijo}-{instance.object_id}' if instance.object_id else f'{prefijo}-{instance.pk}'

    emitir_alerta_gestores(
        tipo=tipo_alerta,
        descripcion=instance.descripcion,
        modulo_origen='reportes.novedades',
        prioridad=instance.prioridad,  # 1/2/3 coincide 1:1 con Alerta.PrioridadAlerta
        clave_dedup=clave,
    )

    destinatario_directo = _resolver_destinatario_directo(instance)
    if destinatario_directo is not None:
        emitir_alerta(
            tipo=tipo_alerta,
            descripcion=instance.descripcion,
            destinatarios=[destinatario_directo],
            modulo_origen='reportes.novedades',
            prioridad=instance.prioridad,
            clave_dedup=clave,
        )


def _resolver_alertas_de_novedad_atendida(instance):
    """
    Cuando una Novedad se marca atendida (el problema se resolvió o
    alguien de gestión ya lo gestionó), las alertas activas que nacieron
    de ella dejan de tener sentido en la bandeja: se marcan LEIDA
    automáticamente en vez de quedar "pendientes" para siempre.
    """
    from alertas.models.alerta_model import Alerta

    _, prefijo = _MAPEO_TIPO.get(instance.tipo, ('OTRA', 'novedad'))
    clave = f'{prefijo}-{instance.object_id}' if instance.object_id else f'{prefijo}-{instance.pk}'

    activas = Alerta.objects.filter(
        clave_dedup=clave,
        estado__in=('PENDIENTE', 'ENVIADA'),
    )
    for alerta in activas:
        alerta.marcar_leida()
