from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from aulas.models.aula_model import Aula
from aulas.serializers import AulaListSerializer
from aulas.filters.aula_filter import AulaFilter
from aulas.filters.aula_pagination import AulaPagination
from aulas.permissions.aulas_permissions import CanManageAula
from aulas.views.aula_base_view import AulaBaseView


class AulaListView(AulaBaseView):
    # CORRECCIÓN: se reemplaza IsStaffLike (users.permissions) por CanManageAula
    # (local, aulas.permissions) para unificar el criterio de acceso con
    # create/update/estado y con lo que ya validan los tests
    # (COORDINADOR, ADMINISTRATIVO, DOCENTE pueden listar; ESTUDIANTE no).
    permission_classes = [IsAuthenticated, CanManageAula]

    def get(self, request):
        queryset = (
            Aula.objects
            .select_related('bloque')
            .prefetch_related('equipamiento')
            .all()
        )
        filterset = AulaFilter(request.GET, queryset=queryset)
        if not filterset.is_valid():
            return Response(filterset.errors, status=400)
        paginator = AulaPagination()
        page = paginator.paginate_queryset(filterset.qs, request)
        return paginator.get_paginated_response(
            AulaListSerializer(page, many=True).data
        )