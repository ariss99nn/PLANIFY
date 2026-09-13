// lib/features/competencias/data/models/rap_model.dart
import '../../domain/entities/rap_entity.dart';

class RapModel extends RapEntity {
  const RapModel({
    required super.id,
    super.competenciaId,
    super.competenciaNombre,
    super.competenciaCodigo,
    super.competenciaTipo,
    required super.codigo,
    required super.descripcion,
    super.criteriosEvaluacion,
    super.createdAt,
    super.updatedAt,
  });

  /// RAPListSerializer: usado en el listado propio de RAP y anidado en
  /// `CompetenciaDetailSerializer.get_resultados`.
  factory RapModel.fromListJson(Map<String, dynamic> j) {
    return RapModel(
      id: j['id'] as int,
      competenciaNombre: j['competencia_nombre'] as String?,
      codigo: j['codigo'] as String,
      descripcion: j['descripcion'] as String,
    );
  }

  /// RAPDetailSerializer: trae la competencia completa embebida (no solo
  /// el nombre), aplanada aquí en campos sueltos para no forzar a las
  /// pantallas a navegar un objeto anidado por una sola vez de uso.
  factory RapModel.fromDetailJson(Map<String, dynamic> j) {
    final comp = j['competencia'] as Map<String, dynamic>?;
    return RapModel(
      id: j['id'] as int,
      competenciaId: comp?['id'] as int?,
      competenciaNombre: comp?['nombre'] as String?,
      competenciaCodigo: comp?['codigo'] as String?,
      competenciaTipo: comp?['tipo'] as String?,
      codigo: j['codigo'] as String,
      descripcion: j['descripcion'] as String,
      criteriosEvaluacion: (j['criterios_evaluacion'] as String?) ?? '',
      createdAt: j['created_at'] != null
          ? DateTime.tryParse(j['created_at'] as String)
          : null,
      updatedAt: j['updated_at'] != null
          ? DateTime.tryParse(j['updated_at'] as String)
          : null,
    );
  }
}
