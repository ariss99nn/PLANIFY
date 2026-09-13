// lib/features/aulas/data/models/bloque_model.dart

import '../../domain/entities/bloque_entity.dart';

class BloqueModel {
  final int id;
  final String nombre;
  final String codigo;
  final int pisos;
  final int capacidadMaxima;
  final String estado;
  final String estadoDisplay;
  final String? imagenUrl;
  final String? siguienteCodigoAula;

  const BloqueModel({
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

  factory BloqueModel.fromJson(Map<String, dynamic> json) => BloqueModel(
        id:                  json['id'] as int,
        nombre:              json['nombre'] as String,
        codigo:              json['codigo'] as String? ?? '',
        pisos:               json['pisos'] as int,
        capacidadMaxima:     json['capacidad_maxima'] as int,
        estado:              json['estado'] as String? ?? 'ACT',
        estadoDisplay:       json['estado_display'] as String? ?? '',
        imagenUrl:           json['imagen'] as String?,
        siguienteCodigoAula: json['siguiente_codigo_aula'] as String?,
      );

  BloqueEntity toEntity() => BloqueEntity(
        id:                  id,
        nombre:              nombre,
        codigo:              codigo,
        pisos:               pisos,
        capacidadMaxima:     capacidadMaxima,
        estado:              estado,
        estadoDisplay:       estadoDisplay,
        imagenUrl:           imagenUrl,
        siguienteCodigoAula: siguienteCodigoAula,
      );
}

class BloqueDetalleModel {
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

  const BloqueDetalleModel({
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

  factory BloqueDetalleModel.fromJson(Map<String, dynamic> json) => BloqueDetalleModel(
        id:                  json['id'] as int,
        nombre:              json['nombre'] as String,
        codigo:              json['codigo'] as String? ?? '',
        pisos:               json['pisos'] as int,
        capacidadMaxima:     json['capacidad_maxima'] as int,
        estado:              json['estado'] as String? ?? 'ACT',
        estadoDisplay:       json['estado_display'] as String? ?? '',
        descripcion:         json['descripcion'] as String? ?? '',
        imagenUrl:           json['imagen'] as String?,
        totalAulas:          json['total_aulas'] as int?,
        siguienteCodigoAula: json['siguiente_codigo_aula'] as String?,
      );

  BloqueDetalleEntity toEntity() => BloqueDetalleEntity(
        id:                  id,
        nombre:              nombre,
        codigo:              codigo,
        pisos:               pisos,
        capacidadMaxima:     capacidadMaxima,
        estado:              estado,
        estadoDisplay:       estadoDisplay,
        descripcion:         descripcion,
        imagenUrl:           imagenUrl,
        totalAulas:          totalAulas,
        siguienteCodigoAula: siguienteCodigoAula,
      );
}

class BloqueResumenModel {
  final int id;
  final String nombre;
  final String codigo;
  final int pisos;
  final int capacidadMaxima;
  final String estado;
  final String estadoDisplay;
  final String? imagenUrl;
  final String? siguienteCodigoAula;

  const BloqueResumenModel({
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

  factory BloqueResumenModel.fromJson(Map<String, dynamic> json) => BloqueResumenModel(
        id:                  json['id'] as int,
        nombre:              json['nombre'] as String,
        codigo:              json['codigo'] as String? ?? '',
        pisos:               json['pisos'] as int,
        capacidadMaxima:     json['capacidad_maxima'] as int,
        estado:              json['estado'] as String? ?? 'ACT',
        estadoDisplay:       json['estado_display'] as String? ?? '',
        imagenUrl:           json['imagen'] as String?,
        siguienteCodigoAula: json['siguiente_codigo_aula'] as String?,
      );

  BloqueResumenEntity toEntity() => BloqueResumenEntity(
        id:                  id,
        nombre:              nombre,
        codigo:              codigo,
        pisos:               pisos,
        capacidadMaxima:     capacidadMaxima,
        estado:              estado,
        estadoDisplay:       estadoDisplay,
        imagenUrl:           imagenUrl,
        siguienteCodigoAula: siguienteCodigoAula,
      );
}
