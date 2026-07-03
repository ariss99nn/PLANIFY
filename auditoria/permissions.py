from rest_framework.permissions import BasePermission

from users.models.user import User

ROLES_AUDITORIA = (User.Rol.COORDINADOR, User.Rol.ADMINISTRATIVO)


class CanViewAuditoria(BasePermission):
    """Solo coordinación/administrativo (o superuser) consultan el log de auditoría."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.is_superuser or user.rol in ROLES_AUDITORIA
