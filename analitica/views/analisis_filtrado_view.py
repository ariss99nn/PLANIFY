# analitica/views/analisis_filtrado_view.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from analitica.permissions.analitica_permissions import CanViewAnalitica
from analitica.services.analisis_filtrado_service import (
    analizar_ficha, analizar_docente, analizar_aula,
)


class AnalisisFiltradoView(APIView):
    """
    GET /api/analitica/analisis/?ficha=<id>
    GET /api/analitica/analisis/?docente=<id>
    GET /api/analitica/analisis/?aula=<id>

    MODIFICACIÓN (Módulo 6 - Analítica): completa los filtros dinámicos
    que pedía el módulo ("permitir análisis por ficha/docente/ambientes")
    y que los snapshots (agregados solo a nivel de programa) no podían
    resolver. Cálculo en vivo, no histórico -- para evolución en el
    tiempo usar /snapshots/ con `?programa=`.

    Se acepta exactamente UNO de los tres parámetros por petición.
    """
    permission_classes = [IsAuthenticated, CanViewAnalitica]

    def get(self, request):
        ficha_id    = request.query_params.get('ficha')
        docente_id  = request.query_params.get('docente')
        aula_id     = request.query_params.get('aula')

        provistos = [p for p in (ficha_id, docente_id, aula_id) if p is not None]
        if len(provistos) == 0:
            return Response(
                {'detail': 'Debe indicar exactamente un filtro: ficha, docente o aula.'},
                status=400,
            )
        if len(provistos) > 1:
            return Response(
                {'detail': 'Solo se puede filtrar por uno de: ficha, docente, aula a la vez.'},
                status=400,
            )

        try:
            if ficha_id is not None:
                resultado = analizar_ficha(int(ficha_id))
            elif docente_id is not None:
                resultado = analizar_docente(int(docente_id))
            else:
                resultado = analizar_aula(int(aula_id))
        except ValueError:
            return Response({'detail': 'El id debe ser un entero.'}, status=400)

        if resultado is None:
            return Response({'detail': 'No encontrado.'}, status=404)
        return Response(resultado)
