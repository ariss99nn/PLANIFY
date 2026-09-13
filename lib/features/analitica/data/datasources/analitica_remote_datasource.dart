import '../../../../core/api/api_service.dart';
import '../../../../core/storage/token_storage.dart';
import '../models/analitica_model.dart';

abstract class AnaliticaRemoteDataSource {
  Future<DashboardModel?> getDashboard();
  Future<List<AnaliticaSnapshotModel>> getSnapshots({
    int limite = 30,
    int? programaId,
    DateTime? fechaDesde,
    DateTime? fechaHasta,
  });
  // MODIFICACIÓN (Módulo 6 - Analítica): antes no había forma de pedir
  // análisis con IA desde Analítica -- solo existía embebido en la
  // generación de reportes PDF/Excel.
  Future<AnalisisIAModel?> getAnalisisIA({int dias = 14});
  // MODIFICACIÓN (Módulo 6 - Analítica): análisis en vivo por ficha,
  // docente o aula -- los snapshots solo agregan por programa. Se
  // devuelve un Map crudo a propósito: la forma del payload es distinta
  // según el tipo (ficha/docente/aula) y no vale la pena modelar 3
  // entidades separadas para una vista de consulta puntual.
  Future<Map<String, dynamic>?> getAnalisisFiltrado({
    int? fichaId,
    int? docenteId,
    int? aulaId,
  });
}

class AnaliticaRemoteDataSourceImpl implements AnaliticaRemoteDataSource {
  static const _base = '/analitica';

  @override
  Future<DashboardModel?> getDashboard() async {
    final token = await TokenStorage.getAccessToken();
    final data  = await ApiService.get('$_base/', token: token);
    final map   = data as Map<String, dynamic>;
    if (map.containsKey('mensaje')) return null;
    return DashboardModel.fromJson(map);
  }

  @override
  Future<List<AnaliticaSnapshotModel>> getSnapshots({
    int limite = 30,
    int? programaId,
    DateTime? fechaDesde,
    DateTime? fechaHasta,
  }) async {
    final token  = await TokenStorage.getAccessToken();
    final params = <String, String>{
      'limite': limite.toString(),
      if (programaId != null) 'programa': programaId.toString(),
      if (fechaDesde != null) 'fecha_desde': _fmtIso(fechaDesde),
      if (fechaHasta != null) 'fecha_hasta': _fmtIso(fechaHasta),
    };
    final data = await ApiService.get(
      '$_base/snapshots/',
      token:       token,
      queryParams: params,
    );
    return (data as List<dynamic>)
        .map((e) => AnaliticaSnapshotModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  @override
  Future<AnalisisIAModel?> getAnalisisIA({int dias = 14}) async {
    final token = await TokenStorage.getAccessToken();
    final data  = await ApiService.get(
      '$_base/analisis-ia/',
      token:       token,
      queryParams: {'dias': dias.toString()},
    );
    final map = data as Map<String, dynamic>;
    if (map.containsKey('mensaje')) return null;
    return AnalisisIAModel.fromJson(map);
  }

  @override
  Future<Map<String, dynamic>?> getAnalisisFiltrado({
    int? fichaId,
    int? docenteId,
    int? aulaId,
  }) async {
    assert(
      [fichaId, docenteId, aulaId].where((v) => v != null).length == 1,
      'Debe indicar exactamente uno de: fichaId, docenteId, aulaId.',
    );
    final token = await TokenStorage.getAccessToken();
    final params = <String, String>{
      if (fichaId != null) 'ficha': fichaId.toString(),
      if (docenteId != null) 'docente': docenteId.toString(),
      if (aulaId != null) 'aula': aulaId.toString(),
    };
    final data = await ApiService.get(
      '$_base/analisis/',
      token:       token,
      queryParams: params,
    );
    return data as Map<String, dynamic>?;
  }

  static String _fmtIso(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';
}
