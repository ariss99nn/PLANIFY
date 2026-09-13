// lib/features/ficha/presentation/providers/mi_ficha_provider.dart

import 'package:flutter/material.dart';

import '../../../../core/api/api_service.dart';
import '../../data/repositories_impl/ficha_repository_impl.dart';
import '../../domain/entities/mi_ficha_entity.dart';
import '../../domain/repositories/ficha_repository.dart';
import '../../domain/usecases/ficha/obtener_mi_ficha_usecase.dart';

enum MiFichaStatus { initial, loading, loaded, error }

/// Provider pequeño y de solo lectura, separado a propósito de
/// [FichaProvider] (que es el provider de gestión/CRUD para
/// coordinación). Este solo expone la ficha del estudiante autenticado.
class MiFichaProvider extends ChangeNotifier {
  final ObtenerMiFichaUseCase _obtenerMiFicha;

  MiFichaProvider({FichaRepository? repository})
      : _obtenerMiFicha = ObtenerMiFichaUseCase(
          repository ?? FichaRepositoryImpl(),
        );

  MiFichaStatus _status = MiFichaStatus.initial;
  MiFichaStatus get status => _status;

  MiFichaEntity? _miFicha;
  MiFichaEntity? get miFicha => _miFicha;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Future<void> cargar() async {
    _status = MiFichaStatus.loading;
    _errorMessage = null;
    notifyListeners();

    try {
      _miFicha = await _obtenerMiFicha();
      _status = MiFichaStatus.loaded;
    } catch (e) {
      _status = MiFichaStatus.error;
      _errorMessage = _friendlyError(e);
    }
    notifyListeners();
  }

  String _friendlyError(Object e) {
    if (e is ApiException) return e.message;
    return 'No se pudo cargar tu ficha. Intenta de nuevo.';
  }
}
