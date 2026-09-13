# analitica/views/analisis_ia_view.py
"""
MODIFICACIÓN (Módulo 6 - Analítica): endpoint nuevo -- antes el análisis
con IA solo existía embebido en la generación de reportes PDF/Excel
(`reportes` app). Este expone el mismo tipo de análisis directamente en
el dashboard de Analítica, con datos y tendencias reales calculadas del
histórico de snapshots (ver `analitica.services.analisis_ia_service`).
"""
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from analitica.permissions.analitica_permissions import CanViewAnalitica
from analitica.services.analisis_ia_service import generar_analisis_dashboard


class AnalisisIAView(APIView):
    """
    GET /api/analitica/analisis-ia/?dias=14

    Genera (bajo demanda, no se cachea) un análisis narrativo con IA a
    partir del histórico real de snapshots. Es una llamada más lenta que
    el dashboard normal (invoca al LLM) -- por eso vive en un endpoint
    aparte en vez de incluirse siempre en `DashboardView`.
    """
    permission_classes = [IsAuthenticated, CanViewAnalitica]

    def get(self, request):
        try:
            dias = int(request.query_params.get('dias', 14))
        except ValueError:
            return Response({'dias': 'Debe ser un entero positivo.'}, status=400)
        dias = max(1, min(dias, 90))

        resultado = generar_analisis_dashboard(dias_ventana=dias)
        if resultado is None:
            return Response(
                {'mensaje': 'No hay snapshots generados aún para analizar.'},
                status=200,
            )
        return Response(resultado)
