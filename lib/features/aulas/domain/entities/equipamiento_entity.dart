// lib/features/aulas/domain/entities/equipamiento_entity.dart

class EquipamientoEntity {
  final int id;
  final String nombre;
  final int cantidad;
  final String estado;
  final String estadoDisplay;
  final String? imagenUrl;

  const EquipamientoEntity({
    required this.id,
    required this.nombre,
    required this.cantidad,
    required this.estado,
    required this.estadoDisplay,
    this.imagenUrl,
  });
}

class EquipamientoDetalleEntity {
  final int id;
  final String nombre;
  final String descripcion;
  final int cantidad;
  final String? numeroSerie;
  final String? fechaAdquisicion;
  final String estado;
  final String estadoDisplay;
  final String? imagenUrl;
  final int totalAulas;

  const EquipamientoDetalleEntity({
    required this.id,
    required this.nombre,
    required this.descripcion,
    required this.cantidad,
    required this.estado,
    required this.estadoDisplay,
    this.numeroSerie,
    this.fechaAdquisicion,
    this.imagenUrl,
    this.totalAulas = 0,
  });
}

class EquipamientoResumenEntity {
  final int id;
  final String nombre;
  final int cantidad;
  final String estado;
  final String estadoDisplay;
  final String? imagenUrl;

  const EquipamientoResumenEntity({
    required this.id,
    required this.nombre,
    required this.cantidad,
    required this.estado,
    required this.estadoDisplay,
    this.imagenUrl,
  });
}