// lib/features/aulas/domain/usecases/aula/eliminar_aula_usecase.dart

import '../../repositories/aula_repository.dart';

class EliminarAulaUseCase {
  final AulaRepository repository;
  const EliminarAulaUseCase(this.repository);

  Future<void> call(int id, {required String confirmarCodigo}) =>
      repository.eliminarAula(id, confirmarCodigo: confirmarCodigo);
}
