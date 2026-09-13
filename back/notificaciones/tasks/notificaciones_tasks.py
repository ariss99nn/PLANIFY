# notificaciones/tasks/notificaciones_tasks.py
"""
Motor real de despacho de notificaciones.

ANTES: `notificaciones_signals.py` creaba el registro `Notificacion` con
canal EMAIL/SMS y estado=PENDIENTE, pero ningún proceso lo tomaba de ahí
para enviarlo de verdad. El canal APP se quedaba pendiente para siempre
salvo que el cliente lo consultara.

AHORA: esta tarea toma todas las Notificacion en estado PENDIENTE, las
envía por el canal que corresponda, y actualiza el estado usando los
métodos que el propio modelo ya expone (marcar_enviada / marcar_fallida).

Diseñada para ser invocada:
  - directamente como función Python (uso recomendado en Render, ver
    core/management/commands/procesar_pendientes.py), o
  - vía Celery (`despachar_notificaciones_pendientes.delay()`) si en algún
    momento se agrega un Background Worker + broker.

Es segura de llamar repetidamente (idempotente): solo toca registros en
PENDIENTE, y cada envío fallido queda en FALLIDA con el detalle del error
en vez de reintentar infinitamente en el mismo ciclo.
"""
import logging

from celery import shared_task
from django.conf import settings

logger = logging.getLogger(__name__)

# Cuántos intentos máximos por notificación antes de dejarla de reintentar
# automáticamente (evita loops de reintento infinito sobre un canal roto,
# ej. un SMS provider mal configurado).
MAX_INTENTOS = 5


def _enviar_email(notificacion) -> None:
    from django.core.mail import send_mail

    alerta = notificacion.alerta
    destinatario = notificacion.destinatario

    if not destinatario.email:
        raise ValueError('El destinatario no tiene email configurado.')

    asunto = f'[PLANIFY] {alerta.get_tipo_display()}'
    send_mail(
        subject=asunto,
        message=alerta.descripcion,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[destinatario.email],
        fail_silently=False,
    )


def _enviar_sms(notificacion) -> None:
    """
    Envío de SMS vía Twilio (u otro proveedor configurado en settings).

    Si no hay proveedor configurado, la notificación queda marcada como
    FALLIDA con un mensaje claro en vez de fallar silenciosamente o
    quedarse en PENDIENTE para siempre — así queda visible en el admin
    y se puede resolver configurando las credenciales.
    """
    twilio_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', None)
    twilio_token = getattr(settings, 'TWILIO_AUTH_TOKEN', None)
    twilio_from = getattr(settings, 'TWILIO_FROM_NUMBER', None)

    if not (twilio_sid and twilio_token and twilio_from):
        raise RuntimeError(
            'Canal SMS no configurado: define TWILIO_ACCOUNT_SID, '
            'TWILIO_AUTH_TOKEN y TWILIO_FROM_NUMBER en settings/env para '
            'habilitar el envío real de SMS.'
        )

    telefono = getattr(notificacion.destinatario, 'telefono', None)
    if not telefono:
        raise ValueError('El destinatario no tiene teléfono configurado.')

    from twilio.rest import Client  # import perezoso: opcional si no se usa SMS

    client = Client(twilio_sid, twilio_token)
    client.messages.create(
        body=notificacion.alerta.descripcion,
        from_=twilio_from,
        to=telefono,
    )


_ENVIADORES = {
    'EMAIL': _enviar_email,
    'SMS': _enviar_sms,
}


@shared_task
def despachar_notificaciones_pendientes(limite: int = 200) -> dict:
    """
    Procesa hasta `limite` notificaciones PENDIENTE (canal EMAIL o SMS;
    el canal APP no se envía activamente — el cliente lo obtiene al
    consultar /api/sync/, así que no necesita esta tarea).

    Retorna un resumen {'enviadas': n, 'fallidas': n, 'omitidas': n} útil
    para loguear desde el management command / Cron Job.
    """
    from notificaciones.models.notificaciones_model import Notificacion

    pendientes = (
        Notificacion.objects
        .filter(estado=Notificacion.Estado.PENDIENTE, canal__in=['EMAIL', 'SMS'])
        .select_related('alerta', 'destinatario')
        .order_by('fecha_creacion')[:limite]
    )

    resumen = {'enviadas': 0, 'fallidas': 0, 'omitidas': 0}

    for notif in pendientes:
        if notif.intentos >= MAX_INTENTOS:
            resumen['omitidas'] += 1
            continue

        enviador = _ENVIADORES.get(notif.canal)
        if enviador is None:
            notif.marcar_fallida(f'Canal no soportado: {notif.canal}')
            resumen['fallidas'] += 1
            continue

        try:
            enviador(notif)
            notif.marcar_enviada()
            resumen['enviadas'] += 1
        except Exception as exc:
            logger.warning(
                'Fallo al enviar Notificacion #%s (canal=%s): %s',
                notif.pk, notif.canal, exc,
            )
            notif.marcar_fallida(str(exc))
            resumen['fallidas'] += 1

    if resumen['enviadas'] or resumen['fallidas']:
        logger.info('Despacho de notificaciones: %s', resumen)

    return resumen
