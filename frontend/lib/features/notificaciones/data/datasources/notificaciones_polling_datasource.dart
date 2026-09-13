import 'dart:async';
import 'package:flutter/foundation.dart';
import '../../../../core/api/api_service.dart';
import '../models/notificacion_api_model.dart';

/// Reemplazo del antiguo WsAlertasDataSource (ws/alertas/).
///
/// CORRECCIÓN (jul/2026): el backend nunca implementó el servidor
/// WebSocket (Channels no estaba integrado — ver ASGI plano en
/// core/asgi.py) y el chat/notificaciones del sistema ya funciona
/// vía HTTP + Celery workers. En vez de armar toda la infraestructura
/// de Channels solo para esto, se optó por polling simple sobre el
/// endpoint REST GET /api/notificaciones/, que es consistente con el
/// resto de la arquitectura del proyecto (sin infra adicional).
class NotificacionesPollingDataSource {
  final String token;

  /// Intervalo entre cada poll. 15s es un balance razonable entre
  /// "casi tiempo real" y no saturar el backend con requests.
  final Duration intervalo;

  NotificacionesPollingDataSource({
    required this.token,
    this.intervalo = const Duration(seconds: 15),
  });

  Timer? _timer;
  bool _disposed = false;
  bool _consultando = false;
  int? _ultimoId;

  final _controller = StreamController<NotificacionApiModel>.broadcast();

  Stream<NotificacionApiModel> get mensajes => _controller.stream;

  void connect() {
    if (_disposed) return;
    if (token.isEmpty) {
      debugPrint('Notificaciones: token vacío, no se inicia polling');
      return;
    }
    _timer?.cancel();
    // Primer poll inmediato para establecer la línea base de IDs ya
    // existentes (no queremos "spamear" al usuario con notificaciones
    // viejas cada vez que abre la app).
    _poll(esBaseline: true);
    _timer = Timer.periodic(intervalo, (_) => _poll());
  }

  Future<void> _poll({bool esBaseline = false}) async {
    if (_disposed || _consultando) return;
    _consultando = true;
    try {
      final query = <String, String>{
        if (_ultimoId != null) 'desde_id': '$_ultimoId',
      };
      final data = await ApiService.get(
        '/notificaciones/',
        token: token,
        queryParams: query,
      ) as List<dynamic>;

      if (_disposed) return;

      if (data.isNotEmpty) {
        final modelos = data
            .map((e) => NotificacionApiModel.fromJson(e as Map<String, dynamic>))
            .toList();

        final maxId = modelos.map((m) => m.id ?? 0).reduce((a, b) => a > b ? a : b);
        if (_ultimoId == null || maxId > _ultimoId!) _ultimoId = maxId;

        // En el primer poll solo establecemos la línea base: no emitimos
        // el backlog completo como si fueran notificaciones nuevas.
        if (!esBaseline) {
          for (final m in modelos) {
            _controller.add(m);
          }
        }
      }

      if (esBaseline) {
        _controller.add(NotificacionApiModel.conexionExitosa());
      }
    } catch (e) {
      debugPrint('Notificaciones: error en poll: $e');
      if (esBaseline) _controller.addError(e);
    } finally {
      _consultando = false;
    }
  }

  void dispose() {
    _disposed = true;
    _timer?.cancel();
    _controller.close();
  }
}
