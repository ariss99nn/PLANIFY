# reportes/services/generators/analitica_generator.py
"""
Generador de reportes de Analítica.

A diferencia de los demás generadores (Ficha, Docente, Aula...), este NO
hereda de BaseReportGenerator porque no trabaja sobre un queryset plano de
"un tipo de objeto -> una fila". Trabaja sobre series históricas de
AnaliticaSnapshot + SnapshotPrograma, y produce:

  1. Gráficas reales (matplotlib) a partir de esos datos.
  2. Un análisis estadístico redactado por IA (reportes.services.ia_narrativa),
     que recibe ÚNICAMENTE números ya calculados aquí — la IA no toca la BD.
  3. Un PDF con el análisis + las gráficas + tablas de respaldo.
  4. Un Excel con los datos crudos (para que el usuario pueda auditar/reusar
     los números detrás de cada gráfica y del análisis).

Sigue el mismo contrato duck-typed que usa reportes.tasks.generar_reporte:
    generador = AnaliticaReportGenerator(filtros)
    pdf_bytes = generador.generar_pdf()
    excel_bytes = generador.generar_excel()
"""
import io
from datetime import timedelta


class AnaliticaReportGenerator:

    titulo_reporte = 'Reporte de Analítica'

    GRAFICAS_DISPONIBLES = ('tendencia', 'programas', 'docentes', 'aulas_planes')
    GRAFICAS_LABELS = {
        'tendencia': 'Tendencia histórica (fichas, estudiantes, deserciones)',
        'programas': 'Comparativo por programa',
        'docentes': 'Docentes (activos vs. sobrecargados)',
        'aulas_planes': 'Aulas y Planes/Alertas',
    }

    def __init__(self, filtros: dict):
        self.filtros = filtros or {}

        graficas = self.filtros.get('graficas') or list(self.GRAFICAS_DISPONIBLES)
        graficas = [g for g in graficas if g in self.GRAFICAS_DISPONIBLES]
        self.graficas = graficas or list(self.GRAFICAS_DISPONIBLES)

        try:
            dias = int(self.filtros.get('dias_historial', 90))
        except (TypeError, ValueError):
            dias = 90
        self.dias_historial = max(7, min(dias, 365))

        self.programa_id = self.filtros.get('programa') or None

        self._snapshots = None
        self._stats = None
        self._narrativa = None
        self._imagenes = None

    # ------------------------------------------------------------------
    # Carga de datos reales
    # ------------------------------------------------------------------
    def _cargar_snapshots(self):
        if self._snapshots is not None:
            return self._snapshots

        from analitica.models.analitica_snapshot_model import AnaliticaSnapshot
        from django.utils import timezone

        desde = timezone.now().date() - timedelta(days=self.dias_historial)
        qs = (
            AnaliticaSnapshot.objects
            .filter(fecha__gte=desde)
            .order_by('fecha')
            .prefetch_related('programas__programa')
        )
        self._snapshots = list(qs)
        return self._snapshots

    # ------------------------------------------------------------------
    # Estadísticas (números reales — la IA solo redacta esto, no lo calcula)
    # ------------------------------------------------------------------
    def _calcular_estadisticas(self) -> dict:
        if self._stats is not None:
            return self._stats

        snaps = self._cargar_snapshots()
        stats = {'total_snapshots': len(snaps), 'rango_dias': self.dias_historial, 'programas': []}

        if not snaps:
            self._stats = stats
            return stats

        primero, ultimo = snaps[0], snaps[-1]

        def pct_cambio(inicial, final):
            if not inicial:
                return None
            return round(((final - inicial) / inicial) * 100, 1)

        stats.update({
            'fecha_primero': primero.fecha.isoformat(),
            'fecha_ultimo': ultimo.fecha.isoformat(),
            'fichas_activas': ultimo.fichas_activas,
            'fichas_lectiva': ultimo.fichas_lectiva,
            'fichas_productiva': ultimo.fichas_productiva,
            'estudiantes_activos': ultimo.estudiantes_activos,
            'deserciones_mes': ultimo.deserciones_mes,
            'graduados_mes': ultimo.graduados_mes,
            'reasignaciones_mes': ultimo.reasignaciones_mes,
            'docentes_activos': ultimo.docentes_activos,
            'docentes_sobrecargados': ultimo.docentes_sobrecargados,
            'aulas_activas': ultimo.aulas_activas,
            'aulas_mantenimiento': ultimo.aulas_mantenimiento,
            'aulas_inactivas': ultimo.aulas_inactivas,
            'planes_aprobados': ultimo.planes_aprobados,
            'planes_pendientes': ultimo.planes_pendientes,
            'alertas_pendientes': ultimo.alertas_pendientes,
            'conflictos_horario_mes': ultimo.conflictos_horario_mes,
        })

        stats['tasa_desercion_pct'] = (
            round((ultimo.deserciones_mes / ultimo.estudiantes_activos) * 100, 2)
            if ultimo.estudiantes_activos else None
        )
        stats['tasa_sobrecarga_docentes_pct'] = (
            round((ultimo.docentes_sobrecargados / ultimo.docentes_activos) * 100, 2)
            if ultimo.docentes_activos else None
        )

        if len(snaps) >= 2:
            stats['crecimiento_estudiantes_pct'] = pct_cambio(primero.estudiantes_activos, ultimo.estudiantes_activos)
            stats['crecimiento_fichas_pct'] = pct_cambio(primero.fichas_activas, ultimo.fichas_activas)
            stats['variacion_docentes_sobrecargados'] = ultimo.docentes_sobrecargados - primero.docentes_sobrecargados
            stats['variacion_alertas_pendientes'] = ultimo.alertas_pendientes - primero.alertas_pendientes
            stats['variacion_conflictos_horario'] = ultimo.conflictos_horario_mes - primero.conflictos_horario_mes
        else:
            stats['crecimiento_estudiantes_pct'] = None
            stats['crecimiento_fichas_pct'] = None
            stats['variacion_docentes_sobrecargados'] = None
            stats['variacion_alertas_pendientes'] = None
            stats['variacion_conflictos_horario'] = None

        programas_stats = []
        for sp in ultimo.programas.all():
            if self.programa_id and str(sp.programa_id) != str(self.programa_id):
                continue
            programas_stats.append({
                'programa': sp.programa.nombre if sp.programa_id else 'Sin programa',
                'fichas_activas': sp.fichas_activas,
                'estudiantes_activos': sp.estudiantes_activos,
                'deserciones_mes': sp.deserciones_mes,
                'graduados_mes': sp.graduados_mes,
                'avance_curricular_pct': float(sp.avance_curricular_pct or 0),
                'avance_horas_pct': float(sp.avance_horas_pct or 0),
            })
        stats['programas'] = sorted(
            programas_stats, key=lambda p: p['estudiantes_activos'], reverse=True
        )

        self._stats = stats
        return stats

    def _resumen_texto_para_ia(self) -> str:
        """Convierte las estadísticas ya calculadas en texto plano para el prompt."""
        s = self._calcular_estadisticas()
        if not s['total_snapshots']:
            return 'No hay snapshots de analítica disponibles en el rango solicitado.'

        lineas = [
            f"Periodo analizado: {s['fecha_primero']} a {s['fecha_ultimo']} "
            f"({s['total_snapshots']} snapshot(s) diarios, rango solicitado {s['rango_dias']} días).",
            f"Fichas activas: {s['fichas_activas']} (lectiva: {s['fichas_lectiva']}, "
            f"productiva: {s['fichas_productiva']}).",
            f"Estudiantes activos: {s['estudiantes_activos']}.",
            f"Deserciones del mes: {s['deserciones_mes']}"
            + (f" (tasa de deserción: {s['tasa_desercion_pct']}% sobre estudiantes activos)."
               if s['tasa_desercion_pct'] is not None else "."),
            f"Graduados del mes: {s['graduados_mes']}. Reasignaciones del mes: {s['reasignaciones_mes']}.",
            f"Docentes activos: {s['docentes_activos']}, de los cuales "
            f"{s['docentes_sobrecargados']} están sobrecargados"
            + (f" ({s['tasa_sobrecarga_docentes_pct']}%)."
               if s['tasa_sobrecarga_docentes_pct'] is not None else "."),
            f"Aulas: {s['aulas_activas']} activas, {s['aulas_mantenimiento']} en mantenimiento, "
            f"{s['aulas_inactivas']} inactivas.",
            f"Planes de formación: {s['planes_aprobados']} aprobados, {s['planes_pendientes']} pendientes.",
            f"Alertas pendientes: {s['alertas_pendientes']}. Conflictos de horario del mes: "
            f"{s['conflictos_horario_mes']}.",
        ]

        if s['crecimiento_estudiantes_pct'] is not None:
            lineas.append(
                f"Variación de estudiantes activos en el periodo: {s['crecimiento_estudiantes_pct']}%. "
                f"Variación de fichas activas: {s['crecimiento_fichas_pct']}%. "
                f"Cambio en docentes sobrecargados: {s['variacion_docentes_sobrecargados']:+d}. "
                f"Cambio en alertas pendientes: {s['variacion_alertas_pendientes']:+d}. "
                f"Cambio en conflictos de horario: {s['variacion_conflictos_horario']:+d}."
            )
        else:
            lineas.append(
                'Solo hay un snapshot en el periodo: no es posible calcular tendencia/variación, '
                'únicamente el estado actual.'
            )

        if s['programas']:
            lineas.append('Detalle por programa (snapshot más reciente):')
            for p in s['programas']:
                lineas.append(
                    f"  - {p['programa']}: {p['estudiantes_activos']} estudiantes activos, "
                    f"{p['fichas_activas']} fichas activas, {p['deserciones_mes']} deserciones del mes, "
                    f"avance curricular {p['avance_curricular_pct']}%, avance de horas "
                    f"{p['avance_horas_pct']}%."
                )

        return '\n'.join(lineas)

    def _generar_narrativa_ia(self) -> str:
        if self._narrativa is not None:
            return self._narrativa
        from reportes.services.ia_narrativa import generar_analisis_estadistico
        self._narrativa = generar_analisis_estadistico(
            self._resumen_texto_para_ia(), titulo_reporte=self.titulo_reporte,
        )
        return self._narrativa

    # ------------------------------------------------------------------
    # Gráficas (matplotlib -> PNG bytes)
    # ------------------------------------------------------------------
    def _generar_imagenes(self) -> dict:
        """Retorna {clave_grafica: bytes_png} solo para las gráficas solicitadas
        y que tengan datos suficientes para dibujarse."""
        if self._imagenes is not None:
            return self._imagenes

        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt

        snaps = self._cargar_snapshots()
        stats = self._calcular_estadisticas()
        imagenes = {}

        def fig_a_bytes(fig):
            buf = io.BytesIO()
            fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
            plt.close(fig)
            buf.seek(0)
            return buf.getvalue()

        # ---- 1. Tendencia histórica ----
        if 'tendencia' in self.graficas and len(snaps) >= 2:
            fechas = [s.fecha for s in snaps]
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.5))

            ax1.plot(fechas, [s.fichas_activas for s in snaps], marker='o', label='Fichas activas', color='#2563eb')
            ax1.plot(fechas, [s.estudiantes_activos for s in snaps], marker='o', label='Estudiantes activos', color='#16a34a')
            ax1.set_title('Fichas y estudiantes activos')
            ax1.legend(fontsize=8)
            ax1.tick_params(axis='x', rotation=45, labelsize=7)

            ax2.plot(fechas, [s.deserciones_mes for s in snaps], marker='o', label='Deserciones', color='#dc2626')
            ax2.plot(fechas, [s.graduados_mes for s in snaps], marker='o', label='Graduados', color='#7c3aed')
            ax2.set_title('Deserciones y graduados (mensual)')
            ax2.legend(fontsize=8)
            ax2.tick_params(axis='x', rotation=45, labelsize=7)

            fig.tight_layout()
            imagenes['tendencia'] = fig_a_bytes(fig)

        # ---- 2. Comparativo por programa ----
        if 'programas' in self.graficas and stats['programas']:
            progs = stats['programas'][:15]  # límite razonable para legibilidad
            nombres = [p['programa'] for p in progs]
            avance = [p['avance_horas_pct'] for p in progs]

            fig, ax = plt.subplots(figsize=(10, max(2.5, 0.4 * len(progs))))
            barras = ax.barh(nombres, avance, color='#2563eb')
            ax.set_xlabel('% avance de horas ejecutadas')
            ax.set_title('Avance de horas por programa (snapshot más reciente)')
            ax.invert_yaxis()
            ax.bar_label(barras, fmt='%.1f%%', fontsize=7, padding=3)
            fig.tight_layout()
            imagenes['programas'] = fig_a_bytes(fig)

        # ---- 3. Docentes ----
        if 'docentes' in self.graficas and snaps:
            fechas = [s.fecha for s in snaps]
            fig, ax = plt.subplots(figsize=(10, 3.5))
            ax.plot(fechas, [s.docentes_activos for s in snaps], marker='o', label='Docentes activos', color='#2563eb')
            ax.plot(fechas, [s.docentes_sobrecargados for s in snaps], marker='o', label='Docentes sobrecargados', color='#dc2626')
            ax.set_title('Docentes activos vs. sobrecargados')
            ax.legend(fontsize=8)
            ax.tick_params(axis='x', rotation=45, labelsize=7)
            fig.tight_layout()
            imagenes['docentes'] = fig_a_bytes(fig)

        # ---- 4. Aulas + Planes/Alertas ----
        if 'aulas_planes' in self.graficas and stats['total_snapshots']:
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.5))

            ax1.bar(
                ['Activas', 'Mantenimiento', 'Inactivas'],
                [stats['aulas_activas'], stats['aulas_mantenimiento'], stats['aulas_inactivas']],
                color=['#16a34a', '#f59e0b', '#dc2626'],
            )
            ax1.set_title('Estado de aulas')

            ax2.bar(
                ['Planes\naprobados', 'Planes\npendientes', 'Alertas\npendientes', 'Conflictos\nhorario (mes)'],
                [stats['planes_aprobados'], stats['planes_pendientes'],
                 stats['alertas_pendientes'], stats['conflictos_horario_mes']],
                color=['#16a34a', '#f59e0b', '#dc2626', '#dc2626'],
            )
            ax2.set_title('Planes y alertas')
            ax2.tick_params(axis='x', labelsize=7)

            fig.tight_layout()
            imagenes['aulas_planes'] = fig_a_bytes(fig)

        self._imagenes = imagenes
        return imagenes

    # ------------------------------------------------------------------
    # PDF
    # ------------------------------------------------------------------
    def generar_pdf(self) -> bytes:
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import (
                SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image,
            )
            from reportlab.lib import colors
            from reportlab.lib.units import inch
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        except ImportError:
            raise RuntimeError('Instala reportlab: pip install reportlab')

        stats = self._calcular_estadisticas()
        narrativa = self._generar_narrativa_ia()
        imagenes = self._generar_imagenes()

        styles = getSampleStyleSheet()
        style_h2 = ParagraphStyle('H2Analitica', parent=styles['Heading2'], spaceBefore=14, spaceAfter=6)
        style_body = ParagraphStyle('BodyAnalitica', parent=styles['BodyText'], spaceAfter=8, leading=14)

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=letter,
            topMargin=0.6 * inch, bottomMargin=0.6 * inch,
            leftMargin=0.6 * inch, rightMargin=0.6 * inch,
        )
        elementos = [
            Paragraph(self.titulo_reporte, styles['Title']),
            Paragraph(
                f"Periodo: {stats.get('fecha_primero', '—')} a {stats.get('fecha_ultimo', '—')}"
                f" · {stats['total_snapshots']} snapshot(s) · Generado con análisis IA",
                styles['Normal'],
            ),
            Spacer(1, 0.2 * inch),
        ]

        if not stats['total_snapshots']:
            elementos.append(Paragraph(
                'No hay datos de analítica disponibles en el rango solicitado.', style_body,
            ))
            doc.build(elementos)
            return buffer.getvalue()

        # ---- Narrativa IA, dividida por secciones conocidas ----
        secciones = ('RESUMEN EJECUTIVO', 'ANÁLISIS POR ÁREA', 'TENDENCIAS IDENTIFICADAS', 'RECOMENDACIONES')
        bloque_actual = None
        contenido = {}
        for linea in narrativa.splitlines():
            titulo = linea.strip().upper()
            if titulo in secciones:
                bloque_actual = titulo
                contenido[bloque_actual] = []
                continue
            if bloque_actual:
                contenido[bloque_actual].append(linea)

        if contenido:
            for sec in secciones:
                if sec not in contenido:
                    continue
                elementos.append(Paragraph(sec.title(), style_h2))
                for parrafo in '\n'.join(contenido[sec]).split('\n\n'):
                    parrafo = parrafo.strip()
                    if parrafo:
                        elementos.append(Paragraph(parrafo.replace('\n', '<br/>'), style_body))
        else:
            # el LLM no siguió el formato esperado (o fue el mensaje de fallback): igual se muestra
            elementos.append(Paragraph('Análisis', style_h2))
            elementos.append(Paragraph(narrativa.replace('\n', '<br/>'), style_body))

        # ---- Gráficas ----
        etiquetas_graficas = {
            'tendencia': 'Tendencia histórica',
            'programas': 'Comparativo por programa',
            'docentes': 'Docentes',
            'aulas_planes': 'Aulas, planes y alertas',
        }
        for clave in self.graficas:
            png = imagenes.get(clave)
            if not png:
                continue
            elementos.append(Paragraph(etiquetas_graficas.get(clave, clave), style_h2))
            img_buffer = io.BytesIO(png)
            elementos.append(Image(img_buffer, width=6.8 * inch, height=6.8 * inch * 0.35))
            elementos.append(Spacer(1, 0.15 * inch))

        # ---- Tabla resumen ----
        elementos.append(Paragraph('Resumen de indicadores (último snapshot)', style_h2))
        filas = [
            ['Indicador', 'Valor'],
            ['Fichas activas', stats['fichas_activas']],
            ['Estudiantes activos', stats['estudiantes_activos']],
            ['Deserciones del mes', stats['deserciones_mes']],
            ['Tasa de deserción', f"{stats['tasa_desercion_pct']}%" if stats['tasa_desercion_pct'] is not None else '—'],
            ['Graduados del mes', stats['graduados_mes']],
            ['Docentes activos', stats['docentes_activos']],
            ['Docentes sobrecargados', stats['docentes_sobrecargados']],
            ['Aulas activas / mantenimiento / inactivas',
             f"{stats['aulas_activas']} / {stats['aulas_mantenimiento']} / {stats['aulas_inactivas']}"],
            ['Planes aprobados / pendientes',
             f"{stats['planes_aprobados']} / {stats['planes_pendientes']}"],
            ['Alertas pendientes', stats['alertas_pendientes']],
            ['Conflictos de horario (mes)', stats['conflictos_horario_mes']],
        ]
        tabla = Table(filas, colWidths=[3.5 * inch, 3.3 * inch])
        tabla.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
        ]))
        elementos.append(tabla)

        doc.build(elementos)
        return buffer.getvalue()

    # ------------------------------------------------------------------
    # Excel
    # ------------------------------------------------------------------
    def generar_excel(self) -> bytes:
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill
        except ImportError:
            raise RuntimeError('Instala openpyxl: pip install openpyxl')

        stats = self._calcular_estadisticas()
        narrativa = self._generar_narrativa_ia()
        snaps = self._cargar_snapshots()

        header_fill = PatternFill(start_color='808080', end_color='808080', fill_type='solid')
        header_font = Font(color='FFFFFF', bold=True)

        wb = openpyxl.Workbook()

        # ---- Hoja Resumen ----
        ws = wb.active
        ws.title = 'Resumen'
        ws.append(['Indicador', 'Valor'])
        for c in ws[1]:
            c.fill, c.font = header_fill, header_font
        resumen_filas = [
            ('Periodo', f"{stats.get('fecha_primero', '—')} a {stats.get('fecha_ultimo', '—')}"),
            ('Snapshots en el periodo', stats['total_snapshots']),
            ('Fichas activas', stats.get('fichas_activas')),
            ('Estudiantes activos', stats.get('estudiantes_activos')),
            ('Deserciones del mes', stats.get('deserciones_mes')),
            ('Tasa de deserción (%)', stats.get('tasa_desercion_pct')),
            ('Graduados del mes', stats.get('graduados_mes')),
            ('Docentes activos', stats.get('docentes_activos')),
            ('Docentes sobrecargados', stats.get('docentes_sobrecargados')),
            ('Tasa de sobrecarga docente (%)', stats.get('tasa_sobrecarga_docentes_pct')),
            ('Aulas activas', stats.get('aulas_activas')),
            ('Aulas en mantenimiento', stats.get('aulas_mantenimiento')),
            ('Aulas inactivas', stats.get('aulas_inactivas')),
            ('Planes aprobados', stats.get('planes_aprobados')),
            ('Planes pendientes', stats.get('planes_pendientes')),
            ('Alertas pendientes', stats.get('alertas_pendientes')),
            ('Conflictos de horario (mes)', stats.get('conflictos_horario_mes')),
            ('Crecimiento estudiantes en el periodo (%)', stats.get('crecimiento_estudiantes_pct')),
            ('Crecimiento fichas en el periodo (%)', stats.get('crecimiento_fichas_pct')),
        ]
        for fila in resumen_filas:
            ws.append(fila)
        ws.column_dimensions['A'].width = 38
        ws.column_dimensions['B'].width = 30

        # ---- Hoja Historial ----
        ws2 = wb.create_sheet('Historial')
        headers = [
            'Fecha', 'Fichas activas', 'Estudiantes activos', 'Deserciones mes', 'Graduados mes',
            'Docentes activos', 'Docentes sobrecargados', 'Aulas activas', 'Aulas mantenimiento',
            'Aulas inactivas', 'Planes aprobados', 'Planes pendientes', 'Alertas pendientes',
            'Conflictos horario mes',
        ]
        ws2.append(headers)
        for c in ws2[1]:
            c.fill, c.font = header_fill, header_font
        for s in snaps:
            ws2.append([
                s.fecha.isoformat(), s.fichas_activas, s.estudiantes_activos, s.deserciones_mes,
                s.graduados_mes, s.docentes_activos, s.docentes_sobrecargados, s.aulas_activas,
                s.aulas_mantenimiento, s.aulas_inactivas, s.planes_aprobados, s.planes_pendientes,
                s.alertas_pendientes, s.conflictos_horario_mes,
            ])
        for col in ws2.columns:
            letra = col[0].column_letter
            ws2.column_dimensions[letra].width = 16

        # ---- Hoja Por Programa ----
        ws3 = wb.create_sheet('Por Programa')
        ws3.append([
            'Programa', 'Fichas activas', 'Estudiantes activos', 'Deserciones mes',
            'Graduados mes', 'Avance curricular (%)', 'Avance horas (%)',
        ])
        for c in ws3[1]:
            c.fill, c.font = header_fill, header_font
        for p in stats.get('programas', []):
            ws3.append([
                p['programa'], p['fichas_activas'], p['estudiantes_activos'], p['deserciones_mes'],
                p['graduados_mes'], p['avance_curricular_pct'], p['avance_horas_pct'],
            ])
        for col in ws3.columns:
            letra = col[0].column_letter
            ws3.column_dimensions[letra].width = 24

        # ---- Hoja Análisis IA ----
        ws4 = wb.create_sheet('Análisis IA')
        ws4.append(['Análisis estadístico generado con IA'])
        ws4['A1'].font = Font(bold=True, size=12)
        ws4.column_dimensions['A'].width = 110
        fila = 3
        for linea in narrativa.splitlines():
            ws4.cell(row=fila, column=1, value=linea)
            if linea.strip().upper() in ('RESUMEN EJECUTIVO', 'ANÁLISIS POR ÁREA',
                                          'TENDENCIAS IDENTIFICADAS', 'RECOMENDACIONES'):
                ws4.cell(row=fila, column=1).font = Font(bold=True)
            fila += 1

        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()