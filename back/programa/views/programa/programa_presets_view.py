# programa/views/programa/programa_presets_view.py
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from programa.models.programa_model import Programa


class ProgramaPresetsView(APIView):
    """
    GET /api/programas/presets/

    Expone los valores de referencia por nivel (Programa.PRESETS) para que
    el formulario del frontend pueda autocompletar horas y trimestres al
    seleccionar un nivel, sin duplicar estas cifras "a mano" en el cliente.
    Cualquier autenticado puede leerlos (son solo valores sugeridos).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = {
            nivel.value: {**preset, 'nivel_display': nivel.label}
            for nivel, preset in Programa.PRESETS.items()
        }
        return Response(data)
