import '../../domain/entities/analitica_entities.dart';
import '../../domain/repositories/analitica_repository.dart';
import '../datasources/analitica_remote_datasource.dart';

class AnaliticaRepositoryImpl implements AnaliticaRepository {
  final AnaliticaRemoteDataSource _dataSource;
  const AnaliticaRepositoryImpl(this._dataSource);

  @override
  Future<DashboardEntity?> getDashboard() async {
    final model = await _dataSource.getDashboard();
    return model?.toEntity();
  }

  @override
  Future<List<AnaliticaSnapshotEntity>> getSnapshots({
    int limite = 30,
    int? programaId,
    DateTime? fechaDesde,
    DateTime? fechaHasta,
  }) async {
    final models = await _dataSource.getSnapshots(
      limite:     limite,
      programaId: programaId,
      fechaDesde: fechaDesde,
      fechaHasta: fechaHasta,
    );
    return models.map((m) => m.toEntity()).toList();
  }

  @override
  Future<AnalisisIAEntity?> getAnalisisIA({int dias = 14}) async {
    final model = await _dataSource.getAnalisisIA(dias: dias);
    return model?.toEntity();
  }

  @override
  Future<Map<String, dynamic>?> getAnalisisFiltrado({
    int? fichaId,
    int? docenteId,
    int? aulaId,
  }) {
    return _dataSource.getAnalisisFiltrado(
      fichaId: fichaId,
      docenteId: docenteId,
      aulaId: aulaId,
    );
  }
}
