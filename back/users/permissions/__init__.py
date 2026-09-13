from .permissions import (
    HasRole,
    IsEstudiante,
    IsDocente,
    IsCoordinador,
    IsAdministrativo,
    IsManager,
    IsStaffLike,
    IsManagerOrDocente,
    CanManageUser,
    CanDeactivateOrRestoreCoordinator,
)

__all__ = [
    'HasRole',
    'IsEstudiante',
    'IsDocente',
    'IsCoordinador',
    'IsAdministrativo',
    'IsManager',
    'IsStaffLike',
    'IsManagerOrDocente',
    'CanManageUser',
    'CanDeactivateOrRestoreCoordinator',
]