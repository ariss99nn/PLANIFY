from django.contrib import admin
from aulas.models.bloque_model import Bloque
from aulas.models.aula_model import Aula
from aulas.models.equipamiento_model import Equipamiento


@admin.register(Bloque)
class BloqueAdmin(admin.ModelAdmin):
    list_display  = ('codigo', 'nombre', 'pisos', 'capacidad_maxima', 'estado')
    list_filter   = ('estado',)
    search_fields = ('nombre', 'codigo')
    ordering      = ('nombre',)


@admin.register(Aula)
class AulaAdmin(admin.ModelAdmin):
    list_display        = ('codigo_aula', 'bloque', 'piso', 'tipo_aula', 'capacidad', 'estado')
    list_filter         = ('estado', 'tipo_aula', 'bloque')
    search_fields       = ('codigo_aula', 'bloque__nombre')
    autocomplete_fields = ('bloque',)
    filter_horizontal   = ('equipamiento',)


@admin.register(Equipamiento)
class EquipamientoAdmin(admin.ModelAdmin):
    list_display  = ('nombre', 'cantidad', 'numero_serie', 'estado')
    list_filter   = ('estado',)
    search_fields = ('nombre', 'numero_serie')
