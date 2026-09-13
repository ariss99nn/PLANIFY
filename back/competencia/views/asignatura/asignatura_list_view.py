from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Q

from competencia.models.asignatura_model import Asignatura
from competencia.serializers.asignatura.asignatura_list_serializer import AsignaturaListSerializer
from competencia.filters.competencia_filters import AsignaturaFilter
from competencia.filters.competencia_pagination import CompetenciaPagination
from competencia.permissions.competencia_permissions import CanManageCompetencia
from competencia.views.competencia_base_view import CompetenciaBaseView
from ficha.models.ficha_model import Ficha
from users.models.user import User


class AsignaturaListView(CompetenciaBaseView):
    permission_classes = [IsAuthenticated, CanManageCompetencia]

    def get_queryset(self, request):
        user = request.user
        qs = Asignatura.objects.select_related('modulo__version__programa')

        if user.rol in {User.Rol.COORDINADOR, User.Rol.ADMINISTRATIVO}:
            return qs

        if user.rol == User.Rol.DOCENTE:
            if not hasattr(user, 'docente'):
                return qs.none()
            from docentes.models.docente_habilitacion_model import HabilitacionDocente
            docente = user.docente
            asignatura_ids = HabilitacionDocente.objects.filter(
                docente=docente,
                nivel=HabilitacionDocente.Nivel.ASIGNATURA,
                activo=True,
            ).values_list('asignatura_id', flat=True)
            modulo_ids = HabilitacionDocente.objects.filter(
                docente=docente,
                nivel=HabilitacionDocente.Nivel.MODULO,
                activo=True,
            ).values_list('modulo_id', flat=True)
            return qs.filter(
                Q(pk__in=asignatura_ids) | Q(modulo_id__in=modulo_ids)
            ).distinct()

        if user.rol == User.Rol.ESTUDIANTE:
            # MODIFICACIÓN (Módulo 8 - Competencias): antes esto traía los
            # módulos de CUALQUIER ficha activa del SENA, no solo la del
            # estudiante — contradice el docstring de
            # `CanManageCompetencia` ("estudiantes ven RAPs de su
            # carrera") y expone asignaturas de programas en los que el
            # estudiante no está inscrito. Se acota a la ficha activa en
            # la que el estudiante está realmente inscrito, vía
            # `FichaEstudiante` (mismo patrón que ya usa `ficha` para
            # resolver la ficha propia de un estudiante).
            from ficha.models.ficha_estudiante_model import FichaEstudiante
            modulo_ids = FichaEstudiante.objects.filter(
                estudiante=user, activo=True, ficha__estado=Ficha.Estado.ACTIVA,
            ).values_list('ficha__version__modulos__id', flat=True).distinct()
            return qs.filter(modulo_id__in=modulo_ids)

        return qs.none()

    def get(self, request):
        queryset = self.get_queryset(request)
        filterset = AsignaturaFilter(request.GET, queryset=queryset)
        paginator = CompetenciaPagination()
        page = paginator.paginate_queryset(filterset.qs, request)
        return paginator.get_paginated_response(
            AsignaturaListSerializer(page, many=True).data
        )