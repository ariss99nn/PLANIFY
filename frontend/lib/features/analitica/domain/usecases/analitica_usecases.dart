import '../entities/analitica_entities.dart';
import '../repositories/analitica_repository.dart';

class GetDashboardUseCase {
  final AnaliticaRepository _repository;
  const GetDashboardUseCase(this._repository);

  Future<DashboardEntity?> call() => _repository.getDashboard();
}

class GetSnapshotsUseCase {
  final AnaliticaRepository _repository;
  const GetSnapshotsUseCase(this._repository);

  Future<List<AnaliticaSnapshotEntity>> call({
    int limite = 30,
    int? programaId,
    DateTime? fechaDesde,
    DateTime? fechaHasta,
  }) =>
      _repository.getSnapshots(
        limite: limite,
        programaId: programaId,
        fechaDesde: fechaDesde,
        fechaHasta: fechaHasta,
      );
}

class GetAnalisisIAUseCase {
  final AnaliticaRepository _repository;
  const GetAnalisisIAUseCase(this._repository);

  Future<AnalisisIAEntity?> call({int dias = 14}) =>
      _repository.getAnalisisIA(dias: dias);
}

class GetAnalisisFiltradoUseCase {
  final AnaliticaRepository _repository;
  const GetAnalisisFiltradoUseCase(this._repository);

  Future<Map<String, dynamic>?> call({
    int? fichaId,
    int? docenteId,
    int? aulaId,
  }) =>
      _repository.getAnalisisFiltrado(
        fichaId: fichaId,
        docenteId: docenteId,
        aulaId: aulaId,
      );
}
