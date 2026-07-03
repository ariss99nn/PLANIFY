from ficha.views.ficha import (
    FichaListView, FichaDetailView,
    FichaCreateView, FichaUpdateView, FichaEtapaView,
    MiFichaView,
)
from ficha.views.ficha_estudiante import (
    FichaEstudianteListView,
    FichaEstudianteAddView,
    FichaEstudianteUpdateView,
)
from ficha.views.reasignacion import (
    ReasignacionListView,
    ReasignacionCreateView,
)
from ficha.views.historial import HistorialEtapaListView
from ficha.views.estudiante_bloqueo import (
    EstudianteBloqueoListView,
    EstudianteBloqueoDesbloquearView,
)

__all__ = [
    'FichaListView', 'FichaDetailView',
    'FichaCreateView', 'FichaUpdateView', 'FichaEtapaView',
    'MiFichaView',
    'FichaEstudianteListView', 'FichaEstudianteAddView',
    'FichaEstudianteUpdateView',
    'ReasignacionListView', 'ReasignacionCreateView',
    'HistorialEtapaListView',
    'EstudianteBloqueoListView', 'EstudianteBloqueoDesbloquearView',
]
