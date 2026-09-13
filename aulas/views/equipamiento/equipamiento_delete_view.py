from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from aulas.serializers import EquipamientoDeleteSerializer
from aulas.permissions.aulas_permissions import CanManageEquipamiento
from aulas.views.aula_base_view import AulaBaseView


class EquipamientoDeleteView(AulaBaseView):
    """
    DELETE /api/equipamiento/{pk}/eliminar/

    Elimina PERMANENTEMENTE el equipo. Requiere doble confirmación en el
    body: {"confirmacion": true, "confirmar_nombre": "<nombre del equipo>"}.

    A diferencia de Bloque/Aula, no hay relación protegida que bloquee el
    borrado: si el equipo está asignado a aulas (ManyToMany), Django
    simplemente quita esas filas de la tabla intermedia al eliminarlo.
    """
    permission_classes = [IsAuthenticated, CanManageEquipamiento]

    def delete(self, request, pk):
        equipo, error = self.get_equipamiento_or_404(pk)
        if error:
            return error

        serializer = EquipamientoDeleteSerializer(equipo, data=request.data)
        serializer.is_valid(raise_exception=True)

        equipo.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
