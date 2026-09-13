// lib/features/competencias/domain/repositories/asignatura_repository.dart
import '../entities/asignatura_entity.dart';
import '../../../../core/models/paginated_response.dart';

abstract class AsignaturaRepository {
  Future<PaginatedResponse<AsignaturaEntity>> list({
    String? search,
    String? tipo,
    String? estado,
    int? modulo,
    int page,
    int pageSize,
  });

  Future<AsignaturaEntity> get(int id);
  Future<AsignaturaEntity> create(Map<String, dynamic> payload);
  Future<AsignaturaEntity> update(int id, Map<String, dynamic> payload);
  Future<void> delete(int id);
}
