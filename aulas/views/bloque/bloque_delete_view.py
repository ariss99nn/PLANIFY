from django.db.models.deletion import ProtectedError
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from aulas.serializers import BloqueDeleteSerializer
from aulas.permissions.aulas_permissions import CanManageBloque
from aulas.views.aula_base_view import AulaBaseView


class BloqueDeleteView(AulaBaseView):
    """
    DELETE /api/bloques/{pk}/eliminar/

    Elimina PERMANENTEMENTE el bloque (a diferencia de desactivarlo vía
    /update/ con estado=INAC). Requiere doble confirmación en el body:
    {"confirmacion": true, "confirmar_codigo": "<código del bloque>"}.
    """
    permission_classes = [IsAuthenticated, CanManageBloque]

    def delete(self, request, pk):
        bloque, error = self.get_bloque_or_404(pk)
        if error:
            return error

        serializer = BloqueDeleteSerializer(bloque, data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            bloque.delete()
        except ProtectedError:
            # El bloque tiene aulas asociadas (Aula.bloque usa
            # on_delete=PROTECT) -- no se pueden perder silenciosamente.
            return Response(
                {
                    'detail': (
                        'No se puede eliminar: el bloque tiene aulas '
                        'asociadas. Elimina o reubica esas aulas primero, '
                        'o marca el bloque como inactivo en su lugar.'
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)
