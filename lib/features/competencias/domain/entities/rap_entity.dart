// lib/features/competencias/domain/entities/rap_entity.dart

/// Entidad de dominio para Resultado de Aprendizaje (RAP), coincide con
/// RAPListSerializer / RAPDetailSerializer del backend.
///
/// Igual que `AsignaturaEntity` y `CompetenciaEntity`, una sola clase
/// cubre listado, detalle y el uso anidado dentro de
/// `CompetenciaEntity.resultados` (que solo trae `codigo`/`descripcion`,
/// como en RAPListSerializer).
class RapEntity {
  final int id;
  final int? competenciaId;
  final String? competenciaNombre;
  final String? competenciaCodigo;
  final String? competenciaTipo;
  final String codigo;
  final String descripcion;
  final String criteriosEvaluacion;
  final DateTime? createdAt;
  final DateTime? updatedAt;

  const RapEntity({
    required this.id,
    this.competenciaId,
    this.competenciaNombre,
    this.competenciaCodigo,
    this.competenciaTipo,
    required this.codigo,
    required this.descripcion,
    this.criteriosEvaluacion = '',
    this.createdAt,
    this.updatedAt,
  });
}
