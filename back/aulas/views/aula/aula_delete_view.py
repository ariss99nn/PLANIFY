from django.db.models.deletion import ProtectedError
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from aulas.serializers import AulaDeleteSerializer
from aulas.permissions.aulas_permissions import CanManageAula
from aulas.views.aula_base_view import AulaBaseView


class AulaDeleteView(AulaBaseView):
    """
    DELETE /api/aulas/{pk}/eliminar/

    Elimina PERMANENTEMENTE el aula. Requiere doble confirmación en el
    body: {"confirmacion": true, "confirmar_codigo": "<código del aula>"}.
    """
    permission_classes = [IsAuthenticated, CanManageAula]

    def delete(self, request, pk):
        aula, error = self.get_aula_or_404(pk)
        if error:
            return error

        serializer = AulaDeleteSerializer(aula, data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            aula.delete()
        except ProtectedError:
            # El aula está referenciada por bloques de horario
            # (BloqueHorario.aula usa on_delete=PROTECT).
            return Response(
                {
                    'detail': (
                        'No se puede eliminar: el aula está asignada en '
                        'uno o más horarios. Quítala de esos horarios '
                        'primero, o márcala como inactiva en su lugar.'
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)
