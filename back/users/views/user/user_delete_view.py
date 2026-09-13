from django.db.models.deletion import ProtectedError
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from users.permissions import CanManageUser
from users.serializers.actions.user_delete_serializer import UserDeleteSerializer
from users.views.user.base import UserBaseView


class UserDeleteView(UserBaseView):
    """
    DELETE /api/users/{id}/eliminar/

    Elimina PERMANENTEMENTE al usuario (a diferencia de /deactivate/, que
    solo apaga is_active). Requiere doble confirmación en el body:
    {"confirmacion": true, "confirmar_email": "<email del usuario>"}.

    Solo COORDINADOR y ADMINISTRATIVO (CanManageUser). Nadie puede
    eliminarse a sí mismo por esta vía.
    """
    permission_classes = [IsAuthenticated, CanManageUser]

    def delete(self, request, pk):
        user = self.get_user_or_404(pk)
        self.check_object_permissions(request, user)

        serializer = UserDeleteSerializer(user, data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user.delete()
        except ProtectedError:
            # Hay registros históricos (fichas, reportes, planes aprobados,
            # exportaciones, etc.) que dependen de este usuario con
            # on_delete=PROTECT -- no se pueden perder silenciosamente.
            # Se informa con claridad en vez de tumbar la request con 500.
            return Response(
                {
                    'detail': (
                        'No se puede eliminar: el usuario tiene registros '
                        'asociados (fichas, reportes, planes u otros) que '
                        'deben conservarse. Desactívalo en su lugar si '
                        'necesitas quitarle el acceso.'
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(status=status.HTTP_204_NO_CONTENT)
