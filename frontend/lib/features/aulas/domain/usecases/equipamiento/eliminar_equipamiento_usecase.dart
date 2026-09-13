// lib/features/aulas/domain/usecases/equipamiento/eliminar_equipamiento_usecase.dart

import '../../repositories/equipamiento_repository.dart';

class EliminarEquipamientoUseCase {
  final EquipamientoRepository repository;
  const EliminarEquipamientoUseCase(this.repository);

  Future<void> call(int id, {required String confirmarNombre}) =>
      repository.eliminarEquipamiento(id, confirmarNombre: confirmarNombre);
}
