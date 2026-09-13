# ficha/tasks/ficha_task.py
"""
MODIFICACIÓN (Módulo 1 - Fichas): antes de esto, `ficha` era la única app
del proyecto sin ninguna tarea programada — el avance de trimestre
(`Ficha.avanzar_trimestre()`) y la transición de etapa Lectiva → Productiva
(`FichaEtapaUpdateSerializer`) existían y estaban bien validados, pero
requerían que un coordinador los disparara a mano en cada ficha, una por
una. El módulo pide explícitamente que ambos ocurran "sin intervención
manual, conforme avance el tiempo".

Se implementa como función de negocio simple, sin Celery: el proyecto no
usa Celery Beat/workers en producción (ver `core/views/cron_view.py` —
"Reemplaza los Cron Jobs / Workers de pago de Render"), así que un
`@shared_task` aquí no aportaba nada real; el endpoint de cron ya llama
esta función de forma síncrona vía `call_command` -> el management
command de abajo. Sigue el mismo patrón ya establecido en
docentes/planificacion/reportes/chatbot/analitica/aulas: función aquí +
management command que la invoca + registro en `core/views/cron_view.py`.
"""
import logging

logger = logging.getLogger(__name__)


def avanzar_fichas_automaticamente():
    """
    Recorre las fichas ACTIVAS en etapa LECTIVA cuyo trimestre actual ya
    debería haber terminado (según `calendario_trimestres`, el mismo
    calendario que ya se le muestra al usuario en el detalle de la
    ficha) y:

      - Si todavía quedan trimestres lectivos por delante
        (`trimestres_restantes > 0`), avanza al siguiente trimestre
        (`Ficha.avanzar_trimestre()`).
      - Si el trimestre que terminó era el último de la etapa lectiva
        (`trimestres_restantes == 0`), transiciona la ficha a etapa
        Productiva — la misma regla que ya valida
        `FichaEtapaUpdateSerializer` para el cambio manual, aplicada aquí
        automáticamente.

    Se ejecuta sin `usuario` (cambio de sistema): `HistorialEtapa` sigue
    quedando registrado igual, vía la señal `pre_save` existente
    (`ficha_signals.registrar_cambio_etapa`), con `cambiado_por=None`.

    Idempotente: una ficha cuyo trimestre actual todavía no termina, o
    que ya está en Productiva/Cerrada/Inactiva, simplemente se salta —
    correr esta tarea varias veces en el mismo día no tiene efecto
    adicional.
    """
    from datetime import date
    from django.core.exceptions import ValidationError
    from ficha.models.ficha_model import Ficha
    from ficha.services.ficha_calculo_service import calendario_trimestres

    hoy = date.today()
    fichas = (
        Ficha.objects
        .filter(estado=Ficha.Estado.ACTIVA, etapa=Ficha.Etapa.LECTIVA)
        .select_related('version__programa')
    )

    avanzadas = 0
    transicionadas = 0
    errores = 0

    for ficha in fichas:
        try:
            programa = ficha.version.programa
            calendario = calendario_trimestres(
                ficha.fecha_inicio, programa, ficha.cadena_formacion,
            )
            actual = next(
                (c for c in calendario if c['trimestre'] == ficha.trimestre),
                None,
            )
            if actual is None:
                # Dato inconsistente (p.ej. trimestre fuera del rango del
                # programa actual) — se deja para revisión manual, no se
                # fuerza nada automáticamente.
                continue

            fecha_fin_actual = date.fromisoformat(actual['fecha_fin'])
            if hoy <= fecha_fin_actual:
                continue  # el trimestre actual todavía no termina

            if ficha.trimestres_restantes and ficha.trimestres_restantes > 0:
                ficha.avanzar_trimestre()  # usuario=None -> cambio de sistema
                avanzadas += 1
            else:
                ficha._cambiado_por = None
                ficha.etapa = Ficha.Etapa.PRODUCTIVA
                ficha.save()
                transicionadas += 1
        except ValidationError as exc:
            logger.warning(
                'No se pudo avanzar automáticamente la ficha %s: %s',
                ficha.codigo_ficha, exc,
            )
            errores += 1

    logger.info(
        'Avance automático de fichas — avanzadas: %d, transicionadas a '
        'productiva: %d, errores: %d',
        avanzadas, transicionadas, errores,
    )
    return {
        'avanzadas': avanzadas,
        'transicionadas': transicionadas,
        'errores': errores,
    }
