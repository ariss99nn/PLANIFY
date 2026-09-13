# ficha/serializers/ficha/mi_ficha_serializer.py
from rest_framework import serializers
from ficha.serializers.ficha.ficha_detail_serializer import FichaDetailSerializer


class MiFichaSerializer(FichaDetailSerializer):
    """
    Extiende FichaDetailSerializer (misma info legible: programa, nivel,
    jornada, jefe de grupo, trimestre, etc.) agregando las competencias
    que el estudiante ve en su trimestre actual y las transversales
    vigentes. Todo en texto legible, sin exponer ids crudos.
    """
    competencias_trimestre = serializers.SerializerMethodField()
    competencias_transversales = serializers.SerializerMethodField()

    class Meta(FichaDetailSerializer.Meta):
        fields = FichaDetailSerializer.Meta.fields + [
            'competencias_trimestre',
            'competencias_transversales',
        ]

    def get_competencias_trimestre(self, obj):
        """
        Módulos del trimestre actual de la ficha -> asignaturas activas ->
        competencias PRINCIPAL (las propias de esa asignatura) -> RAPs.
        """
        from programa.models.modulo_model import Modulo
        from competencia.models.asignatura_model import Asignatura
        from competencia.models.competencia_model import Competencia

        modulos = (
            Modulo.objects
            .filter(
                version=obj.version,
                trimestre=obj.trimestre,
                estado=Modulo.Estado.ACTIVO,
            )
            .prefetch_related('asignaturas__competencias__resultados')
            .order_by('orden')
        )

        data = []
        for modulo in modulos:
            asignaturas_data = []
            asignaturas = (
                modulo.asignaturas
                .filter(estado=Asignatura.Estado.ACTIVA)
                .order_by('orden')
            )
            for asignatura in asignaturas:
                competencias = [
                    {
                        'codigo': c.codigo,
                        'nombre': c.nombre,
                        'descripcion': c.descripcion,
                        'raps': [r.descripcion for r in c.resultados.all()],
                    }
                    for c in asignatura.competencias.filter(
                        tipo=Competencia.TipoCompetencia.PRINCIPAL,
                    )
                ]
                if not competencias:
                    continue
                asignaturas_data.append({
                    'nombre': asignatura.nombre,
                    'tipo_display': asignatura.get_tipo_display(),
                    'competencias': competencias,
                })

            if asignaturas_data:
                data.append({
                    'modulo': modulo.nombre,
                    'asignaturas': asignaturas_data,
                })

        return data

    def get_competencias_transversales(self, obj):
        """
        Competencias transversales vigentes (aplican a toda la formación,
        no a un módulo puntual). La inducción solo se muestra en trimestre 1
        y si el administrador la dejó activa.
        """
        from competencia.models.competencia_model import Competencia

        qs = (
            Competencia.objects
            .filter(tipo=Competencia.TipoCompetencia.TRANSVERSAL)
            .prefetch_related('resultados')
            .order_by('codigo')
        )

        data = []
        for c in qs:
            if c.es_induccion and not (c.induccion_activa and obj.trimestre == 1):
                continue
            data.append({
                'codigo': c.codigo,
                'nombre': c.nombre,
                'descripcion': c.descripcion,
                'es_induccion': c.es_induccion,
                'raps': [r.descripcion for r in c.resultados.all()],
            })

        return data
