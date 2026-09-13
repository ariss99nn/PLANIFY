// lib/features/aulas/presentation/widgets/views/aula_form_view.dart

import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../../../../../core/api/api_service.dart';
import '../../../../../core/theme/theme.dart';
import '../../../../../core/widgets/widgets.dart';
import '../../../domain/entities/aula_entity.dart';
import '../../../domain/entities/bloque_entity.dart';
import '../../../domain/entities/equipamiento_entity.dart';
import '../../providers/aula_provider.dart';

class AulaFormView extends StatefulWidget {
  final AulaEntity? aula;
  const AulaFormView({super.key, this.aula});

  @override
  State<AulaFormView> createState() => _AulaFormViewState();
}

class _AulaFormViewState extends State<AulaFormView> {
  final _formKey = GlobalKey<FormState>();

  late final TextEditingController _capacidadCtrl;
  late final TextEditingController _descripcionCtrl;
  late final TextEditingController _codigoManualCtrl;

  String?    _tipoAula;
  String?    _estado;
  int?       _bloqueId;
  int?       _piso;
  bool       _codigoAutomatico = true;
  XFile?     _imagen;
  Uint8List? _imagenBytes;
  late List<int> _equipamientoIds;

  bool get _isEdit => widget.aula != null;

  static const _tipos = [
    ('LAB', 'Laboratorio'),
    ('TEO', 'Teórica'),
    ('SIS', 'Sistemas de Información'),
    ('OTR', 'Otro'),
  ];
  static const _estados = [
    ('ACT',  'Activa'),
    ('MANT', 'Mantenimiento'),
    ('INAC', 'Inactiva'),
  ];

  @override
  void initState() {
    super.initState();
    final a          = widget.aula;
    _capacidadCtrl   = TextEditingController(text: a != null ? a.capacidad.toString() : '');
    _descripcionCtrl = TextEditingController(text: a?.descripcion ?? '');
    _codigoManualCtrl = TextEditingController(text: a?.codigoAula ?? '');
    _tipoAula        = a?.tipoAula;
    _estado          = a?.estado ?? 'ACT';
    _bloqueId        = a?.bloque.id;
    _piso            = a?.piso;
    _equipamientoIds = a?.equipamiento.map((e) => e.id).toList() ?? [];

    WidgetsBinding.instance.addPostFrameCallback((_) {
      final provider = context.read<AulaProvider>();
      provider.resetForm();
      provider.fetchBloques();
      provider.fetchEquipamientos();
    });
  }

  @override
  void dispose() {
    _capacidadCtrl.dispose();
    _descripcionCtrl.dispose();
    _codigoManualCtrl.dispose();
    super.dispose();
  }

  Future<void> _pickImage() async {
    final picked = await ImagePicker().pickImage(source: ImageSource.gallery, imageQuality: 80);
    if (picked == null) return;
    final bytes = await picked.readAsBytes();
    setState(() { _imagen = picked; _imagenBytes = bytes; });
  }

  BloqueResumenEntity? _bloqueSeleccionado(List<BloqueResumenEntity> bloques) {
    if (_bloqueId == null) return null;
    for (final b in bloques) {
      if (b.id == _bloqueId) return b;
    }
    return null;
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;

    final fields = <String, String>{
      'capacidad':   _capacidadCtrl.text.trim(),
      'tipo_aula':   _tipoAula!,
      'estado':      _estado!,
      'bloque':      _bloqueId!.toString(),
      'piso':        _piso!.toString(),
      'descripcion': _descripcionCtrl.text.trim(),
      if (!_codigoAutomatico) 'codigo_aula': _codigoManualCtrl.text.trim(),
    };

    final provider = context.read<AulaProvider>();
    final ok = _isEdit
        ? await provider.updateAula(widget.aula!.id, fields, imagen: _imagen, equipamientoIds: _equipamientoIds)
        : await provider.createAula(fields, imagen: _imagen, equipamientoIds: _equipamientoIds);

    if (!mounted) return;
    if (ok) {
      Navigator.pop(context);
      CyberSnackbar.success(context, _isEdit ? 'Aula actualizada.' : 'Aula creada.');
    }
  }

  @override
  Widget build(BuildContext context) {
    final provider  = context.watch<AulaProvider>();
    final isLoading = provider.formStatus == AulaStatus.loading;
    final bloqueSel = _bloqueSeleccionado(provider.bloques);

    return Scaffold(
      appBar: AppBar(
        title: Text(_isEdit ? 'Editar aula' : 'Nueva aula'),
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(1),
          child: Container(height: 1, color: AppTheme.border),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (provider.formStatus == AulaStatus.error)
                CyberErrorBanner(message: provider.formError),

              // ── Código: automático (por bloque) o manual ──────────────
              InkWell(
                onTap: () => setState(() => _codigoAutomatico = !_codigoAutomatico),
                borderRadius: BorderRadius.circular(8),
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: 4),
                  child: Row(
                    children: [
                      Checkbox(
                        value: _codigoAutomatico,
                        onChanged: (v) => setState(() => _codigoAutomatico = v ?? true),
                      ),
                      const Expanded(
                        child: Text(
                          'Generar código automáticamente (ej. "C-1")',
                          style: TextStyle(fontSize: 13, color: AppTheme.textPrimary),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              if (!_codigoAutomatico) ...[
                const CyberFieldLabel('Código o nombre del aula', required: true),
                TextFormField(
                  controller: _codigoManualCtrl,
                  textCapitalization: TextCapitalization.sentences,
                  decoration: const InputDecoration(hintText: 'Ej. Biblioteca, Audiovisuales…'),
                  validator: (v) => !_codigoAutomatico && (v == null || v.trim().isEmpty)
                      ? 'Campo requerido'
                      : null,
                ),
                const SizedBox(height: 4),
                const Text(
                  'Usa esto para aulas con nombre propio en vez de un código secuencial.',
                  style: TextStyle(fontSize: 11, color: AppTheme.textSecondary),
                ),
                const SizedBox(height: 12),
              ] else if (_isEdit) ...[
                const CyberFieldLabel('Código actual'),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                  decoration: BoxDecoration(
                    color: AppTheme.surfaceLight,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: AppTheme.border),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.tag, size: 16, color: AppTheme.textSecondary),
                      const SizedBox(width: 8),
                      Text(widget.aula!.codigoAula,
                          style: const TextStyle(fontWeight: FontWeight.w700, color: AppTheme.textPrimary)),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 16),

              // ── Ubicación: bloque + piso ──────────────────────────────
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    flex: 3,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const CyberFieldLabel('Bloque', required: true),
                        if (provider.bloquesStatus == AulaStatus.loading)
                          const Padding(
                            padding: EdgeInsets.symmetric(vertical: 12),
                            child: Center(child: CircularProgressIndicator(color: AppTheme.primary)),
                          )
                        else
                          DropdownButtonFormField<int>(
                            value: _bloqueId,
                            decoration: const InputDecoration(hintText: 'Selecciona'),
                            items: provider.bloques
                                .map((b) => DropdownMenuItem(
                                      value: b.id,
                                      child: Text('${b.codigo} · ${b.nombre}', overflow: TextOverflow.ellipsis),
                                    ))
                                .toList(),
                            onChanged: (v) => setState(() {
                              _bloqueId = v;
                              _piso = null; // el rango de pisos cambia con el bloque
                            }),
                            validator: (v) => v == null ? 'Requerido' : null,
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    flex: 2,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const CyberFieldLabel('Piso', required: true),
                        DropdownButtonFormField<int>(
                          value: _piso,
                          decoration: InputDecoration(
                            hintText: bloqueSel == null ? 'Elige bloque' : 'Piso',
                          ),
                          items: bloqueSel == null
                              ? const []
                              : List.generate(
                                  bloqueSel.pisos,
                                  (i) => DropdownMenuItem(value: i + 1, child: Text('Piso ${i + 1}')),
                                ),
                          onChanged: bloqueSel == null ? null : (v) => setState(() => _piso = v),
                          validator: (v) => v == null ? 'Requerido' : null,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              if (bloqueSel != null) ...[
                const SizedBox(height: 6),
                Row(
                  children: [
                    const Icon(Icons.layers_outlined, size: 13, color: AppTheme.textSecondary),
                    const SizedBox(width: 4),
                    Text(
                      '${bloqueSel.pisos} piso${bloqueSel.pisos != 1 ? 's' : ''} disponible${bloqueSel.pisos != 1 ? 's' : ''}',
                      style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                    ),
                    if (_codigoAutomatico && !_isEdit && bloqueSel.siguienteCodigoAula != null) ...[
                      const SizedBox(width: 10),
                      const Icon(Icons.auto_awesome, size: 13, color: AppTheme.primary),
                      const SizedBox(width: 4),
                      Text(
                        'Código a asignar: ${bloqueSel.siguienteCodigoAula}',
                        style: const TextStyle(fontSize: 12, color: AppTheme.primary, fontWeight: FontWeight.w600),
                      ),
                    ],
                  ],
                ),
              ],
              const SizedBox(height: 16),

              // ── Detalles: tipo, estado, capacidad ─────────────────────
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const CyberFieldLabel('Tipo de aula', required: true),
                        DropdownButtonFormField<String>(
                          value: _tipoAula,
                          decoration: const InputDecoration(hintText: 'Tipo'),
                          items: _tipos.map((e) => DropdownMenuItem(value: e.$1, child: Text(e.$2))).toList(),
                          onChanged: (v) => setState(() => _tipoAula = v),
                          validator: (v) => v == null ? 'Requerido' : null,
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const CyberFieldLabel('Estado', required: true),
                        DropdownButtonFormField<String>(
                          value: _estado,
                          decoration: const InputDecoration(hintText: 'Estado'),
                          items: _estados.map((e) => DropdownMenuItem(value: e.$1, child: Text(e.$2))).toList(),
                          onChanged: (v) => setState(() => _estado = v),
                          validator: (v) => v == null ? 'Requerido' : null,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              const CyberFieldLabel('Capacidad (personas)', required: true),
              TextFormField(
                controller: _capacidadCtrl,
                keyboardType: TextInputType.number,
                inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                decoration: const InputDecoration(hintText: 'Ej. 30'),
                validator: (v) {
                  if (v == null || v.isEmpty) return 'Campo requerido';
                  final n = int.tryParse(v);
                  if (n == null || n <= 0) return 'Debe ser mayor a 0';
                  return null;
                },
              ),
              const SizedBox(height: 16),
              const CyberFieldLabel('Equipamiento (opcional)'),
              const SizedBox(height: 8),
              _EquipamientoSelector(
                status: provider.equipamientosStatus,
                equipamientos: provider.equipamientos,
                selectedIds: _equipamientoIds,
                onToggle: (id, selected) {
                  setState(() {
                    if (selected) {
                      _equipamientoIds.add(id);
                    } else {
                      _equipamientoIds.remove(id);
                    }
                  });
                },
              ),
              const SizedBox(height: 16),
              const CyberFieldLabel('Descripción (opcional)'),
              TextFormField(
                controller: _descripcionCtrl,
                maxLines: 3,
                decoration: const InputDecoration(hintText: 'Descripción del aula…'),
              ),
              const SizedBox(height: 16),
              const CyberFieldLabel('Imagen (opcional)'),
              CyberImagePickerField(
                onTap: _pickImage,
                height: 140,
                localBytes: _imagenBytes,
                networkUrl: widget.aula?.imagenUrl != null
                    ? ApiService.buildMediaUrl(widget.aula!.imagenUrl)
                    : null,
              ),
              const SizedBox(height: 24),
              CyberButton(
                label: _isEdit ? 'Guardar cambios' : 'Crear aula',
                loading: isLoading,
                onPressed: _submit,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _EquipamientoSelector extends StatelessWidget {
  final AulaStatus status;
  final List<EquipamientoResumenEntity> equipamientos;
  final List<int> selectedIds;
  final void Function(int id, bool selected) onToggle;

  const _EquipamientoSelector({
    required this.status,
    required this.equipamientos,
    required this.selectedIds,
    required this.onToggle,
  });

  @override
  Widget build(BuildContext context) {
    if (status == AulaStatus.loading) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 10),
        child: Center(child: CircularProgressIndicator(color: AppTheme.primary)),
      );
    }
    if (status == AulaStatus.error) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 6),
        child: Text('No se pudo cargar el equipamiento.',
            style: TextStyle(color: AppTheme.textSecondary, fontSize: 13)),
      );
    }
    if (equipamientos.isEmpty) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 6),
        child: Text('Sin equipamiento disponible.',
            style: TextStyle(color: AppTheme.textSecondary, fontSize: 13)),
      );
    }
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppTheme.surfaceLight,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.border),
      ),
      child: Wrap(
        spacing: 8, runSpacing: 6,
        children: equipamientos.map((e) {
          final isSelected = selectedIds.contains(e.id);
          return FilterChip(
            label: Text(e.nombre),
            selected: isSelected,
            showCheckmark: true,
            checkmarkColor: Colors.white,
            selectedColor: AppTheme.primary,
            labelStyle: TextStyle(
              fontSize: 13,
              color: isSelected ? Colors.white : AppTheme.textPrimary,
              fontWeight: isSelected ? FontWeight.w600 : FontWeight.normal,
            ),
            backgroundColor: AppTheme.surface,
            side: BorderSide(color: isSelected ? AppTheme.primary : AppTheme.border),
            onSelected: (val) => onToggle(e.id, val),
          );
        }).toList(),
      ),
    );
  }
}
