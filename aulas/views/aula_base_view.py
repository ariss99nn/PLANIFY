# CORRECCIÓN: renombrado de base_view.py → aula_base_view.py
# para coincidir con todos los imports: from back.aulas.views.aula_base_view import AulaBaseView
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import serializers, status
from aulas.models.aula_model import Aula
from aulas.models.bloque_model import Bloque
from aulas.models.equipamiento_model import Equipamiento


class DjangoValidationErrorMixin:
    """
    Los modelos de esta app (Aula, Bloque, Equipamiento) sobreescriben
    save() llamando a self.full_clean(), lo que puede lanzar
    django.core.exceptions.ValidationError DURANTE serializer.save().
    Ese punto queda fuera del manejo estándar de DRF (que solo cubre
    serializer.is_valid(raise_exception=True)), así que sin este mixin
    la excepción de Django se propaga sin capturar y termina en la
    página de error HTML de Django (500) en vez de una respuesta JSON.

    Usar perform_save(serializer) en lugar de serializer.save() en los
    views de create/update para convertir ese ValidationError de Django
    en un rest_framework.serializers.ValidationError (JSON, 400).
    """

    def perform_save(self, serializer):
        try:
            return serializer.save()
        except DjangoValidationError as e:
            raise serializers.ValidationError(
                e.message_dict if hasattr(e, 'message_dict')
                else {'non_field_errors': e.messages}
            )


class AulaBaseView(DjangoValidationErrorMixin, APIView):

    def get_aula_or_404(self, pk):
        aula = (
            Aula.objects
            .select_related('bloque')
            .prefetch_related('equipamiento')
            .filter(pk=pk)
            .first()
        )
        if aula is None:
            return None, Response(
                {'detail': 'Aula no encontrada.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return aula, None

    def get_bloque_or_404(self, pk):
        bloque = Bloque.objects.filter(pk=pk).first()
        if bloque is None:
            return None, Response(
                {'detail': 'Bloque no encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return bloque, None

    def get_equipamiento_or_404(self, pk):
        equip = Equipamiento.objects.filter(pk=pk).first()
        if equip is None:
            return None, Response(
                {'detail': 'Equipamiento no encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return equip, None