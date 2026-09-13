// lib/features/users/providers/asignacion_permiso_provider.dart

import 'package:flutter/material.dart';
import '../../../core/api/api_service.dart';
import '../models/asignacion_permiso_model.dart';
import '../services/user_service.dart';

class AsignacionPermisoProvider with ChangeNotifier {
  List<AsignacionPermisoModel> asignaciones = [];
  List<PermisoDisponibleModel> permisosDisponibles = [];

  bool loading = false;
  bool loadingPermisos = false;
  String? error;

  bool? filtroActivo = true;

  Future<void> fetchAsignaciones({int? usuarioId}) async {
    loading = true;
    error = null;
    notifyListeners();

    try {
      final data = await UserService.getAsignacionesPermisos(
        usuarioId: usuarioId,
        activo: filtroActivo,
      );
      asignaciones = (data as List)
          .map((e) => AsignacionPermisoModel.fromJson(e as Map<String, dynamic>))
          .toList();
    } on ApiException catch (e) {
      error = e.message;
      asignaciones = [];
    } catch (_) {
      error = 'No se pudo cargar el listado de permisos asignados.';
      asignaciones = [];
    }

    loading = false;
    notifyListeners();
  }

  void setFiltroActivo(bool? activo) {
    filtroActivo = activo;
    fetchAsignaciones();
  }

  Future<void> fetchPermisosDisponibles({bool force = false}) async {
    if (permisosDisponibles.isNotEmpty && !force) return;

    loadingPermisos = true;
    notifyListeners();

    try {
      final data = await UserService.getPermisosDisponibles();
      permisosDisponibles = (data as List)
          .map((e) => PermisoDisponibleModel.fromJson(e as Map<String, dynamic>))
          .toList();
    } catch (_) {
      permisosDisponibles = [];
    }

    loadingPermisos = false;
    notifyListeners();
  }

  /// Lanza [ApiException] si falla -- la pantalla decide cómo mostrarlo
  /// (necesita distinguir el error para no cerrar el formulario en vano).
  Future<void> asignarPermiso({
    required int      usuarioId,
    required int      permisoId,
    required String   motivo,
    required DateTime fechaExpiracion,
  }) async {
    await UserService.asignarPermiso(
      usuarioId: usuarioId,
      permisoId: permisoId,
      motivo: motivo,
      fechaExpiracion: fechaExpiracion,
    );
    await fetchAsignaciones();
  }

  Future<void> revocar(int id) async {
    await UserService.revocarAsignacionPermiso(id);
    await fetchAsignaciones();
  }
}
