# analitica/views/snapshot_list_view.py
from django.db.models import Prefetch
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from analitica.models.analitica_snapshot_model import AnaliticaSnapshot
from analitica.models.snapshot_programa_model import SnapshotPrograma
from analitica.permissions.analitica_permissions import CanViewAnalitica
from analitica.serializers.snapshot_serializer import AnaliticaSnapshotSerializer


class SnapshotListView(APIView):
    """
    GET /api/analitica/snapshots/?limite=30&programa=<id>&fecha_desde=&fecha_hasta=

    Historial paginado de snapshots — solo gestión.

    Parámetros:
      ?limite=<int>       Máximo de snapshots (1–100, default 30).
      ?programa=<int>     Filtra snapshots donde participa el programa y
                          devuelve solo el detalle de ese programa en cada
                          snapshot. Útil para graficar la evolución de un
                          programa en el tiempo. Sin este parámetro se
                          devuelve el breakdown completo de cada snapshot.
      ?fecha_desde=<date> MODIFICACIÓN (Módulo 6 - Analítica): análisis por
      ?fecha_hasta=<date> rango de fechas — antes no existía ningún filtro
                          temporal, solo "traer los N más recientes".
                          Formato ISO (YYYY-MM-DD). Se puede usar junto
                          con `programa` y/o `limite`.
    """
    permission_classes = [IsAuthenticated, CanViewAnalitica]

    def get(self, request):
        from datetime import date as date_cls

        # ── Validar `limite` ─────────────────────────────────────────────────
        try:
            limite = int(request.query_params.get('limite', 30))
        except ValueError:
            return Response(
                {'limite': 'Debe ser un entero positivo.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not (1 <= limite <= 100):
            return Response(
                {'limite': 'Debe estar entre 1 y 100.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ── Validar `programa` ───────────────────────────────────────────────
        programa_id_raw = request.query_params.get('programa')
        programa_id = None
        if programa_id_raw is not None:
            try:
                programa_id = int(programa_id_raw)
            except ValueError:
                return Response(
                    {'programa': 'Debe ser un entero (pk del programa).'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # ── Validar `fecha_desde` / `fecha_hasta` ────────────────────────────
        fecha_desde = fecha_hasta = None
        for param, attr in (('fecha_desde', 'fecha_desde'), ('fecha_hasta', 'fecha_hasta')):
            raw = request.query_params.get(param)
            if raw:
                try:
                    parsed = date_cls.fromisoformat(raw)
                except ValueError:
                    return Response(
                        {param: 'Formato inválido, usa YYYY-MM-DD.'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                if attr == 'fecha_desde':
                    fecha_desde = parsed
                else:
                    fecha_hasta = parsed
        if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
            return Response(
                {'fecha_desde': 'Debe ser anterior o igual a fecha_hasta.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ── Construir queryset ───────────────────────────────────────────────
        if programa_id:
            # Solo el SnapshotPrograma del programa solicitado en cada snapshot
            # → vista de evolución temporal de un programa concreto.
            prefetch_qs = (
                SnapshotPrograma.objects
                .select_related('programa')
                .filter(programa_id=programa_id)
            )
            qs = (
                AnaliticaSnapshot.objects
                .filter(programas__programa_id=programa_id)
                .prefetch_related(Prefetch('programas', queryset=prefetch_qs))
                .order_by('-fecha')
                .distinct()
            )
        else:
            # Todos los programas de cada snapshot → vista general de dashboard.
            prefetch_qs = SnapshotPrograma.objects.select_related('programa')
            qs = (
                AnaliticaSnapshot.objects
                .prefetch_related(Prefetch('programas', queryset=prefetch_qs))
                .order_by('-fecha')
            )

        if fecha_desde:
            qs = qs.filter(fecha__gte=fecha_desde)
        if fecha_hasta:
            qs = qs.filter(fecha__lte=fecha_hasta)

        snapshots = list(qs[:limite])
        return Response(AnaliticaSnapshotSerializer(snapshots, many=True).data)