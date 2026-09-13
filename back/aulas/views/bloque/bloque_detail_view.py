from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from aulas.serializers import BloqueDetailSerializer
from aulas.permissions.aulas_permissions import CanManageBloque
from aulas.views.aula_base_view import AulaBaseView


class BloqueDetailView(AulaBaseView):
    # CORRECCIÓN: IsStaffLike -> CanManageBloque (ver aula_list_view.py)
    permission_classes = [IsAuthenticated, CanManageBloque]

    def get(self, request, pk):
        bloque, error = self.get_bloque_or_404(pk)
        if error:
            return error
        return Response(BloqueDetailSerializer(bloque).data)