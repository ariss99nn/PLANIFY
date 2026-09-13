// lib/features/competencias/domain/usecases/competencia_usecases.dart
//
// MODIFICACIÓN (Módulo 8 - Competencias, refactor Clean Architecture):
// antes de esto, los providers llamaban directamente al repository (sin
// capa de casos de uso), a diferencia de `programa`/`docentes`. Se agrega
// esta capa siguiendo la misma convención de `docente_usecases.dart`: un
// solo archivo con una clase por operación, agrupadas por sub-recurso.

import '../../../../core/models/paginated_response.dart';
import '../entities/asignatura_entity.dart';
import '../entities/competencia_entity.dart';
import '../entities/rap_entity.dart';
import '../repositories/asignatura_repository.dart';
import '../repositories/competencia_repository.dart';
import '../repositories/rap_repository.dart';

// ── Asignaturas ──────────────────────────────────────────────────────────

class ListAsignaturasUseCase {
  final AsignaturaRepository _repo;
  const ListAsignaturasUseCase(this._repo);

  Future<PaginatedResponse<AsignaturaEntity>> call({
    String? search,
    String? tipo,
    String? estado,
    int? modulo,
    int page = 1,
    int pageSize = 20,
  }) =>
      _repo.list(
        search: search,
        tipo: tipo,
        estado: estado,
        modulo: modulo,
        page: page,
        pageSize: pageSize,
      );
}

class GetAsignaturaUseCase {
  final AsignaturaRepository _repo;
  const GetAsignaturaUseCase(this._repo);

  Future<AsignaturaEntity> call(int id) => _repo.get(id);
}

class CreateAsignaturaUseCase {
  final AsignaturaRepository _repo;
  const CreateAsignaturaUseCase(this._repo);

  Future<AsignaturaEntity> call(Map<String, dynamic> payload) =>
      _repo.create(payload);
}

class UpdateAsignaturaUseCase {
  final AsignaturaRepository _repo;
  const UpdateAsignaturaUseCase(this._repo);

  Future<AsignaturaEntity> call(int id, Map<String, dynamic> payload) =>
      _repo.update(id, payload);
}

class DeleteAsignaturaUseCase {
  final AsignaturaRepository _repo;
  const DeleteAsignaturaUseCase(this._repo);

  Future<void> call(int id) => _repo.delete(id);
}

// ── Competencias ─────────────────────────────────────────────────────────

class ListCompetenciasUseCase {
  final CompetenciaRepository _repo;
  const ListCompetenciasUseCase(this._repo);

  Future<PaginatedResponse<CompetenciaEntity>> call({
    String? search,
    String? tipo,
    int? asignatura,
    int page = 1,
    int pageSize = 20,
  }) =>
      _repo.list(
        search: search,
        tipo: tipo,
        asignatura: asignatura,
        page: page,
        pageSize: pageSize,
      );
}

class GetCompetenciaUseCase {
  final CompetenciaRepository _repo;
  const GetCompetenciaUseCase(this._repo);

  Future<CompetenciaEntity> call(int id) => _repo.get(id);
}

class CreateCompetenciaPrincipalUseCase {
  final CompetenciaRepository _repo;
  const CreateCompetenciaPrincipalUseCase(this._repo);

  Future<CompetenciaEntity> call(Map<String, dynamic> payload) =>
      _repo.createPrincipal(payload);
}

class CreateCompetenciaTransversalUseCase {
  final CompetenciaRepository _repo;
  const CreateCompetenciaTransversalUseCase(this._repo);

  Future<CompetenciaEntity> call(Map<String, dynamic> payload) =>
      _repo.createTransversal(payload);
}

class UpdateCompetenciaUseCase {
  final CompetenciaRepository _repo;
  const UpdateCompetenciaUseCase(this._repo);

  Future<CompetenciaEntity> call(int id, Map<String, dynamic> payload) =>
      _repo.update(id, payload);
}

class DeleteCompetenciaUseCase {
  final CompetenciaRepository _repo;
  const DeleteCompetenciaUseCase(this._repo);

  Future<void> call(int id) => _repo.delete(id);
}

// ── RAPs ─────────────────────────────────────────────────────────────────

class ListRapsUseCase {
  final RapRepository _repo;
  const ListRapsUseCase(this._repo);

  Future<PaginatedResponse<RapEntity>> call({
    String? search,
    int? competencia,
    int page = 1,
    int pageSize = 20,
  }) =>
      _repo.list(
        search: search,
        competencia: competencia,
        page: page,
        pageSize: pageSize,
      );
}

class GetRapUseCase {
  final RapRepository _repo;
  const GetRapUseCase(this._repo);

  Future<RapEntity> call(int id) => _repo.get(id);
}

class CreateRapUseCase {
  final RapRepository _repo;
  const CreateRapUseCase(this._repo);

  Future<RapEntity> call(Map<String, dynamic> payload) =>
      _repo.create(payload);
}

class UpdateRapUseCase {
  final RapRepository _repo;
  const UpdateRapUseCase(this._repo);

  Future<RapEntity> call(int id, Map<String, dynamic> payload) =>
      _repo.update(id, payload);
}

class DeleteRapUseCase {
  final RapRepository _repo;
  const DeleteRapUseCase(this._repo);

  Future<void> call(int id) => _repo.delete(id);
}
