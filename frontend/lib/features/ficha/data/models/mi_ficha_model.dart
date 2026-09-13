// lib/features/ficha/data/models/mi_ficha_model.dart

import '../../domain/entities/mi_ficha_entity.dart';
import 'ficha_model.dart';

/// Solo responsable de mapear el JSON de GET /fichas/mi-ficha/ a
/// [MiFichaEntity]. El payload es un superset del de [FichaModel], así
/// que reutilizamos su parseo para todos los campos base de la ficha.
class MiFichaModel {
  static MiFichaEntity fromJson(Map<String, dynamic> json) {
    return MiFichaEntity(
      ficha: FichaModel.fromJson(json).toEntity(),
      competenciasTrimestre: (json['competencias_trimestre'] as List<dynamic>? ?? [])
          .map((e) => _moduloFromJson(e as Map<String, dynamic>))
          .toList(),
      competenciasTransversales: (json['competencias_transversales'] as List<dynamic>? ?? [])
          .map((e) => _transversalFromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }

  static ModuloCompetenciasEntity _moduloFromJson(Map<String, dynamic> json) {
    return ModuloCompetenciasEntity(
      modulo: json['modulo'] as String? ?? '',
      asignaturas: (json['asignaturas'] as List<dynamic>? ?? [])
          .map((e) => _asignaturaFromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }

  static AsignaturaCompetenciasEntity _asignaturaFromJson(Map<String, dynamic> json) {
    return AsignaturaCompetenciasEntity(
      nombre: json['nombre'] as String? ?? '',
      tipoDisplay: json['tipo_display'] as String? ?? '',
      competencias: (json['competencias'] as List<dynamic>? ?? [])
          .map((e) => _competenciaFromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }

  static CompetenciaEntity _competenciaFromJson(Map<String, dynamic> json) {
    return CompetenciaEntity(
      codigo: json['codigo'] as String? ?? '',
      nombre: json['nombre'] as String? ?? '',
      descripcion: json['descripcion'] as String? ?? '',
      raps: (json['raps'] as List<dynamic>? ?? []).map((r) => r as String).toList(),
    );
  }

  static CompetenciaTransversalEntity _transversalFromJson(Map<String, dynamic> json) {
    return CompetenciaTransversalEntity(
      codigo: json['codigo'] as String? ?? '',
      nombre: json['nombre'] as String? ?? '',
      descripcion: json['descripcion'] as String? ?? '',
      raps: (json['raps'] as List<dynamic>? ?? []).map((r) => r as String).toList(),
      esInduccion: json['es_induccion'] as bool? ?? false,
    );
  }
}
