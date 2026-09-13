from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models.asignacion_permiso import AsignacionPermiso
from users.permissions import IsManager
from users.serializers.asignacion_permiso_serializer import (
    AsignacionPermisoCreateSerializer,
    AsignacionPermisoListSerializer,
    AsignacionPermisoRevocarSerializer,
    permisos_asignables_queryset,
)


class PermisosAsignablesView(APIView):
    """
    GET /api/users/permisos-disponibles/
    Lista los permisos que se pueden asignar desde el panel (el mismo
    set curado que valida AsignacionPermisoCreateSerializer) -- para
    poblar el selector del formulario de creación en el frontend.
    """
    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        permisos = permisos_asignables_queryset().order_by('name')
        return Response([
            {'id': p.id, 'codename': p.codename, 'name': p.name}
            for p in permisos
        ])


class AsignacionPermisoListCreateView(APIView):
    """
    GET  /api/users/permisos-temporales/  — Lista asignaciones (panel).
    POST /api/users/permisos-temporales/  — Asigna un permiso temporal.

    Solo COORDINADOR y ADMINISTRATIVO (mismo criterio que el resto del
    CRUD de usuarios).
    """
    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        queryset = AsignacionPermiso.objects.select_related(
            'usuario', 'permiso', 'asignado_por', 'revocado_por',
        )

        usuario_id = request.query_params.get('usuario')
        if usuario_id:
            queryset = queryset.filter(usuario_id=usuario_id)

        activo = request.query_params.get('activo')
        if activo is not None:
            queryset = queryset.filter(activo=activo.lower() in ('true', '1'))

        serializer = AsignacionPermisoListSerializer(queryset, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = AsignacionPermisoCreateSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        asignacion = serializer.save()
        return Response(
            AsignacionPermisoListSerializer(asignacion).data,
            status=status.HTTP_201_CREATED,
        )


class AsignacionPermisoRevocarView(APIView):
    """
    PATCH /api/users/permisos-temporales/{id}/revocar/
    Revoca manualmente una asignación antes de que expire sola.
    """
    permission_classes = [IsAuthenticated, IsManager]

    def patch(self, request, pk):
        asignacion = AsignacionPermiso.objects.filter(pk=pk).first()
        if asignacion is None:
            raise NotFound('Asignación no encontrada.')

        serializer = AsignacionPermisoRevocarSerializer(
            asignacion,
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(AsignacionPermisoListSerializer(asignacion).data)
