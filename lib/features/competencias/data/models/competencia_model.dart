// lib/features/competencias/data/models/competencia_model.dart
import '../../domain/entities/competencia_entity.dart';
import 'rap_model.dart';

class CompetenciaModel extends CompetenciaEntity {
  const CompetenciaModel({
    required super.id,
    super.asignaturaId,
    super.asignaturaNombre,
    required super.codigo,
    required super.nombre,
    super.descripcion,
    required super.tipo,
    required super.tipoDisplay,
    super.esInduccion,
    super.induccionActiva,
    super.horasTrimestre,
    super.totalResultados,
    super.resultados,
    super.createdAt,
    super.updatedAt,
  });

  /// CompetenciaListSerializer: listado propio y anidado en
  /// `AsignaturaDetailSerializer.get_competencias`.
  factory CompetenciaModel.fromListJson(Map<String, dynamic> j) {
    return CompetenciaModel(
      id: j['id'] as int,
      asignaturaId: j['asignatura'] as int?,
      asignaturaNombre: j['asignatura_nombre'] as String?,
      codigo: j['codigo'] as String,
      nombre: j['nombre'] as String,
      tipo: CompetenciaTipo.fromValue(
        (j['tipo'] as String?) ?? 'PRINCIPAL',
      ),
      tipoDisplay: (j['tipo_display'] as String?) ?? '',
      esInduccion: (j['es_induccion'] as bool?) ?? false,
      induccionActiva: (j['induccion_activa'] as bool?) ?? true,
      totalResultados: (j['total_resultados'] as int?) ?? 0,
    );
  }

  factory CompetenciaModel.fromDetailJson(Map<String, dynamic> j) {
    return CompetenciaModel(
      id: j['id'] as int,
      asignaturaId: j['asignatura'] as int?,
      asignaturaNombre: j['asignatura_nombre'] as String?,
      codigo: j['codigo'] as String,
      nombre: j['nombre'] as String,
      descripcion: (j['descripcion'] as String?) ?? '',
      tipo: CompetenciaTipo.fromValue(
        (j['tipo'] as String?) ?? 'PRINCIPAL',
      ),
      tipoDisplay: (j['tipo_display'] as String?) ?? '',
      esInduccion: (j['es_induccion'] as bool?) ?? false,
      induccionActiva: (j['induccion_activa'] as bool?) ?? true,
      horasTrimestre: j['horas_trimestre_transversal'] as int?,
      resultados: (j['resultados'] as List?)
              ?.map((e) => RapModel.fromListJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      createdAt: j['created_at'] != null
          ? DateTime.tryParse(j['created_at'] as String)
          : null,
      updatedAt: j['updated_at'] != null
          ? DateTime.tryParse(j['updated_at'] as String)
          : null,
    );
  }
}
