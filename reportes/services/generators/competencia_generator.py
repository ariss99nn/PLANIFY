# reportes/services/generators/competencia_generator.py
from reportes.services.generators.base_generator import BaseReportGenerator


class CompetenciaReportGenerator(BaseReportGenerator):
    """
    MODIFICACIÓN (Módulo 8 - Competencias): este generador estaba roto y
    nunca había sido probado contra datos reales — fallaba con
    AttributeError en cualquiera de estos casos:
      - `resultados_aprendizaje` no es el related_name real del RAP hacia
        Competencia (es `resultados`, ver ResultadoAprendizaje.competencia).
      - `comp.horas_totales` no existe en el modelo Competencia.
      - Toda competencia TRANSVERSAL tiene `asignatura=None` por diseño
        (son del centro, no de un módulo/programa puntual); acceder a
        `comp.asignatura.modulo...` sin comprobar antes revienta apenas el
        queryset trae una transversal (p.ej. la de inducción, que siempre
        existe).
    Corregido para manejar ambos tipos de competencia y usar los campos
    reales del modelo, incluyendo `Competencia.horas_estimadas` (fuente
    única de verdad para las horas, compartida con
    `planificacion.distribucion_service`).
    """
    titulo_reporte = 'Reporte de Competencias y Resultados de Aprendizaje'
    nombre_hoja    = 'Competencias'

    def _get_queryset(self):
        from competencia.models.competencia_model import Competencia
        qs = Competencia.objects.select_related(
            'asignatura__modulo__version__programa'
        ).prefetch_related('resultados')

        if self.filtros.get('programa_id'):
            qs = qs.filter(
                asignatura__modulo__version__programa_id=self.filtros['programa_id']
            )
        return qs

    def _get_headers(self):
        return [
            'Programa', 'Módulo', 'Asignatura',
            'Código', 'Competencia', 'Tipo',
            'Horas', 'RAPs',
        ]

    def _get_row(self, comp):
        if comp.tipo == comp.TipoCompetencia.TRANSVERSAL:
            programa = modulo = asignatura = 'Transversal (centro)'
        else:
            programa  = comp.asignatura.modulo.version.programa.nombre
            modulo    = comp.asignatura.modulo.nombre
            asignatura = comp.asignatura.nombre

        return [
            programa,
            modulo,
            asignatura,
            comp.codigo,
            comp.nombre,
            comp.get_tipo_display(),
            comp.horas_estimadas,
            comp.resultados.count(),
        ]