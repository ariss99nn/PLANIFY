import '../entities/analitica_entities.dart';

abstract class AnaliticaRepository {
  Future<DashboardEntity?> getDashboard();
  Future<List<AnaliticaSnapshotEntity>> getSnapshots({
    int limite = 30,
    int? programaId,
    DateTime? fechaDesde,
    DateTime? fechaHasta,
  });

  // MODIFICACIÓN (Módulo 6 - Analítica): análisis narrativo con IA.
  Future<AnalisisIAEntity?> getAnalisisIA({int dias = 14});

  // MODIFICACIÓN (Módulo 6 - Analítica): análisis en vivo por ficha,
  // docente o aula.
  Future<Map<String, dynamic>?> getAnalisisFiltrado({
    int? fichaId,
    int? docenteId,
    int? aulaId,
  });
}
