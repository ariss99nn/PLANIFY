// lib/features/aulas/domain/usecases/bloque/eliminar_bloque_usecase.dart

import '../../repositories/bloque_repository.dart';

class EliminarBloqueUseCase {
  final BloqueRepository repository;
  const EliminarBloqueUseCase(this.repository);

  Future<void> call(int id, {required String confirmarCodigo}) =>
      repository.eliminarBloque(id, confirmarCodigo: confirmarCodigo);
}
