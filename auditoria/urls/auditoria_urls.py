from django.urls import path

from auditoria.views import AuditLogListView

auditoria_urlpatterns = [
    path('', AuditLogListView.as_view(), name='auditoria-list'),
]
