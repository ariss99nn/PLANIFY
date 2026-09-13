from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from aulas.serializers import AulaDetailSerializer
from aulas.permissions.aulas_permissions import CanManageAula
from aulas.views.aula_base_view import AulaBaseView


class AulaDetailView(AulaBaseView):
    # CORRECCIÓN: IsStaffLike -> CanManageAula (ver aula_list_view.py)
    permission_classes = [IsAuthenticated, CanManageAula]

    def get(self, request, pk):
        aula, error = self.get_aula_or_404(pk)
        if error:
            return error
        return Response(AulaDetailSerializer(aula).data)