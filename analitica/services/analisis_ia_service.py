# analitica/services/analisis_ia_service.py
"""
MODIFICACIÓN (Módulo 6 - Analítica): "Grok" (en realidad Groq/Llama, ya
integrado en el proyecto para el chatbot y para los reportes PDF/Excel de
`reportes.services.ia_narrativa`) nunca se usaba desde Analítica — el
dashboard solo devolvía números crudos. El módulo pide explícitamente que
Analítica genere un análisis escrito automático, muestre evolución y
crecimiento, y detecte tendencias/anomalías/mejoras.

Este servicio NO le pide al LLM que "detecte" nada por su cuenta (el
prompt de `ia_narrativa` ya es estricto: "nunca inventes cifras ni
tendencias que no estén en los datos entregados"). En su lugar, la
detección de tendencias y anomalías se calcula aquí con los números reales
del histórico de snapshots, y esos resultados YA calculados se le pasan al
LLM como contexto para que los redacte en prosa — mismo patrón que ya usa
`reportes` para sus reportes con IA.
"""
from statistics import mean, pstdev


# Métricas donde un valor alto es "malo" (para decidir la dirección del
# indicador de mejora/empeoramiento en el resumen).
_METRICAS_INVERSAS = {
    'deserciones_mes', 'docentes_sobrecargados', 'aulas_mantenimiento',
    'aulas_inactivas', 'planes_pendientes', 'alertas_pendientes',
    'conflictos_horario_mes',
}

_ETIQUETAS = {
    'fichas_activas':        'Fichas activas',
    'fichas_lectiva':        'Fichas en etapa lectiva',
    'fichas_productiva':     'Fichas en etapa productiva',
    'estudiantes_activos':   'Estudiantes activos',
    'deserciones_mes':       'Deserciones del mes',
    'graduados_mes':         'Graduados del mes',
    'reasignaciones_mes':    'Reasignaciones del mes',
    'docentes_activos':      'Docentes activos',
    'docentes_sobrecargados': 'Docentes sobrecargados',
    'aulas_activas':         'Aulas activas',
    'aulas_mantenimiento':   'Aulas en mantenimiento',
    'aulas_inactivas':       'Aulas inactivas',
    'planes_aprobados':      'Planes aprobados',
    'planes_pendientes':     'Planes pendientes',
    'alertas_pendientes':    'Alertas pendientes',
    'conflictos_horario_mes': 'Conflictos de horario del mes',
}


def _calcular_tendencias(snapshots):
    """
    `snapshots` viene ordenado más-reciente-primero (mismo orden que
    `AnaliticaSnapshot.Meta.ordering`). Devuelve, por métrica:
      - valor actual, valor anterior, promedio de la ventana histórica,
        delta % vs anterior, y dos banderas calculadas con los mismos
        datos reales:
          * `posible_anomalia`: se desvía >30% del promedio histórico en
            la dirección MALA (solo aplica a métricas "inversas", donde
            un valor alto es un problema -- deserciones, sobrecarga, etc.)
          * `es_mejora`: MODIFICACIÓN (Módulo 6 - Analítica) -- el módulo
            pide explícitamente "detectar mejoras", no solo anomalías.
            Se desvía >20% del promedio histórico en la dirección BUENA:
            sube en métricas positivas (estudiantes activos, graduados,
            planes aprobados...) o baja en métricas inversas
            (deserciones, sobrecarga...).
    """
    if not snapshots:
        return []

    actual = snapshots[0]
    anteriores = snapshots[1:]

    filas = []
    for campo, etiqueta in _ETIQUETAS.items():
        valor_actual = getattr(actual, campo)
        fila = {'campo': campo, 'etiqueta': etiqueta, 'valor_actual': valor_actual}

        if anteriores:
            valor_previo = getattr(anteriores[0], campo)
            historico = [getattr(s, campo) for s in anteriores]
            promedio = mean(historico)

            fila['valor_previo'] = valor_previo
            fila['delta_vs_previo'] = valor_actual - valor_previo
            fila['promedio_historico'] = round(promedio, 1)

            if len(historico) >= 3:
                desviacion = pstdev(historico) if len(set(historico)) > 1 else 0
                es_inversa = campo in _METRICAS_INVERSAS
                diferencia = valor_actual - promedio

                umbral_anomalia = max(promedio * 0.3, desviacion * 1.5, 1)
                umbral_mejora = max(promedio * 0.2, desviacion * 1.2, 1)

                if es_inversa:
                    fila['posible_anomalia'] = diferencia > umbral_anomalia
                    fila['es_mejora'] = (-diferencia) > umbral_mejora
                else:
                    fila['posible_anomalia'] = False
                    fila['es_mejora'] = diferencia > umbral_mejora

        filas.append(fila)
    return filas


def _construir_resumen_datos(snapshot_actual, tendencias, dias_ventana):
    """Arma el texto plano con los datos REALES que se le pasa al LLM."""
    lineas = [
        f'Snapshot más reciente: {snapshot_actual.fecha.isoformat()}',
        f'Ventana histórica comparada: últimos {dias_ventana} snapshots anteriores.',
        '',
        'MÉTRICAS ACTUALES Y TENDENCIA:',
    ]

    for fila in tendencias:
        linea = f"- {fila['etiqueta']}: {fila['valor_actual']}"
        if 'valor_previo' in fila:
            delta = fila['delta_vs_previo']
            signo = '+' if delta > 0 else ''
            linea += (
                f" (anterior: {fila['valor_previo']}, variación: {signo}{delta}, "
                f"promedio de la ventana: {fila['promedio_historico']})"
            )
        if fila.get('posible_anomalia'):
            linea += ' [POSIBLE ANOMALÍA: se desvía significativamente del promedio histórico]'
        if fila.get('es_mejora'):
            linea += ' [MEJORA NOTABLE respecto al promedio histórico]'
        lineas.append(linea)

    return '\n'.join(lineas)


def generar_analisis_dashboard(dias_ventana=14):
    """
    Genera el análisis narrativo del dashboard de Analítica con datos
    reales del histórico de snapshots. Devuelve None si no hay snapshots
    (nada que analizar).
    """
    from reportes.services.ia_narrativa import generar_analisis_estadistico
    from analitica.models.analitica_snapshot_model import AnaliticaSnapshot

    snapshots = list(AnaliticaSnapshot.objects.order_by('-fecha')[:dias_ventana + 1])
    if not snapshots:
        return None

    tendencias = _calcular_tendencias(snapshots)
    resumen_datos = _construir_resumen_datos(snapshots[0], tendencias, len(snapshots) - 1)

    texto = generar_analisis_estadistico(
        resumen_datos, titulo_reporte='Analítica Institucional',
    )

    return {
        'fecha_snapshot': snapshots[0].fecha,
        'snapshots_analizados': len(snapshots),
        'analisis': texto,
        'anomalias': [
            {'campo': f['campo'], 'etiqueta': f['etiqueta'], 'valor_actual': f['valor_actual']}
            for f in tendencias if f.get('posible_anomalia')
        ],
        'mejoras': [
            {'campo': f['campo'], 'etiqueta': f['etiqueta'], 'valor_actual': f['valor_actual']}
            for f in tendencias if f.get('es_mejora')
        ],
    }
