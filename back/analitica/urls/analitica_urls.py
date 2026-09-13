# analitica/urls/analitica_urls.py
from django.urls import path
from analitica.views.dashboard_view import DashboardView
from analitica.views.snapshot_list_view import SnapshotListView
from analitica.views.analisis_ia_view import AnalisisIAView
from analitica.views.analisis_filtrado_view import AnalisisFiltradoView

analitica_urlpatterns = [
    path('',              DashboardView.as_view(),        name='dashboard'),
    path('snapshots/',    SnapshotListView.as_view(),     name='snapshot-list'),
    path('analisis-ia/',  AnalisisIAView.as_view(),       name='analisis-ia'),
    path('analisis/',     AnalisisFiltradoView.as_view(), name='analisis-filtrado'),
]