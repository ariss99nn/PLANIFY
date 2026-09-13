# analitica/services/analisis_filtrado_service.py
"""
MODIFICACIÓN (Módulo 6 - Analítica): el módulo pide explícitamente poder
analizar "por ficha", "por docente" y "por ambientes" (aulas) además de
"por programa" y "por fechas". Los snapshots (`AnaliticaSnapshot` /
`SnapshotPrograma`) solo agregan datos a nivel de programa -- no existe
(ni conviene crear) un snapshot histórico por cada ficha/docente/aula
individual, así que este análisis es EN VIVO: se calcula directo de los
datos actuales, no de un histórico pre-agregado. El filtro por fechas ya
se resolvió en `SnapshotListView` (`?fecha_desde=&fecha_hasta=`), que sí
tiene sentido sobre datos históricos agregados.
"""
from django.core.exceptions import ValidationError as DjangoValidationError


def analizar_ficha(ficha_id):
    from django.db.models import Count, Q
    from ficha.models.ficha_model import Ficha
    from ficha.models.ficha_estudiante_model import FichaEstudiante
    from planificacion.models.plan_trimestral_model import PlanTrimestral
    from planificacion.models.item_plan_model import ItemPlan
    from bhorario.models.bloque_horario_model import BloqueHorario
    from alertas.models.alerta_model import Alerta

    try:
        ficha = Ficha.objects.select_related('version__programa').get(pk=ficha_id)
    except Ficha.DoesNotExist:
        return None

    estudiantes_qs = FichaEstudiante.objects.filter(ficha=ficha)
    plan_actual = (
        PlanTrimestral.objects
        .filter(ficha=ficha, trimestre=ficha.trimestre)
        .first()
    )
    avance_pct = None
    if plan_actual:
        stats = ItemPlan.objects.filter(plan=plan_actual).aggregate(
            total=Count('id'),
            completados=Count('id', filter=Q(completado=True)),
        )
        avance_pct = round((stats['completados'] / stats['total']) * 100, 1) if stats['total'] else 0

    bloques = BloqueHorario.objects.filter(ficha=ficha)

    return {
        'tipo': 'ficha',
        'id': ficha.id,
        'nombre': str(ficha),
        'programa': ficha.version.programa.nombre,
        'etapa': ficha.etapa,
        'trimestre': ficha.trimestre,
        'jornada': ficha.jornada,
        'estado': ficha.estado,
        'estudiantes_activos': estudiantes_qs.filter(activo=True).count(),
        'estudiantes_desertados': estudiantes_qs.filter(
            activo=False, motivo_retiro=FichaEstudiante.MotivoRetiro.DESERCION,
        ).count(),
        'estudiantes_graduados': estudiantes_qs.filter(
            activo=False, motivo_retiro=FichaEstudiante.MotivoRetiro.GRADUADO,
        ).count(),
        'plan_trimestral_estado': plan_actual.estado if plan_actual else None,
        'avance_curricular_pct': avance_pct,
        'bloques_horario': bloques.count(),
        'alertas_pendientes': Alerta.objects.filter(
            estado=Alerta.EstadoAlerta.PENDIENTE,
            bloque_origen__ficha=ficha,
        ).count(),
    }


def analizar_docente(docente_id):
    from docentes.models.docente_model import Docente
    from bhorario.models.bloque_horario_model import BloqueHorario

    try:
        docente = Docente.objects.select_related('user').get(pk=docente_id)
    except Docente.DoesNotExist:
        return None

    bloques = BloqueHorario.objects.filter(docente=docente)
    fichas_distintas = bloques.values_list('ficha_id', flat=True).distinct().count()

    return {
        'tipo': 'docente',
        'id': docente.id,
        'nombre': docente.nombre_completo,
        'especialidad': docente.especialidad,
        'estado': docente.estado,
        'horas_asignadas_semana': docente.horas_asignadas_semana,
        'horas_max_efectivas': docente.horas_max_efectivas,
        'esta_sobrecargado': docente.esta_sobrecargado,
        'bloques_horario': bloques.count(),
        'fichas_atendidas': fichas_distintas,
    }


def analizar_aula(aula_id):
    from aulas.models.aula_model import Aula
    from bhorario.models.bloque_horario_model import BloqueHorario

    try:
        aula = Aula.objects.select_related('bloque').get(pk=aula_id)
    except Aula.DoesNotExist:
        return None

    bloques = BloqueHorario.objects.filter(aula=aula, es_recurrente=True)
    minutos_ocupados = sum(
        (b.hora_fin.hour * 60 + b.hora_fin.minute) - (b.hora_inicio.hour * 60 + b.hora_inicio.minute)
        for b in bloques.only('hora_inicio', 'hora_fin')
    )
    # Referencia: jornada institucional típica de 6am-10pm, 6 días = 96h/semana.
    horas_disponibles_semana = 96
    horas_ocupadas = round(minutos_ocupados / 60, 1)

    return {
        'tipo': 'aula',
        'id': aula.id,
        'nombre': aula.codigo_aula,
        'bloque': aula.bloque.nombre,
        'tipo_aula': aula.tipo_aula,
        'estado': aula.estado,
        'capacidad': aula.capacidad,
        'bloques_horario': bloques.count(),
        'horas_ocupadas_semana': horas_ocupadas,
        'ocupacion_pct': round((horas_ocupadas / horas_disponibles_semana) * 100, 1),
    }
