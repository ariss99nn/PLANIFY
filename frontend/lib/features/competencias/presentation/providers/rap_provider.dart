import 'package:flutter/foundation.dart';

import '../../domain/entities/rap_entity.dart';
import '../../data/repositories_impl/rap_repository_impl.dart';
import '../../domain/repositories/rap_repository.dart';
import '../../domain/usecases/competencia_usecases.dart';
import '../../../../core/models/paginated_response.dart';
import '../../../../core/api/api_service.dart';

class RapProvider extends ChangeNotifier {
  late final ListRapsUseCase _list;
  late final GetRapUseCase _get;
  late final CreateRapUseCase _create;
  late final UpdateRapUseCase _update;
  late final DeleteRapUseCase _delete;

  RapProvider({RapRepository? repo}) {
    final repository = repo ?? const RapRepositoryImpl();
    _list = ListRapsUseCase(repository);
    _get = GetRapUseCase(repository);
    _create = CreateRapUseCase(repository);
    _update = UpdateRapUseCase(repository);
    _delete = DeleteRapUseCase(repository);
  }

  List<RapEntity> _items     = [];
  bool          _isLoading = false;
  String?       _error;
  int           _page      = 1;
  int           _total     = 0;
  bool          _hasNext   = false;
  bool          _hasPrev   = false;

  String _search        = '';
  int?   _competenciaId;

  RapEntity? _detail;
  bool     _isLoadingDetail = false;
  String?  _detailError;

  bool    _isSaving   = false;
  bool    _isDeleting = false;
  String? _saveError;

  List<RapEntity> get items => _items;
  bool          get isLoading       => _isLoading;
  String?       get error           => _error;
  int           get currentPage     => _page;
  int           get totalCount      => _total;
  bool          get hasNext         => _hasNext;
  bool          get hasPrevious     => _hasPrev;
  String        get search          => _search;
  int?          get competenciaId   => _competenciaId;
  RapEntity?      get detail          => _detail;
  bool          get isLoadingDetail => _isLoadingDetail;
  String?       get detailError     => _detailError;
  bool          get isSaving        => _isSaving;
  bool          get isDeleting      => _isDeleting;
  String?       get saveError       => _saveError;

  Future<void> loadPage({int page = 1}) async {
    _isLoading = true;
    _error     = null;
    _page      = page;
    notifyListeners();

    try {
      final PaginatedResponse<RapEntity> res = await _list(
        search:      _search,
        competencia: _competenciaId,
        page:        page,
      );
      _items   = res.results;
      _total   = res.count;
      _hasNext = res.hasNext;
      _hasPrev = res.hasPrevious;
    } on ApiException catch (e) {
      _error = e.message;
    } catch (_) {
      _error = 'Error de conexión. Verifica tu red.';
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  void setSearch(String v)      { _search        = v; loadPage(); }
  void setCompetenciaId(int? v) { _competenciaId = v; loadPage(); }

  void clearFilters() {
    _search        = '';
    _competenciaId = null;
    loadPage();
  }

  void nextPage()     { if (_hasNext) loadPage(page: _page + 1); }
  void previousPage() { if (_hasPrev) loadPage(page: _page - 1); }

  Future<void> loadDetail(int id) async {
    _isLoadingDetail = true;
    _detailError     = null;
    _detail          = null;
    notifyListeners();

    try {
      _detail = await _get(id);
    } on ApiException catch (e) {
      _detailError = e.message;
    } catch (_) {
      _detailError = 'Error de conexión.';
    } finally {
      _isLoadingDetail = false;
      notifyListeners();
    }
  }

  Future<RapEntity?> create(Map<String, dynamic> payload) async {
    _isSaving  = true;
    _saveError = null;
    notifyListeners();
    try {
      final item = await _create(payload);
      await loadPage();
      return item;
    } on ApiException catch (e) {
      _saveError = e.message;
      return null;
    } catch (_) {
      _saveError = 'Error de conexión.';
      return null;
    } finally {
      _isSaving = false;
      notifyListeners();
    }
  }

  Future<RapEntity?> update(int id, Map<String, dynamic> payload) async {
    _isSaving  = true;
    _saveError = null;
    notifyListeners();
    try {
      final item = await _update(id, payload);
      _detail = item;
      await loadPage(page: _page);
      return item;
    } on ApiException catch (e) {
      _saveError = e.message;
      return null;
    } catch (_) {
      _saveError = 'Error de conexión.';
      return null;
    } finally {
      _isSaving = false;
      notifyListeners();
    }
  }

  Future<String?> delete(int id) async {
    _isDeleting = true;
    notifyListeners();
    try {
      await _delete(id);
      _items.removeWhere((e) => e.id == id);
      _total = (_total - 1).clamp(0, 9999);
      notifyListeners();
      return null;
    } on ApiException catch (e) {
      return e.message;
    } catch (_) {
      return 'Error de conexión al eliminar.';
    } finally {
      _isDeleting = false;
      notifyListeners();
    }
  }

  void clearSaveError() {
    _saveError = null;
    notifyListeners();
  }
}
