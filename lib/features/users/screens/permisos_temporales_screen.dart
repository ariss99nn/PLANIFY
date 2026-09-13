// lib/features/users/screens/permisos_temporales_screen.dart
//
// Panel de asignación de permisos temporales: casos especiales o
// fortuitos donde se necesita darle a un usuario puntual (un docente,
// el vocero de una ficha...) un permiso que normalmente no le
// corresponde por su rol, por un tiempo acotado.

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../../core/api/api_service.dart';
import '../../../core/theme/theme.dart';
import '../../../core/widgets/widgets.dart';
import '../../auth/models/user_model.dart';
import '../../ficha/presentation/widgets/ficha_pickers.dart' show FichaPickerTile;
import '../models/asignacion_permiso_model.dart';
import '../providers/asignacion_permiso_provider.dart';
import '../widgets/user_picker.dart';

class PermisosTemporalesScreen extends StatefulWidget {
  const PermisosTemporalesScreen({super.key});

  @override
  State<PermisosTemporalesScreen> createState() =>
      _PermisosTemporalesScreenState();
}

class _PermisosTemporalesScreenState extends State<PermisosTemporalesScreen> {
  @override
  void initState() {
    super.initState();
    Future.microtask(
      () => context.read<AsignacionPermisoProvider>().fetchAsignaciones(),
    );
  }

  Future<void> _abrirFormulario() async {
    final provider = context.read<AsignacionPermisoProvider>();
    // Se dispara antes de abrir la hoja para que el dropdown ya tenga
    // datos (o al menos esté cargando) apenas se muestra.
    provider.fetchPermisosDisponibles();
    await showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: AppTheme.background,
      shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
      builder: (_) => const _AsignarPermisoSheet(),
    );
  }

  Future<void> _revocar(AsignacionPermisoModel a) async {
    final confirmado = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        icon: const Icon(Icons.block_outlined, color: Colors.red, size: 40),
        title: const Text('Revocar permiso'),
        content: Text(
          '¿Revocar "${a.permisoNombre}" a ${a.usuarioNombre}?\n\n'
          'El usuario pierde el permiso de inmediato.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancelar'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Revocar',
                style: TextStyle(color: Colors.red, fontWeight: FontWeight.w600)),
          ),
        ],
      ),
    );
    if (confirmado != true || !mounted) return;

    try {
      await context.read<AsignacionPermisoProvider>().revocar(a.id);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Permiso revocado.'),
          backgroundColor: AppTheme.primary,
          behavior: SnackBarBehavior.floating,
        ),
      );
    } on ApiException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(e.message),
          backgroundColor: Colors.red.shade700,
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AsignacionPermisoProvider>();

    return Scaffold(
      appBar: AppBar(
        leading: const CyberHomeBackButton(),
        title: const Text('Permisos temporales'),
        backgroundColor: AppTheme.background,
        foregroundColor: AppTheme.textPrimary,
      ),
      floatingActionButton: FloatingActionButton.extended(
        heroTag: 'fab_asignar_permiso',
        onPressed: _abrirFormulario,
        icon: const Icon(Icons.add_moderator_outlined),
        label: const Text('Asignar permiso'),
        backgroundColor: AppTheme.primary,
        foregroundColor: AppTheme.background,
      ),
      body: Column(
        children: [
          _buildFiltros(provider),
          Expanded(child: _buildBody(provider)),
        ],
      ),
    );
  }

  Widget _buildFiltros(AsignacionPermisoProvider provider) {
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Row(
        children: [
          _FiltroChip(
            label: 'Todas',
            selected: provider.filtroActivo == null,
            onTap: () => provider.setFiltroActivo(null),
          ),
          const SizedBox(width: 8),
          _FiltroChip(
            label: 'Vigentes',
            selected: provider.filtroActivo == true,
            onTap: () => provider.setFiltroActivo(true),
          ),
          const SizedBox(width: 8),
          _FiltroChip(
            label: 'Revocadas/vencidas',
            selected: provider.filtroActivo == false,
            onTap: () => provider.setFiltroActivo(false),
          ),
        ],
      ),
    );
  }

  Widget _buildBody(AsignacionPermisoProvider provider) {
    if (provider.loading && provider.asignaciones.isEmpty) {
      return const CyberLoadingView();
    }
    if (provider.error != null && provider.asignaciones.isEmpty) {
      return CyberErrorView(
        message: provider.error!,
        onRetry: () => provider.fetchAsignaciones(),
      );
    }
    if (provider.asignaciones.isEmpty) {
      return const CyberEmptyView(
        icon: Icons.admin_panel_settings_outlined,
        title: 'Sin asignaciones',
        subtitle: 'Todavía no se ha asignado ningún permiso temporal.',
      );
    }

    return RefreshIndicator(
      color: AppTheme.primary,
      onRefresh: () => provider.fetchAsignaciones(),
      child: ListView.builder(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 90),
        itemCount: provider.asignaciones.length,
        itemBuilder: (context, i) {
          final a = provider.asignaciones[i];
          return _AsignacionCard(asignacion: a, onRevocar: () => _revocar(a));
        },
      ),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Tarjeta de asignación
// ─────────────────────────────────────────────────────────────────────────────

class _AsignacionCard extends StatelessWidget {
  final AsignacionPermisoModel asignacion;
  final VoidCallback onRevocar;

  const _AsignacionCard({required this.asignacion, required this.onRevocar});

  @override
  Widget build(BuildContext context) {
    final a = asignacion;
    final Color colorEstado;
    final String textoEstado;
    if (a.activo && a.estaVigente) {
      colorEstado = AppTheme.primary;
      textoEstado = 'Vigente';
    } else if (a.activo && !a.estaVigente) {
      colorEstado = Colors.orangeAccent;
      textoEstado = 'Vencido (pendiente de revocar)';
    } else {
      colorEstado = AppTheme.textSecondary;
      textoEstado = 'Revocado';
    }

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    a.permisoNombre,
                    style: const TextStyle(
                        color: AppTheme.textPrimary,
                        fontWeight: FontWeight.w700,
                        fontSize: 14),
                  ),
                ),
                CyberStatusBadge(label: textoEstado, color: colorEstado),
              ],
            ),
            const SizedBox(height: 6),
            Row(
              children: [
                const Icon(Icons.person_outline,
                    size: 14, color: AppTheme.textSecondary),
                const SizedBox(width: 4),
                Expanded(
                  child: Text(
                    '${a.usuarioNombre} · ${a.usuarioEmail}',
                    style: const TextStyle(
                        color: AppTheme.textSecondary, fontSize: 12),
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 4),
            Text(
              a.motivo,
              style: const TextStyle(color: AppTheme.textPrimary, fontSize: 13),
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Icon(Icons.schedule,
                    size: 13, color: AppTheme.textSecondary.withOpacity(0.7)),
                const SizedBox(width: 4),
                Text(
                  'Hasta ${_fmtDateTime(a.fechaExpiracion)}',
                  style: TextStyle(
                      color: AppTheme.textSecondary.withOpacity(0.7),
                      fontSize: 11),
                ),
              ],
            ),
            if (a.asignadoPorNombre != null) ...[
              const SizedBox(height: 2),
              Text(
                'Asignado por ${a.asignadoPorNombre}',
                style: TextStyle(
                    color: AppTheme.textSecondary.withOpacity(0.7),
                    fontSize: 11),
              ),
            ],
            if (a.activo) ...[
              const SizedBox(height: 10),
              Align(
                alignment: Alignment.centerRight,
                child: OutlinedButton.icon(
                  onPressed: onRevocar,
                  icon: const Icon(Icons.block_outlined, size: 16),
                  label: const Text('Revocar'),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: Colors.redAccent,
                    side: const BorderSide(color: Colors.redAccent),
                  ),
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Hoja: asignar permiso
// ─────────────────────────────────────────────────────────────────────────────

class _AsignarPermisoSheet extends StatefulWidget {
  const _AsignarPermisoSheet();

  @override
  State<_AsignarPermisoSheet> createState() => _AsignarPermisoSheetState();
}

class _AsignarPermisoSheetState extends State<_AsignarPermisoSheet> {
  final _formKey = GlobalKey<FormState>();
  final _motivoCtrl = TextEditingController();

  UserModel? _usuario;
  PermisoDisponibleModel? _permiso;
  DateTime? _fechaExpiracion;
  bool _guardando = false;
  String? _errorGeneral;

  @override
  void dispose() {
    _motivoCtrl.dispose();
    super.dispose();
  }

  Future<void> _elegirUsuario() async {
    final elegido = await pickUsuario(context);
    if (elegido != null) setState(() => _usuario = elegido);
  }

  Future<void> _elegirFecha() async {
    final ahora = DateTime.now();
    final fecha = await showDatePicker(
      context: context,
      initialDate: ahora.add(const Duration(days: 7)),
      firstDate: ahora.add(const Duration(minutes: 1)),
      lastDate: ahora.add(const Duration(days: 365)),
    );
    if (fecha == null || !mounted) return;

    final hora = await showTimePicker(
      context: context,
      initialTime: const TimeOfDay(hour: 23, minute: 59),
    );
    if (hora == null) return;

    setState(() {
      _fechaExpiracion = DateTime(
        fecha.year, fecha.month, fecha.day, hora.hour, hora.minute,
      );
    });
  }

  Future<void> _guardar() async {
    if (!_formKey.currentState!.validate()) return;
    if (_usuario == null || _permiso == null || _fechaExpiracion == null) {
      setState(() => _errorGeneral =
          'Completa usuario, permiso y fecha de expiración.');
      return;
    }

    setState(() {
      _guardando = true;
      _errorGeneral = null;
    });

    try {
      await context.read<AsignacionPermisoProvider>().asignarPermiso(
            usuarioId: _usuario!.id,
            permisoId: _permiso!.id,
            motivo: _motivoCtrl.text,
            fechaExpiracion: _fechaExpiracion!,
          );
      if (!mounted) return;
      Navigator.pop(context);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Permiso asignado. Se notificó al usuario por correo.'),
          backgroundColor: AppTheme.primary,
          behavior: SnackBarBehavior.floating,
        ),
      );
    } on ApiException catch (e) {
      setState(() => _errorGeneral = e.message);
    } finally {
      if (mounted) setState(() => _guardando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AsignacionPermisoProvider>();

    return DraggableScrollableSheet(
      initialChildSize: 0.85,
      maxChildSize: 0.95,
      minChildSize: 0.5,
      expand: false,
      builder: (_, scrollCtrl) => Form(
        key: _formKey,
        child: ListView(
          controller: scrollCtrl,
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 32),
          children: [
            Center(
              child: Container(
                width: 40,
                height: 4,
                decoration: BoxDecoration(
                  color: AppTheme.border,
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
            ),
            const SizedBox(height: 20),
            const Text(
              'Asignar permiso temporal',
              style: TextStyle(
                  color: AppTheme.textPrimary,
                  fontSize: 18,
                  fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 4),
            const Text(
              'Para casos especiales o fortuitos: un docente, el vocero '
              'de una ficha, etc. El permiso vence solo en la fecha elegida.',
              style: TextStyle(color: AppTheme.textSecondary, fontSize: 12),
            ),
            const SizedBox(height: 20),
            if (_errorGeneral != null) ...[
              Container(
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: Colors.red.withOpacity(0.08),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: Colors.redAccent.withOpacity(0.4)),
                ),
                child: Text(_errorGeneral!,
                    style: const TextStyle(color: Colors.redAccent, fontSize: 12)),
              ),
              const SizedBox(height: 14),
            ],

            // ── Usuario ──────────────────────────────────────────────
            FichaPickerTile(
              label: _usuario == null
                  ? 'Elegir usuario…'
                  : '${_usuario!.nombreCompleto} · ${_usuario!.email}',
              icon: Icons.person_outline,
              tieneValor: _usuario != null,
              onTap: _elegirUsuario,
            ),
            const SizedBox(height: 14),

            // ── Permiso ──────────────────────────────────────────────
            if (provider.loadingPermisos)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 8),
                child: LinearProgressIndicator(color: AppTheme.primary),
              )
            else
              DropdownButtonFormField<PermisoDisponibleModel>(
                value: _permiso,
                isExpanded: true,
                decoration: const InputDecoration(
                  labelText: 'Permiso',
                  prefixIcon: Icon(Icons.security_outlined),
                ),
                items: provider.permisosDisponibles
                    .map((p) => DropdownMenuItem(
                          value: p,
                          child: Text(p.nombre, overflow: TextOverflow.ellipsis),
                        ))
                    .toList(),
                onChanged: (v) => setState(() => _permiso = v),
                validator: (v) => v == null ? 'Elige un permiso' : null,
              ),
            const SizedBox(height: 14),

            // ── Motivo ───────────────────────────────────────────────
            TextFormField(
              controller: _motivoCtrl,
              maxLines: 3,
              decoration: const InputDecoration(
                labelText: 'Motivo del caso especial',
                hintText: 'Ej. Vocero de la ficha 2536402 mientras el '
                    'jefe de grupo está de incapacidad.',
                alignLabelWithHint: true,
              ),
              validator: (v) => (v == null || v.trim().isEmpty)
                  ? 'Explica el caso especial que justifica esta asignación.'
                  : null,
            ),
            const SizedBox(height: 14),

            // ── Fecha de expiración ──────────────────────────────────
            FichaPickerTile(
              label: _fechaExpiracion == null
                  ? 'Vence el…'
                  : 'Vence el ${_fmtDateTime(_fechaExpiracion!)}',
              icon: Icons.event_busy_outlined,
              tieneValor: _fechaExpiracion != null,
              onTap: _elegirFecha,
            ),
            const SizedBox(height: 28),

            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _guardando ? null : _guardar,
                child: _guardando
                    ? const SizedBox(
                        height: 20,
                        width: 20,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Text('Asignar permiso'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────────────────────────

class _FiltroChip extends StatelessWidget {
  final String label;
  final bool selected;
  final VoidCallback onTap;

  const _FiltroChip({
    required this.label,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return ChoiceChip(
      label: Text(label),
      selected: selected,
      onSelected: (_) => onTap(),
      selectedColor: AppTheme.primary.withOpacity(0.2),
      labelStyle: TextStyle(
        color: selected ? AppTheme.primary : AppTheme.textSecondary,
        fontSize: 12,
        fontWeight: FontWeight.w600,
      ),
    );
  }
}

String _fmtDateTime(DateTime d) {
  final dd = d.day.toString().padLeft(2, '0');
  final mm = d.month.toString().padLeft(2, '0');
  final hh = d.hour.toString().padLeft(2, '0');
  final min = d.minute.toString().padLeft(2, '0');
  return '$dd/$mm/${d.year} $hh:$min';
}
