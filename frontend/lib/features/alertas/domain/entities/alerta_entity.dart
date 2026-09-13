import 'package:equatable/equatable.dart';

enum TipoAlerta {
  conflicto,
  disponibilidad,
  docenteSobrecargado,
  aulaMantenimiento,
  equipamientoDanado,
  fichaSinPlan,
  planSinDocente,
  fichaSinHorario,
  sistema,
  otra,
  desconocido,
}

enum FormatoAlerta { email, sms, app, desconocido }

enum EstadoAlerta { pendiente, enviada, leida, desconocido }

enum PrioridadAlerta { alta, media, baja }

enum OrigenAlerta { automatica, manual, desconocido }

class AlertaEntity extends Equatable {
  final int id;
  final TipoAlerta tipo;
  final String tipoDisplay;
  final EstadoAlerta estado;
  final String estadoDisplay;
  final FormatoAlerta formatoAlerta;
  final String formatoDisplay;
  final PrioridadAlerta prioridad;
  final String prioridadDisplay;
  final OrigenAlerta origen;
  final String moduloOrigen;
  final String descripcion;
  final int? destinatarioId;
  final String? destinatarioNombre;
  final int? bloqueOrigen;
  final DateTime fechaCreacion;
  final DateTime? fechaLectura;

  const AlertaEntity({
    required this.id,
    required this.tipo,
    required this.tipoDisplay,
    required this.estado,
    required this.estadoDisplay,
    required this.formatoAlerta,
    required this.formatoDisplay,
    this.prioridad = PrioridadAlerta.media,
    this.prioridadDisplay = 'Media',
    this.origen = OrigenAlerta.automatica,
    this.moduloOrigen = '',
    required this.descripcion,
    this.destinatarioId,
    this.destinatarioNombre,
    this.bloqueOrigen,
    required this.fechaCreacion,
    this.fechaLectura,
  });

  // ── Lógica de negocio ───────────────────────────────────────────────────

  /// True si la alerta ya fue leída.
  bool get isLeida => estado == EstadoAlerta.leida;

  /// True si [userId] es el destinatario de esta alerta.
  /// Usado para decidir si el usuario actual puede marcarla como leída.
  bool esDe(int userId) => destinatarioId == userId;

  /// True si esta alerta la generó el motor de reglas automáticas y no
  /// una persona. La gran mayoría del sistema debería devolver true aquí;
  /// false solo aplica a casos fortuitos creados manualmente por gestión.
  bool get esAutomatica => origen == OrigenAlerta.automatica;

  /// True si requiere atención urgente (prioridad alta y sin leer).
  bool get esUrgente => prioridad == PrioridadAlerta.alta && !isLeida;

  // ── Inmutabilidad ───────────────────────────────────────────────────────

  AlertaEntity copyWith({
    int? id,
    TipoAlerta? tipo,
    String? tipoDisplay,
    EstadoAlerta? estado,
    String? estadoDisplay,
    FormatoAlerta? formatoAlerta,
    String? formatoDisplay,
    PrioridadAlerta? prioridad,
    String? prioridadDisplay,
    OrigenAlerta? origen,
    String? moduloOrigen,
    String? descripcion,
    int? destinatarioId,
    String? destinatarioNombre,
    int? bloqueOrigen,
    DateTime? fechaCreacion,
    DateTime? fechaLectura,
  }) {
    return AlertaEntity(
      id: id ?? this.id,
      tipo: tipo ?? this.tipo,
      tipoDisplay: tipoDisplay ?? this.tipoDisplay,
      estado: estado ?? this.estado,
      estadoDisplay: estadoDisplay ?? this.estadoDisplay,
      formatoAlerta: formatoAlerta ?? this.formatoAlerta,
      formatoDisplay: formatoDisplay ?? this.formatoDisplay,
      prioridad: prioridad ?? this.prioridad,
      prioridadDisplay: prioridadDisplay ?? this.prioridadDisplay,
      origen: origen ?? this.origen,
      moduloOrigen: moduloOrigen ?? this.moduloOrigen,
      descripcion: descripcion ?? this.descripcion,
      destinatarioId: destinatarioId ?? this.destinatarioId,
      destinatarioNombre: destinatarioNombre ?? this.destinatarioNombre,
      bloqueOrigen: bloqueOrigen ?? this.bloqueOrigen,
      fechaCreacion: fechaCreacion ?? this.fechaCreacion,
      fechaLectura: fechaLectura ?? this.fechaLectura,
    );
  }

  @override
  List<Object?> get props => [
        id,
        tipo,
        tipoDisplay,
        estado,
        estadoDisplay,
        formatoAlerta,
        formatoDisplay,
        prioridad,
        prioridadDisplay,
        origen,
        moduloOrigen,
        descripcion,
        destinatarioId,
        destinatarioNombre,
        bloqueOrigen,
        fechaCreacion,
        fechaLectura,
      ];
}
