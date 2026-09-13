from users.serializers.actions.user_change_role_serializer import UserChangeRoleSerializer
from users.serializers.actions.user_desactivate_serializer import UserDesactivateSerializer
from users.serializers.actions.user_activate_serializer import UserActivateSerializer
from users.serializers.actions.user_delete_serializer import UserDeleteSerializer
__all__ = [
    # admin actions
    'UserChangeRoleSerializer',
    'UserDesactivateSerializer',
    'UserActivateSerializer',
    'UserDeleteSerializer',
]