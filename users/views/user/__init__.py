from users.views.user.user_list_create_view import UserListCreateView
from users.views.user.user_retrieve_update_view import UserRetrieveUpdateView
from users.views.user.user_desactivate_view import UserDesactivateView
from users.views.user.activate import UserActivateView
from users.views.user.user_delete_view import UserDeleteView

__all__ = [
    'UserListCreateView',
    'UserRetrieveUpdateView',
    'UserDesactivateView',
    'UserActivateView',
    'UserDeleteView',
]