// lib/features/programa/presentation/widgets/views/modulo_form_view.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../domain/entities/modulo_entity.dart';
import '../../providers/modulo_provider.dart';
import '../../../../../core/theme/theme.dart';
import '../../../../../core/widgets/common/state_views.dart';
import '../../../../../core/widgets/common/status_chip.dart';

class ModuloFormView extends StatefulWidget {
  final int versionId;
  final int versionNumero;
  final int? moduloId; // null = crear

  const ModuloFormView({
    super.key,
    required this.versionId,
    required this.versionNumero,
    this.moduloId,
  });

  bool get isEditing => moduloId != null;

  @override
  State<ModuloFormView> createState() => _ModuloFormViewState();
}

class _ModuloFormViewState extends State<ModuloFormView> {
  final _formKey = GlobalKey<FormState>();
  final _nombreController = TextEditingController();
  final _descripcionController = TextEditingController();
  final _ordenController = TextEditingController();
  final _horasLectivasController = TextEditingController();
  final _horasPracticasController = TextEditingController();
  ModuloEstado _estado = ModuloEstado.activo;
  bool _initialized = false;

  // Módulos ya existentes en esta versión -- contexto para elegir/ver el
  // orden, y para calcular la posición que se asignará automáticamente
  // al crear (el backend ya no exige enviar 'orden').
  List<ModuloResumenEntity> _hermanos = [];
  bool _cargandoHermanos = true;

  @override
  void initState() {
    super.initState();
    if (widget.isEditing) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        context.read<ModuloProvider>().fetchDetail(widget.moduloId!);
      });
    } else {
      _initialized = true;
    }
    _cargarHermanos();
  }

  Future<void> _cargarHermanos() async {
    try {
      final resultado =
          await context.read<ModuloProvider>().fetchModulosDeVersion(widget.versionId);
      if (!mounted) return;
      setState(() {
        _hermanos = resultado;
        _cargandoHermanos = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _cargandoHermanos = false);
    }
  }

  int get _siguienteOrdenSugerido {
    if (_hermanos.isEmpty) return 1;
    return _hermanos.map((m) => m.orden).reduce((a, b) => a > b ? a : b) + 1;
  }

  @override
  void dispose() {
    _nombreController.dispose();
    _descripcionController.dispose();
    _ordenController.dispose();
    _horasLectivasController.dispose();
    _horasPracticasController.dispose();
    super.dispose();
  }

  void _populateFrom(ModuloEntity m) {
    _nombreController.text = m.nombre;
    _descripcionController.text = m.descripcion;
    _ordenController.text = '${m.orden}';
    _horasLectivasController.text = '${m.horasLectivas}';
    _horasPracticasController.text = '${m.horasPracticas}';
    _estado = m.estado;
    _initialized = true;
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;

    final provider = context.read<ModuloProvider>();
    final result = widget.isEditing
        ? await provider.update(
            id: widget.moduloId!,
            nombre: _nombreController.text.trim(),
            descripcion: _descripcionController.text.trim(),
            orden: int.parse(_ordenController.text.trim()),
            horasLectivas: int.parse(_horasLectivasController.text.trim()),
            horasPracticas: int.parse(_horasPracticasController.text.trim()),
            estado: _estado,
          )
        : await provider.create(
            versionId: widget.versionId,
            nombre: _nombreController.text.trim(),
            descripcion: _descripcionController.text.trim(),
            // 'orden' se omite a propósito: el backend asigna
            // automáticamente la siguiente posición libre de la versión.
            horasLectivas: int.parse(_horasLectivasController.text.trim()),
            horasPracticas: int.parse(_horasPracticasController.text.trim()),
            estado: _estado,
          );

    if (result != null && mounted) Navigator.pop(context, result);
  }

  String? _validatePositivo(String? value) {
    final n = int.tryParse(value?.trim() ?? '');
    if (n == null || n <= 0) return 'Debe ser mayor a 0.';
    return null;
  }

  String? _validateNoNegativo(String? value) {
    final n = int.tryParse(value?.trim() ?? '');
    if (n == null || n < 0) return 'No puede ser negativo.';
    return null;
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<ModuloProvider>();

    if (widget.isEditing && !_initialized) {
      if (provider.isLoadingDetail) {
        return Scaffold(
          appBar: AppBar(title: const Text('Editar módulo')),
          body: const LoadingView(),
        );
      }
      if (provider.detailError != null) {
        return Scaffold(
          appBar: AppBar(title: const Text('Editar módulo')),
          body: ErrorRetryView(
            message: provider.detailError!,
            onRetry: () => provider.fetchDetail(widget.moduloId!),
          ),
        );
      }
      if (provider.selected != null && provider.selected!.id == widget.moduloId) {
        _populateFrom(provider.selected!);
      }
    }

    // En edición, los "hermanos" no deben incluir el propio módulo.
    final hermanos = widget.isEditing
        ? _hermanos.where((m) => m.id != widget.moduloId).toList()
        : _hermanos;

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.isEditing ? 'Editar módulo' : 'Nuevo módulo'),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(20),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                InlineFormError(message: provider.saveError),
                Text(
                  'Versión ${widget.versionNumero}',
                  style: const TextStyle(color: AppTheme.textSecondary),
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _nombreController,
                  decoration: const InputDecoration(labelText: 'Nombre del módulo'),
                  validator: (v) =>
                      (v == null || v.trim().isEmpty) ? 'Requerido.' : null,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _descripcionController,
                  maxLines: 3,
                  decoration: const InputDecoration(labelText: 'Descripción'),
                ),
                const SizedBox(height: 16),
                if (widget.isEditing)
                  TextFormField(
                    controller: _ordenController,
                    keyboardType: TextInputType.number,
                    decoration: const InputDecoration(
                      labelText: 'Orden',
                      helperText: 'Posición del módulo dentro de la versión.',
                    ),
                    validator: _validatePositivo,
                  )
                else
                  _OrdenAutomaticoInfo(
                    cargando: _cargandoHermanos,
                    siguienteOrden: _siguienteOrdenSugerido,
                  ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _horasLectivasController,
                        keyboardType: TextInputType.number,
                        decoration:
                            const InputDecoration(labelText: 'Horas lectivas'),
                        validator: _validatePositivo,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: TextFormField(
                        controller: _horasPracticasController,
                        keyboardType: TextInputType.number,
                        decoration:
                            const InputDecoration(labelText: 'Horas prácticas'),
                        validator: _validateNoNegativo,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                DropdownButtonFormField<ModuloEstado>(
                  value: _estado,
                  decoration: const InputDecoration(labelText: 'Estado'),
                  items: ModuloEstado.values
                      .map((e) =>
                          DropdownMenuItem(value: e, child: Text(e.label)))
                      .toList(),
                  onChanged: (v) => setState(() => _estado = v!),
                ),
                const SizedBox(height: 28),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: provider.isSaving ? null : _submit,
                    child: provider.isSaving
                        ? const SizedBox(
                            height: 22,
                            width: 22,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                              color: Colors.black,
                            ),
                          )
                        : Text(widget.isEditing
                            ? 'Guardar cambios'
                            : 'Crear módulo'),
                  ),
                ),
                if (!_cargandoHermanos && hermanos.isNotEmpty) ...[
                  const SizedBox(height: 28),
                  Text(
                    'Otros módulos de la versión ${widget.versionNumero}',
                    style: Theme.of(context).textTheme.titleSmall,
                  ),
                  const SizedBox(height: 8),
                  _HermanosList(hermanos: hermanos),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Reemplaza el campo manual de "orden" en el formulario de creación:
/// el backend asigna automáticamente la siguiente posición libre de la
/// versión, así que aquí solo se informa qué número le tocará.
class _OrdenAutomaticoInfo extends StatelessWidget {
  final bool cargando;
  final int siguienteOrden;

  const _OrdenAutomaticoInfo({
    required this.cargando,
    required this.siguienteOrden,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: AppTheme.surfaceLight,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.border),
      ),
      child: Row(
        children: [
          const Icon(Icons.tag, size: 18, color: AppTheme.primary),
          const SizedBox(width: 10),
          Expanded(
            child: cargando
                ? const Text(
                    'Calculando la siguiente posición disponible…',
                    style: TextStyle(color: AppTheme.textSecondary, fontSize: 13),
                  )
                : Text(
                    'Se creará en la posición $siguienteOrden de esta versión.',
                    style: const TextStyle(fontSize: 13),
                  ),
          ),
        ],
      ),
    );
  }
}

class _HermanosList extends StatelessWidget {
  final List<ModuloResumenEntity> hermanos;

  const _HermanosList({required this.hermanos});

  @override
  Widget build(BuildContext context) {
    final ordenados = [...hermanos]..sort((a, b) => a.orden.compareTo(b.orden));
    return Card(
      child: Column(
        children: ordenados
            .map(
              (m) => ListTile(
                dense: true,
                leading: CircleAvatar(
                  radius: 14,
                  backgroundColor: AppTheme.surfaceLight,
                  child: Text(
                    '${m.orden}',
                    style: const TextStyle(
                      color: AppTheme.primary,
                      fontWeight: FontWeight.bold,
                      fontSize: 12,
                    ),
                  ),
                ),
                title: Text(m.nombre, style: const TextStyle(fontSize: 13)),
                trailing: StatusChip.estado(m.estado.value, m.estadoDisplay),
              ),
            )
            .toList(),
      ),
    );
  }
}
