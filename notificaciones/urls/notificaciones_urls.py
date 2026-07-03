# notificaciones/urls/notificaciones_urls.py
from django.urls import path
from notificaciones.views import NotificacionListView

notificaciones_urlpatterns = [
    path('', NotificacionListView.as_view(), name='notificacion-list'),
]
