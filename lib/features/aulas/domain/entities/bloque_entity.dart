// lib/features/aulas/domain/entities/bloque_entity.dart

class BloqueEntity {
  final int id;
  final String nombre;
  final String codigo;
  final int pisos;
  final int capacidadMaxima;
  final String estado;
  final String estadoDisplay;
  final String? imagenUrl;
  final String? siguienteCodigoAula;

  const BloqueEntity({
    required this.id,
    required this.nombre,
    required this.codigo,
    required this.pisos,
    required this.capacidadMaxima,
    required this.estado,
    required this.estadoDisplay,
    this.imagenUrl,
    this.siguienteCodigoAula,
  });
}

class BloqueDetalleEntity {
  final int id;
  final String nombre;
  final String codigo;
  final int pisos;
  final int capacidadMaxima;
  final String estado;
  final String estadoDisplay;
  final String descripcion;
  final String? imagenUrl;
  final int? totalAulas;
  final String? siguienteCodigoAula;

  const BloqueDetalleEntity({
    required this.id,
    required this.nombre,
    required this.codigo,
    required this.pisos,
    required this.capacidadMaxima,
    required this.estado,
    required this.estadoDisplay,
    required this.descripcion,
    this.imagenUrl,
    this.totalAulas,
    this.siguienteCodigoAula,
  });
}

class BloqueResumenEntity {
  final int id;
  final String nombre;
  final String codigo;
  final int pisos;
  final int capacidadMaxima;
  final String estado;
  final String estadoDisplay;
  final String? imagenUrl;
  final String? siguienteCodigoAula;

  const BloqueResumenEntity({
    required this.id,
    required this.nombre,
    required this.codigo,
    required this.pisos,
    required this.capacidadMaxima,
    required this.estado,
    required this.estadoDisplay,
    this.imagenUrl,
    this.siguienteCodigoAula,
  });
}
