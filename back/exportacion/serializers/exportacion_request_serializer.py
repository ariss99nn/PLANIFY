# exportacion/serializers/exportacion_request_serializer.py
from rest_framework import serializers
from exportacion.models.exportacion_model import RegistroExportacion

# Todos los módulos declarados en RegistroExportacion.TipoExportacion
# tienen ahora un handler implementado en ExportacionService.
# Cuando se agregue un nuevo tipo al modelo, implementar su handler
# en ExportacionService y agregarlo aquí.
MODULOS_DISPONIBLES = [
    (RegistroExportacion.TipoExportacion.FICHAS,       "Fichas"),
    (RegistroExportacion.TipoExportacion.ESTUDIANTES,  "Estudiantes"),
    (RegistroExportacion.TipoExportacion.DOCENTES,     "Docentes"),
    (RegistroExportacion.TipoExportacion.HORARIOS,     "Horarios"),
    (RegistroExportacion.TipoExportacion.AULAS,        "Aulas"),
    (RegistroExportacion.TipoExportacion.PLANES,       "Planes trimestrales"),
    (RegistroExportacion.TipoExportacion.COMPETENCIAS, "Competencias"),
    (RegistroExportacion.TipoExportacion.ANALITICA,    "Analítica"),
    (RegistroExportacion.TipoExportacion.COMPLETA,     "Base de datos completa"),
]

FORMATOS_DISPONIBLES = [
    (RegistroExportacion.Formato.EXCEL, "Excel (.xlsx)"),
    (RegistroExportacion.Formato.CSV,   "CSV"),
]


class ExportacionRequestSerializer(serializers.Serializer):
    modulo = serializers.ChoiceField(choices=MODULOS_DISPONIBLES)
    formato = serializers.ChoiceField(choices=FORMATOS_DISPONIBLES)
    filtros = serializers.DictField(
        child=serializers.CharField(allow_blank=True),
        required=False,
        default=dict,
    )