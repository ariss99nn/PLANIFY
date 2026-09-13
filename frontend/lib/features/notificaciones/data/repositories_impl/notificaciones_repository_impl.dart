import 'dart:async';
import '../../domain/entities/notificacion_entity.dart';
import '../../domain/repositories/notificaciones_repository.dart';
import '../datasources/notificaciones_polling_datasource.dart';

class NotificacionesRepositoryImpl implements NotificacionesRepository {
  NotificacionesPollingDataSource _datasource;

  NotificacionesRepositoryImpl({required String token})
      : _datasource = NotificacionesPollingDataSource(token: token);

  @override
  Stream<NotificacionEntity> get mensajes =>
      _datasource.mensajes.map((m) => m.toEntity());

  @override
  void connect() => _datasource.connect();

  @override
  void reconnect(String newToken) {
    _datasource.dispose();
    _datasource = NotificacionesPollingDataSource(token: newToken);
    _datasource.connect();
  }

  @override
  void dispose() => _datasource.dispose();
}
