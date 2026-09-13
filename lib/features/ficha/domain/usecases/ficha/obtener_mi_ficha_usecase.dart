// lib/features/ficha/domain/usecases/ficha/obtener_mi_ficha_usecase.dart

import '../../entities/mi_ficha_entity.dart';
import '../../repositories/ficha_repository.dart';

class ObtenerMiFichaUseCase {
  final FichaRepository repository;
  const ObtenerMiFichaUseCase(this.repository);

  Future<MiFichaEntity> call() => repository.getMiFicha();
}
