# ficha/views/estudiante_bloqueo/estudiante_bloqueo_list_view.py
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
import django_filters
from ficha.models.estudiante_bloqueo_model import EstudianteBloqueo
from ficha.serializers import EstudianteBloqueoListSerializer
from ficha.filter.ficha_pagination import FichaPagination
from users.permissions import IsManager
from rest_framework.views import APIView


class EstudianteBloqueoFilter(django_filters.FilterSet):
    activo = django_filters.BooleanFilter()
    estudiante = django_filters.NumberFilter(field_name='estudiante__id')

    class Meta:
        model = EstudianteBloqueo
        fields = ['activo', 'estudiante']


class EstudianteBloqueoListView(APIView):
    """GET /api/fichas/bloqueos/ — solo IsManager. Por defecto solo
    muestra bloqueos activos; ?activo=false trae el historial completo."""
    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        queryset = EstudianteBloqueo.objects.select_related(
            'estudiante', 'origen__ficha', 'desbloqueado_por',
        )
        if 'activo' not in request.GET:
            queryset = queryset.filter(activo=True)
        filterset = EstudianteBloqueoFilter(request.GET, queryset=queryset)
        if not filterset.is_valid():
            return Response(filterset.errors, status=400)
        paginator = FichaPagination()
        page = paginator.paginate_queryset(filterset.qs, request)
        return paginator.get_paginated_response(
            EstudianteBloqueoListSerializer(page, many=True).data
        )
