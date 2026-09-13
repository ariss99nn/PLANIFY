from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from users.models.user import User
from users.models.asignacion_permiso import AsignacionPermiso
from users.services.email_service import send_permiso_asignado_email


def permisos_asignables_queryset():
    """
    Solo los permisos ya curados en User.Meta.permissions -- el mismo
    set que usan los grupos por rol (ver users/signals/users_signals.py).
    Se deriva de `User._meta.permissions` en vez de volver a hardcodear
    la lista de codenames por tercera vez.
    """
    content_type = ContentType.objects.get_for_model(User)
    codenames = [codename for codename, _ in User._meta.permissions]
    return Permission.objects.filter(content_type=content_type, codename__in=codenames)


class AsignacionPermisoCreateSerializer(serializers.ModelSerializer):
    """
    Asigna un permiso temporal e individual a un usuario puntual --
    caso especial/fortuito por fuera de lo que ya le da su rol (p.ej.
    un docente o el vocero de una ficha necesitando un permiso acotado
    en el tiempo). Al guardar:
    1. Otorga el Permission real sobre `usuario.user_permissions`.
    2. Envía un correo notificando al usuario.
    3. Deja una Novedad para que quede visible en reportes/coordinación.
    """

    class Meta:
        model = AsignacionPermiso
        fields = ['id', 'usuario', 'permiso', 'motivo', 'fecha_expiracion']
        read_only_fields = ['id']

    def __init__(self, *args, **kwargs):
        # MODIFICACIÓN: `permiso` NO se declara como atributo de clase con
        # `queryset=permisos_asignables_queryset()` porque esa llamada se
        # ejecutaría UNA VEZ al importar el módulo (cuerpo de la clase),
        # disparando una consulta a ContentType/Permission contra la BD
        # apenas Django carga las URLs -- rompe `manage.py migrate` en una
        # base nueva (contenttypes aún no existe) y hace una query de más
        # en cada arranque de proceso. Se arma en __init__ para que la
        # queryset se resuelva por request, no al cargar el módulo.
        super().__init__(*args, **kwargs)
        self.fields['permiso'] = serializers.PrimaryKeyRelatedField(
            queryset=permisos_asignables_queryset()
        )

    def validate_usuario(self, value):
        request = self.context['request']
        if value == request.user:
            raise serializers.ValidationError('No puedes asignarte un permiso a ti mismo.')
        return value

    def validate_fecha_expiracion(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError(
                'Debe ser una fecha futura -- el permiso es temporal.'
            )
        return value

    def validate_motivo(self, value):
        if not value.strip():
            raise serializers.ValidationError(
                'Explica el caso especial que justifica esta asignación.'
            )
        return value

    @transaction.atomic
    def create(self, validated_data):
        request = self.context['request']
        validated_data['asignado_por'] = request.user
        asignacion = super().create(validated_data)

        asignacion.usuario.user_permissions.add(asignacion.permiso)

        transaction.on_commit(lambda: send_permiso_asignado_email(
            asignacion.usuario.email,
            asignacion.usuario.nombre,
            asignacion.permiso.name,
            asignacion.motivo,
            asignacion.fecha_expiracion,
        ))

        # Import local: evita acoplar el import de `users` a `reportes`
        # al cargar el módulo (mismo patrón ya usado en
        # programa/serializers/modulo/modulo_list_serializer.py).
        from reportes.models.novedad_model import Novedad

        Novedad.objects.create(
            tipo=Novedad.Tipo.PERMISO_ASIGNADO,
            prioridad=2,
            titulo=(
                f'Permiso "{asignacion.permiso.name}" asignado a '
                f'{asignacion.usuario.nombre_completo}'
            ),
            descripcion=(
                f'{request.user.nombre_completo} asignó el permiso '
                f'"{asignacion.permiso.name}" a {asignacion.usuario.nombre_completo} '
                f'({asignacion.usuario.email}) hasta el '
                f'{asignacion.fecha_expiracion:%d/%m/%Y %H:%M}.\n'
                f'Motivo: {asignacion.motivo}'
            ),
            content_type=ContentType.objects.get_for_model(AsignacionPermiso),
            object_id=asignacion.pk,
            generada_por_sistema=False,
            generada_por=request.user,
        )

        return asignacion


class AsignacionPermisoListSerializer(serializers.ModelSerializer):
    """Representación de lectura para el panel de asignaciones."""

    usuario_nombre       = serializers.CharField(source='usuario.nombre_completo', read_only=True)
    usuario_email        = serializers.EmailField(source='usuario.email', read_only=True)
    permiso_nombre       = serializers.CharField(source='permiso.name', read_only=True)
    permiso_codename     = serializers.CharField(source='permiso.codename', read_only=True)
    asignado_por_nombre  = serializers.SerializerMethodField()
    esta_vigente         = serializers.BooleanField(read_only=True)

    class Meta:
        model = AsignacionPermiso
        fields = (
            'id',
            'usuario', 'usuario_nombre', 'usuario_email',
            'permiso', 'permiso_nombre', 'permiso_codename',
            'motivo',
            'asignado_por', 'asignado_por_nombre',
            'fecha_asignacion', 'fecha_expiracion',
            'activo', 'esta_vigente',
            'revocado_en', 'revocado_por',
        )
        read_only_fields = fields

    def get_asignado_por_nombre(self, obj):
        return obj.asignado_por.nombre_completo if obj.asignado_por else None


class AsignacionPermisoRevocarSerializer(serializers.Serializer):
    """Revocación manual (antes de que expire sola)."""

    confirmacion = serializers.BooleanField(write_only=True)

    def validate_confirmacion(self, value):
        if value is not True:
            raise serializers.ValidationError('Debe confirmar la revocación.')
        return value

    def validate(self, data):
        if not self.instance.activo:
            raise serializers.ValidationError('Este permiso ya fue revocado.')
        return data

    def save(self, **kwargs):
        request = self.context['request']
        self.instance.revocar(usuario=request.user)
        return self.instance
