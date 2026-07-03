# ficha/views/ficha/mi_ficha_view.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from ficha.serializers.ficha.mi_ficha_serializer import MiFichaSerializer
from users.models.user import User


class MiFichaView(APIView):
    """
    GET /api/fichas/mi-ficha/

    Autoservicio del estudiante: no necesita conocer el id de su ficha
    (evita depender de FichaDetailView + permisos por objeto). Devuelve
    la ficha activa del usuario autenticado con toda la información en
    formato legible: programa, nivel, jornada, jefe de grupo, trimestre
    y las competencias correspondientes al trimestre en curso.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.rol != User.Rol.ESTUDIANTE:
            return Response(
                {'detail': 'Este endpoint es exclusivo para estudiantes.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        from ficha.models.ficha_estudiante_model import FichaEstudiante

        fe = (
            FichaEstudiante.objects
            .select_related(
                'ficha__version__programa',
                'ficha__jefe_grupo__user',
            )
            .prefetch_related('ficha__historial_etapas')
            .filter(estudiante=request.user, activo=True)
            .first()
        )
        if fe is None:
            return Response(
                {'detail': 'No tienes una ficha activa asignada en este momento.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(MiFichaSerializer(fe.ficha).data)
