import 'package:flutter/foundation.dart';

import '../../domain/entities/analitica_entities.dart';
import '../../domain/usecases/analitica_usecases.dart';

class AnaliticaProvider extends ChangeNotifier {
  final GetDashboardUseCase  _getDashboard;
  final GetSnapshotsUseCase  _getSnapshots;
  final GetAnalisisIAUseCase _getAnalisisIA;
  final GetAnalisisFiltradoUseCase _getAnalisisFiltrado;

  AnaliticaProvider({
    required GetDashboardUseCase  getDashboard,
    required GetSnapshotsUseCase  getSnapshots,
    required GetAnalisisIAUseCase getAnalisisIA,
    required GetAnalisisFiltradoUseCase getAnalisisFiltrado,
  })  : _getDashboard = getDashboard,
        _getSnapshots = getSnapshots,
        _getAnalisisIA = getAnalisisIA,
        _getAnalisisFiltrado = getAnalisisFiltrado;

  // ── Dashboard state ──────────────────────────────────────────────────────
  DashboardEntity? dashboard;
  bool    dashboardLoading  = false;
  String? dashboardError;
  bool    sinSnapshot       = false;

  Future<void> cargarDashboard() async {
    dashboardLoading = true;
    dashboardError   = null;
    sinSnapshot      = false;
    notifyListeners();
    try {
      final data = await _getDashboard();
      dashboard   = data;
      sinSnapshot = data == null;
    } catch (e) {
      dashboardError = e.toString();
    } finally {
      dashboardLoading = false;
      notifyListeners();
    }
  }

  // ── Snapshots state ───────────────────────────────────────────────────────
  List<AnaliticaSnapshotEntity> snapshots = [];
  bool    snapshotsLoading = false;
  String? snapshotsError;

  Future<void> cargarSnapshots({
    int limite = 30,
    DateTime? fechaDesde,
    DateTime? fechaHasta,
  }) async {
    snapshotsLoading = true;
    snapshotsError   = null;
    notifyListeners();
    try {
      snapshots = await _getSnapshots(
        limite: limite,
        fechaDesde: fechaDesde,
        fechaHasta: fechaHasta,
      );
    } catch (e) {
      snapshotsError = e.toString();
    } finally {
      snapshotsLoading = false;
      notifyListeners();
    }
  }

  // ── Análisis filtrado (ficha / docente / aula) ───────────────────────────
  // MODIFICACIÓN (Módulo 6 - Analítica): antes no existía forma de
  // analizar por ficha/docente/ambiente -- los snapshots solo agregan a
  // nivel de programa.
  Map<String, dynamic>? analisisFiltrado;
  bool    analisisFiltradoLoading = false;
  String? analisisFiltradoError;

  Future<void> buscarAnalisisFiltrado({int? fichaId, int? docenteId, int? aulaId}) async {
    analisisFiltradoLoading = true;
    analisisFiltradoError   = null;
    analisisFiltrado        = null;
    notifyListeners();
    try {
      analisisFiltrado = await _getAnalisisFiltrado(
        fichaId: fichaId, docenteId: docenteId, aulaId: aulaId,
      );
      if (analisisFiltrado == null) {
        analisisFiltradoError = 'No se encontró ningún resultado.';
      }
    } catch (e) {
      analisisFiltradoError = e.toString();
    } finally {
      analisisFiltradoLoading = false;
      notifyListeners();
    }
  }

  void limpiarAnalisisFiltrado() {
    analisisFiltrado = null;
    analisisFiltradoError = null;
    notifyListeners();
  }

  // ── Análisis con IA ──────────────────────────────────────────────────────
  // MODIFICACIÓN (Módulo 6 - Analítica): antes esto no existía en absoluto
  // -- el LLM (Groq/Llama, ya integrado) solo se usaba al generar reportes
  // PDF/Excel desde el módulo Reportes.
  AnalisisIAEntity? analisisIA;
  bool    analisisIALoading = false;
  String? analisisIAError;
  bool    analisisIASinDatos = false;

  Future<void> cargarAnalisisIA({int dias = 14}) async {
    analisisIALoading  = true;
    analisisIAError    = null;
    analisisIASinDatos = false;
    notifyListeners();
    try {
      final data = await _getAnalisisIA(dias: dias);
      analisisIA         = data;
      analisisIASinDatos = data == null;
    } catch (e) {
      analisisIAError = e.toString();
    } finally {
      analisisIALoading = false;
      notifyListeners();
    }
  }
}
