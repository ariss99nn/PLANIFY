// lib/features/users/services/user_service.dart

import 'package:image_picker/image_picker.dart';
import '../../../core/api/api_service.dart';
import '../../../core/storage/token_storage.dart';

class UserService {
  static Future<dynamic> getUsers({String? search}) async {
    final token = await TokenStorage.getAccessToken();
    return ApiService.get(
      '/users/?search=${search ?? ''}',
      token: token,
    );
  }

  static Future<dynamic> getUser(int id) async {
    final token = await TokenStorage.getAccessToken();
    return ApiService.get('/users/$id/', token: token);
  }

  static Future<dynamic> createUser({
    required String nombre,
    required String apellido,
    required String email,
    required String password,
    required String rol,
    String?         telefono,
    String?         direccion,
    XFile?          imagen,
  }) async {
    final token = await TokenStorage.getAccessToken();
    return ApiService.postMultipart(
      '/users/',
      token: token,
      fields: {
        'nombre':    nombre.trim(),
        'apellido':  apellido.trim(),
        'email':     email.trim().toLowerCase(),
        'password':  password,
        'password2': password,
        'rol':       rol,
        if (telefono != null && telefono.trim().isNotEmpty)
          'telefono': telefono.trim(),
        if (direccion != null && direccion.trim().isNotEmpty)
          'direccion': direccion.trim(),
      },
      xfile:      imagen,
      xfileField: 'imagen',
    );
  }

  static Future<dynamic> updateUser({
    required int                  id,
    required Map<String, dynamic> data,
    XFile?                        imagen,
    bool                          eliminarImagen = false,
  }) async {
    final token = await TokenStorage.getAccessToken();

    if (imagen != null || eliminarImagen) {
      final fields = data.map((k, v) => MapEntry(k, v.toString()));
      if (eliminarImagen && imagen == null) fields['imagen'] = '';
      return ApiService.patchMultipart(
        '/users/$id/',
        token:      token,
        fields:     fields,
        xfile:      imagen,
        xfileField: imagen != null ? 'imagen' : null,
      );
    }

    return ApiService.patch('/users/$id/', token: token, data: data);
  }

  static Future<void> deactivateUser(int id) async {
    final token = await TokenStorage.getAccessToken();
    await ApiService.patch(
      '/users/$id/deactivate/',
      token: token,
      data:  {'confirmacion': true},
    );
  }

  static Future<void> activateUser(int id) async {
    final token = await TokenStorage.getAccessToken();
    await ApiService.patch(
      '/users/$id/activate/',
      token: token,
      data:  {'confirmacion': true},
    );
  }

  /// Elimina PERMANENTEMENTE al usuario (a diferencia de [deactivateUser],
  /// que solo apaga is_active). Requiere que [confirmarEmail] coincida
  /// exactamente con el email del usuario -- doble confirmación exigida
  /// también por el backend.
  static Future<void> eliminarUsuario(
    int id, {
    required String confirmarEmail,
  }) async {
    final token = await TokenStorage.getAccessToken();
    await ApiService.delete(
      '/users/$id/eliminar/',
      token: token,
      data: {
        'confirmacion': true,
        'confirmar_email': confirmarEmail.trim(),
      },
    );
  }

  // ── Permisos temporales ──────────────────────────────────────────────

  static Future<dynamic> getPermisosDisponibles() async {
    final token = await TokenStorage.getAccessToken();
    return ApiService.get('/users/permisos-disponibles/', token: token);
  }

  static Future<dynamic> getAsignacionesPermisos({
    int?  usuarioId,
    bool? activo,
  }) async {
    final token = await TokenStorage.getAccessToken();
    return ApiService.get(
      '/users/permisos-temporales/',
      token: token,
      queryParams: {
        if (usuarioId != null) 'usuario': '$usuarioId',
        if (activo != null) 'activo': '$activo',
      },
    );
  }

  static Future<dynamic> asignarPermiso({
    required int      usuarioId,
    required int      permisoId,
    required String   motivo,
    required DateTime fechaExpiracion,
  }) async {
    final token = await TokenStorage.getAccessToken();
    return ApiService.post(
      '/users/permisos-temporales/',
      token: token,
      data: {
        'usuario': usuarioId,
        'permiso': permisoId,
        'motivo': motivo.trim(),
        'fecha_expiracion': fechaExpiracion.toIso8601String(),
      },
    );
  }

  static Future<void> revocarAsignacionPermiso(int id) async {
    final token = await TokenStorage.getAccessToken();
    await ApiService.patch(
      '/users/permisos-temporales/$id/revocar/',
      token: token,
      data: {'confirmacion': true},
    );
  }

  static Future<dynamic> getUsersDocentes() async {
    final token = await TokenStorage.getAccessToken();
    return ApiService.get(
      '/users/?rol=DOCENTE&is_active=true',
      token: token,
    );
  }

  static Future<dynamic> getUsersEstudiantes({String? search}) async {
    final token = await TokenStorage.getAccessToken();
    final query = (search == null || search.isEmpty) ? '' : '&search=$search';
    return ApiService.get(
      '/users/?rol=ESTUDIANTE&is_active=true$query',
      token: token,
    );
  }
}