// lib/features/users/widgets/user_picker.dart
//
// Selector de usuario por nombre/email, para elegir a quién asignarle un
// permiso temporal (puede ser docente, estudiante, administrativo...).
// Mismo patrón visual que ficha/presentation/widgets/ficha_pickers.dart,
// pero sobre cualquier rol (esa versión solo busca estudiantes).

import 'package:flutter/material.dart';
import '../../../core/theme/theme.dart';
import '../../../core/api/api_service.dart';
import '../../auth/models/user_model.dart';
import '../services/user_service.dart';

Future<UserModel?> pickUsuario(BuildContext context, {int? excluirUsuarioId}) {
  return showModalBottomSheet<UserModel>(
    context: context,
    backgroundColor: AppTheme.surface,
    isScrollControlled: true,
    shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
    builder: (_) => _UserSearchSheet(excluirUsuarioId: excluirUsuarioId),
  );
}

class _UserSearchSheet extends StatefulWidget {
  final int? excluirUsuarioId;
  const _UserSearchSheet({this.excluirUsuarioId});

  @override
  State<_UserSearchSheet> createState() => _UserSearchSheetState();
}

class _UserSearchSheetState extends State<_UserSearchSheet> {
  final _searchCtrl = TextEditingController();
  List<UserModel> _resultados = [];
  bool _cargando = false;
  String? _error;
  String _ultimaBusq = '';

  @override
  void initState() {
    super.initState();
    _buscar('');
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _buscar(String query) async {
    _ultimaBusq = query;
    setState(() {
      _cargando = true;
      _error = null;
    });
    try {
      final data = await UserService.getUsers(search: query);
      final results = (data['results'] as List? ?? []);
      var usuarios = results
          .map((e) => UserModel.fromJson(e as Map<String, dynamic>))
          .toList();
      if (widget.excluirUsuarioId != null) {
        usuarios = usuarios.where((u) => u.id != widget.excluirUsuarioId).toList();
      }
      if (!mounted) return;
      setState(() => _resultados = usuarios);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _resultados = [];
        _error = e.message;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _resultados = [];
        _error = 'No se pudo conectar con el servidor. Intenta de nuevo.';
      });
    } finally {
      if (mounted) setState(() => _cargando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return DraggableScrollableSheet(
      initialChildSize: 0.85,
      maxChildSize: 0.95,
      minChildSize: 0.5,
      expand: false,
      builder: (_, scrollCtrl) => Column(
        children: [
          const SizedBox(height: 12),
          Container(
            width: 40,
            height: 4,
            decoration: BoxDecoration(
                color: AppTheme.border, borderRadius: BorderRadius.circular(2)),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
            child: TextField(
              controller: _searchCtrl,
              autofocus: true,
              style: const TextStyle(color: AppTheme.textPrimary),
              onChanged: _buscar,
              decoration: InputDecoration(
                hintText: 'Buscar usuario por nombre o email…',
                hintStyle:
                    TextStyle(color: AppTheme.textSecondary.withOpacity(0.4)),
                prefixIcon: const Icon(Icons.search, color: AppTheme.primary),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(10),
                  borderSide: BorderSide(color: AppTheme.border.withOpacity(0.5)),
                ),
                contentPadding:
                    const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              ),
            ),
          ),
          Expanded(
            child: _cargando
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 24),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(Icons.error_outline,
                                  color: Colors.redAccent, size: 28),
                              const SizedBox(height: 10),
                              Text(_error!,
                                  textAlign: TextAlign.center,
                                  style: const TextStyle(color: Colors.redAccent)),
                              const SizedBox(height: 14),
                              OutlinedButton.icon(
                                onPressed: () => _buscar(_ultimaBusq),
                                icon: const Icon(Icons.refresh, size: 18),
                                label: const Text('Reintentar'),
                                style: OutlinedButton.styleFrom(
                                  foregroundColor: AppTheme.primary,
                                  side: BorderSide(color: AppTheme.primary),
                                ),
                              ),
                            ],
                          ),
                        ),
                      )
                    : _resultados.isEmpty
                        ? Center(
                            child: Text('Sin resultados',
                                style: TextStyle(
                                    color: AppTheme.textSecondary.withOpacity(0.6))))
                        : ListView.builder(
                            controller: scrollCtrl,
                            padding: const EdgeInsets.symmetric(
                                horizontal: 12, vertical: 4),
                            itemCount: _resultados.length,
                            itemBuilder: (_, i) {
                              final u = _resultados[i];
                              return InkWell(
                                onTap: () => Navigator.pop(context, u),
                                child: ListTile(
                                  leading: Container(
                                    padding: const EdgeInsets.all(8),
                                    decoration: BoxDecoration(
                                      color: AppTheme.primary.withOpacity(0.1),
                                      borderRadius: BorderRadius.circular(8),
                                    ),
                                    child: const Icon(Icons.person_outline,
                                        color: AppTheme.primary, size: 18),
                                  ),
                                  title: Text(
                                    u.nombreCompleto.isNotEmpty
                                        ? u.nombreCompleto
                                        : '${u.nombre} ${u.apellido}',
                                    style: const TextStyle(
                                        color: AppTheme.textPrimary,
                                        fontWeight: FontWeight.w600,
                                        fontSize: 14),
                                  ),
                                  subtitle: Text(
                                    '${u.email} · ${u.rol}',
                                    style: TextStyle(
                                        color: AppTheme.textSecondary.withOpacity(0.7),
                                        fontSize: 12),
                                  ),
                                  trailing: const Icon(Icons.chevron_right,
                                      color: AppTheme.primary, size: 18),
                                ),
                              );
                            },
                          ),
          ),
        ],
      ),
    );
  }
}
