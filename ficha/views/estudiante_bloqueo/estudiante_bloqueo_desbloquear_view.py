# ficha/views/estudiante_bloqueo/estudiante_bloqueo_desbloquear_view.py
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from ficha.models.estudiante_bloqueo_model import EstudianteBloqueo
from ficha.serializers import (
    EstudianteBloqueoDesbloquearSerializer,
    EstudianteBloqueoListSerializer,
)
from users.permissions import IsManager


class EstudianteBloqueoDesbloquearView(APIView):
    """POST /api/fichas/bloqueos/{id}/desbloquear/ — solo IsManager,
    requiere 'confirmar: true' explícito en el body."""
    permission_classes = [IsAuthenticated, IsManager]

    def post(self, request, pk):
        bloqueo = EstudianteBloqueo.objects.filter(pk=pk, activo=True).first()
        if bloqueo is None:
            return Response(
                {'detail': 'Bloqueo no encontrado o ya fue levantado.'},
                status=404,
            )
        serializer = EstudianteBloqueoDesbloquearSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        bloqueo.levantar(
            usuario=request.user,
            observacion=serializer.validated_data.get('observacion', ''),
        )
        return Response(EstudianteBloqueoListSerializer(bloqueo).data)
