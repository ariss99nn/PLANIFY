// lib/features/competencias/domain/repositories/competencia_repository.dart
import '../entities/competencia_entity.dart';
import '../../../../core/models/paginated_response.dart';

abstract class CompetenciaRepository {
  Future<PaginatedResponse<CompetenciaEntity>> list({
    String? search,
    String? tipo,
    int? asignatura,
    int page,
    int pageSize,
  });

  Future<CompetenciaEntity> get(int id);
  Future<CompetenciaEntity> createPrincipal(Map<String, dynamic> payload);
  Future<CompetenciaEntity> createTransversal(Map<String, dynamic> payload);
  Future<CompetenciaEntity> update(int id, Map<String, dynamic> payload);
  Future<void> delete(int id);
}
