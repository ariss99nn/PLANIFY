import '../../domain/entities/notificacion_entity.dart';

/// Reemplaza al antiguo WsMensajeModel. Misma forma final
/// (NotificacionEntity) para no tener que tocar el provider ni el
/// usecase — solo cambia de dónde viene el dato (HTTP polling en vez
/// de un mensaje de WebSocket).
class NotificacionApiModel {
  final TipoNotificacion tipo;
  final String? descripcion;
  final String? fecha;
  final int? id;
  final String? tipoAlerta;
  final int? bloqueId;
  final String? mensaje;

  const NotificacionApiModel({
    required this.tipo,
    this.descripcion,
    this.fecha,
    this.id,
    this.tipoAlerta,
    this.bloqueId,
    this.mensaje,
  });

  factory NotificacionApiModel.fromJson(Map<String, dynamic> json) {
    final raw = json['tipo_notificacion'] as String? ?? '';
    final tipo = TipoNotificacion.values.firstWhere(
      (e) => e.name == raw,
      orElse: () => TipoNotificacion.alerta_nueva,
    );
    return NotificacionApiModel(
      tipo:        tipo,
      descripcion: json['descripcion'] as String?,
      fecha:       json['fecha_creacion'] as String?,
      id:          json['id'] as int?,
      tipoAlerta:  json['tipo_alerta'] as String?,
      bloqueId:    json['bloque_id'] as int?,
      mensaje:     json['mensaje'] as String?,
    );
  }

  /// Evento sintético local: se emite tras el primer poll exitoso para
  /// que el provider marque `conectado = true`, tal como antes lo hacía
  /// el servidor al aceptar la conexión WebSocket.
  factory NotificacionApiModel.conexionExitosa() =>
      const NotificacionApiModel(tipo: TipoNotificacion.conexion);

  NotificacionEntity toEntity() => NotificacionEntity(
        tipo:        tipo,
        descripcion: descripcion,
        fecha:       fecha,
        id:          id,
        tipoAlerta:  tipoAlerta,
        bloqueId:    bloqueId,
        mensaje:     mensaje,
      );
}
