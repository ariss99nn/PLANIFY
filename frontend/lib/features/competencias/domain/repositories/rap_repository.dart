// lib/features/competencias/domain/repositories/rap_repository.dart
import '../entities/rap_entity.dart';
import '../../../../core/models/paginated_response.dart';

abstract class RapRepository {
  Future<PaginatedResponse<RapEntity>> list({
    String? search,
    int? competencia,
    int page,
    int pageSize,
  });

  Future<RapEntity> get(int id);
  Future<RapEntity> create(Map<String, dynamic> payload);
  Future<RapEntity> update(int id, Map<String, dynamic> payload);
  Future<void> delete(int id);
}
