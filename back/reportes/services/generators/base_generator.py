import io
from abc import ABC, abstractmethod


class BaseReportGenerator(ABC):
    """
    Clase base para todos los generadores de reportes.
    Las subclases solo implementan _get_queryset(), _get_headers() y
    _get_row(); la construcción de PDF y Excel vive aquí una sola vez.
    """

    titulo_reporte = 'Reporte'
    nombre_hoja = 'Hoja1'

    def __init__(self, filtros: dict):
        self.filtros = filtros

    @abstractmethod
    def _get_queryset(self):
        raise NotImplementedError

    @abstractmethod
    def _get_headers(self) -> list:
        raise NotImplementedError

    @abstractmethod
    def _get_row(self, objeto) -> list:
        raise NotImplementedError

    def generar_pdf(self) -> bytes:
        try:
            from reportlab.lib.pagesizes import letter, landscape
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
        except ImportError:
            raise RuntimeError('Instala reportlab: pip install reportlab')

        buffer = io.BytesIO()
        margen = 0.45 * inch
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(letter),
            leftMargin=margen, rightMargin=margen,
            topMargin=margen, bottomMargin=margen,
        )
        styles = getSampleStyleSheet()
        estilo_celda = ParagraphStyle(
            'CeldaReporte', parent=styles['Normal'], fontSize=8, leading=10,
        )
        estilo_encabezado = ParagraphStyle(
            'EncabezadoReporte', parent=estilo_celda,
            textColor=colors.whitesmoke, fontName='Helvetica-Bold',
        )

        headers = self._get_headers()
        filas = [self._get_row(objeto) for objeto in self._get_queryset()]

        elementos = [Paragraph(self.titulo_reporte, styles['Title']), Spacer(1, 14)]

        # CORRECCIÓN: la tabla usaba texto plano en cada celda (sin
        # envolver en Paragraph) y no declaraba colWidths, así que
        # reportlab dimensionaba cada columna al ancho de su contenido
        # más largo en una sola línea. Con 6-8 columnas de nombres largos
        # (programa, módulo, asignatura...) la tabla terminaba mucho más
        # ancha que la página en orientación vertical, y quedaba recortada
        # sin aviso en el PDF final. Ahora: orientación horizontal, cada
        # celda es un Paragraph (permite salto de línea en vez de
        # recortarse) y los anchos de columna se calculan para sumar
        # exactamente el ancho disponible de la página.
        datos = [[Paragraph(str(h), estilo_encabezado) for h in headers]]
        for fila in filas:
            datos.append([
                Paragraph(str(valor) if valor is not None else '', estilo_celda)
                for valor in fila
            ])

        anchos_columnas = self._calcular_anchos_columnas(headers, filas, doc.width)

        tabla = Table(datos, colWidths=anchos_columnas, repeatRows=1)
        tabla.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#333F50')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F2F4F7')]),
            # Padding reducido: con el padding por defecto (6pt por lado),
            # las columnas angostas (Código, Horas...) perdían tanto
            # espacio útil que el texto envolvía a mitad de palabra
            # ("Hora"/"s", "COMP-0"/"01") aun con ancho ya calculado.
            ('LEFTPADDING',   (0, 0), (-1, -1), 3),
            ('RIGHTPADDING',  (0, 0), (-1, -1), 3),
            ('TOPPADDING',    (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elementos.append(tabla)
        doc.build(elementos)
        return buffer.getvalue()

    @staticmethod
    def _calcular_anchos_columnas(headers, filas, ancho_disponible):
        """
        Reparte `ancho_disponible` (en puntos, ya con márgenes descontados)
        entre las columnas, proporcional a la longitud típica de su
        contenido -- así una columna "Código" no ocupa lo mismo que
        "Asignatura". Se usa una muestra de filas (no todas) por
        performance en reportes grandes, y un piso de 10 caracteres para
        que ninguna columna quede tan angosta que el texto (encabezado
        incluido) tenga que partirse a mitad de palabra.
        Los anchos siempre suman exactamente `ancho_disponible`.
        """
        if not headers:
            return None

        pesos = []
        for i, encabezado in enumerate(headers):
            largo = len(str(encabezado))
            for fila in filas[:80]:
                if i < len(fila) and fila[i] is not None:
                    largo = max(largo, len(str(fila[i])))
            pesos.append(max(largo, 10))

        total_pesos = sum(pesos)
        return [ancho_disponible * (peso / total_pesos) for peso in pesos]

    def generar_excel(self) -> bytes:
        try:
            import openpyxl
        except ImportError:
            raise RuntimeError('Instala openpyxl: pip install openpyxl')

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = self.nombre_hoja
        ws.append(self._get_headers())
        for objeto in self._get_queryset():
            ws.append(self._get_row(objeto))

        # Ajusta el ancho de cada columna a su contenido -- por defecto
        # openpyxl deja todas las columnas al ancho mínimo, obligando a
        # abrir cada celda para leer nombres largos (programa, módulo...).
        for col_cells in ws.columns:
            largo = max((len(str(c.value)) for c in col_cells if c.value is not None), default=8)
            ws.column_dimensions[col_cells[0].column_letter].width = min(largo + 2, 45)

        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()
