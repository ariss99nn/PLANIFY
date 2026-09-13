from ficha.serializers.ficha.ficha_list_serializer import FichaListSerializer
from ficha.serializers.ficha.ficha_detail_serializer import FichaDetailSerializer
from ficha.serializers.ficha.ficha_create_serializer import FichaCreateSerializer
from ficha.serializers.ficha.ficha_update_serializer import FichaUpdateSerializer
from ficha.serializers.ficha.ficha_etapa_update_serializer import FichaEtapaUpdateSerializer
from ficha.serializers.ficha.mi_ficha_serializer import MiFichaSerializer

__all__ = [
    'FichaListSerializer',
    'FichaDetailSerializer',
    'FichaCreateSerializer',
    'FichaUpdateSerializer',
    'FichaEtapaUpdateSerializer',
    'MiFichaSerializer',
]