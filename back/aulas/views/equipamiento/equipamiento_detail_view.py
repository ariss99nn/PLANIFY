from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from aulas.serializers import EquipamientoDetailSerializer
from aulas.permissions.aulas_permissions import CanManageEquipamiento
from aulas.views.aula_base_view import AulaBaseView


class EquipamientoDetailView(AulaBaseView):
    # CORRECCIÓN: IsStaffLike -> CanManageEquipamiento (ver aula_list_view.py)
    permission_classes = [IsAuthenticated, CanManageEquipamiento]

    def get(self, request, pk):
        equip, error = self.get_equipamiento_or_404(pk)
        if error:
            return error
        return Response(EquipamientoDetailSerializer(equip).data)