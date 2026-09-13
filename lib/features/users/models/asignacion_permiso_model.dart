// lib/features/users/models/asignacion_permiso_model.dart

/// Un permiso curado (User.Meta.permissions) que se puede asignar desde
/// el panel -- viene de GET /api/users/permisos-disponibles/.
class PermisoDisponibleModel {
  final int    id;
  final String codename;
  final String nombre;

  const PermisoDisponibleModel({
    required this.id,
    required this.codename,
    required this.nombre,
  });

  factory PermisoDisponibleModel.fromJson(Map<String, dynamic> json) {
    return PermisoDisponibleModel(
      id:       json['id']       as int,
      codename: json['codename'] as String,
      nombre:   json['name']     as String,
    );
  }
}

/// Una asignación individual y temporal de un permiso a un usuario --
/// GET/POST /api/users/permisos-temporales/.
class AsignacionPermisoModel {
  final int       id;
  final int       usuarioId;
  final String    usuarioNombre;
  final String    usuarioEmail;
  final int       permisoId;
  final String    permisoNombre;
  final String    permisoCodename;
  final String    motivo;
  final int?      asignadoPorId;
  final String?   asignadoPorNombre;
  final DateTime  fechaAsignacion;
  final DateTime  fechaExpiracion;
  final bool      activo;
  final bool      estaVigente;
  final DateTime? revocadoEn;

  const AsignacionPermisoModel({
    required this.id,
    required this.usuarioId,
    required this.usuarioNombre,
    required this.usuarioEmail,
    required this.permisoId,
    required this.permisoNombre,
    required this.permisoCodename,
    required this.motivo,
    this.asignadoPorId,
    this.asignadoPorNombre,
    required this.fechaAsignacion,
    required this.fechaExpiracion,
    required this.activo,
    required this.estaVigente,
    this.revocadoEn,
  });

  factory AsignacionPermisoModel.fromJson(Map<String, dynamic> json) {
    return AsignacionPermisoModel(
      id:                json['id']                 as int,
      usuarioId:         json['usuario']             as int,
      usuarioNombre:     json['usuario_nombre']      as String? ?? '',
      usuarioEmail:      json['usuario_email']       as String? ?? '',
      permisoId:         json['permiso']             as int,
      permisoNombre:     json['permiso_nombre']      as String? ?? '',
      permisoCodename:   json['permiso_codename']    as String? ?? '',
      motivo:            json['motivo']              as String? ?? '',
      asignadoPorId:     json['asignado_por']        as int?,
      asignadoPorNombre: json['asignado_por_nombre'] as String?,
      fechaAsignacion:   DateTime.parse(json['fecha_asignacion'] as String),
      fechaExpiracion:   DateTime.parse(json['fecha_expiracion'] as String),
      activo:            json['activo']              as bool,
      estaVigente:       json['esta_vigente']         as bool,
      revocadoEn: json['revocado_en'] != null
          ? DateTime.parse(json['revocado_en'] as String)
          : null,
    );
  }
}
