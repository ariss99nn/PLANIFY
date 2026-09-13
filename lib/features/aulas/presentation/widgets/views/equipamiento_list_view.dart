// lib/features/aulas/presentation/widgets/views/equipamiento_list_view.dart

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../../../core/api/api_service.dart';
import '../../../../../core/theme/theme.dart';
import '../../../../../core/widgets/widgets.dart';
import '../../../domain/entities/equipamiento_entity.dart';
import '../../providers/equipamiento_provider.dart';
import 'equipamiento_detail_view.dart';
import 'equipamiento_form_view.dart';
import 'equipamiento_estado_badge.dart';

const _estados = [
  ('FUNC', 'Funcional'),
  ('DAN',  'Dañado'),
  ('MANT', 'En mantenimiento'),
];

class EquipamientoListView extends StatefulWidget {
  final bool canWrite;
  const EquipamientoListView({required this.canWrite, super.key});

  @override
  State<EquipamientoListView> createState() => _EquipamientoListViewState();
}

class _EquipamientoListViewState extends State<EquipamientoListView>
    with AutomaticKeepAliveClientMixin {
  final _searchCtrl = TextEditingController();
  String? _estadoFiltro;

  @override
  bool get wantKeepAlive => true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback(
        (_) => context.read<EquipamientoProvider>().fetchEquipamientos());
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  void _applyFiltros() => context.read<EquipamientoProvider>().setFiltros(
        search: _searchCtrl.text.trim(),
        estado: _estadoFiltro,
      );

  void _clearFiltros() {
    _searchCtrl.clear();
    setState(() => _estadoFiltro = null);
    context.read<EquipamientoProvider>().clearFiltros();
  }

  @override
  Widget build(BuildContext context) {
    super.build(context); // requerido por AutomaticKeepAliveClientMixin
    return Column(
      children: [
        _FiltrosBar(
          searchCtrl:      _searchCtrl,
          estadoFiltro:    _estadoFiltro,
          onEstadoChanged: (v) => setState(() => _estadoFiltro = v),
          onApply:         _applyFiltros,
          onClear:         _clearFiltros,
          onRefresh:       () => context.read<EquipamientoProvider>().fetchEquipamientos(),
        ),
        Expanded(child: _EquipamientoListBody(canWrite: widget.canWrite)),
      ],
    );
  }
}

class _FiltrosBar extends StatelessWidget {
  final TextEditingController searchCtrl;
  final String? estadoFiltro;
  final ValueChanged<String?> onEstadoChanged;
  final VoidCallback onApply;
  final VoidCallback onClear;
  final VoidCallback onRefresh;

  const _FiltrosBar({
    required this.searchCtrl,
    required this.estadoFiltro,
    required this.onEstadoChanged,
    required this.onApply,
    required this.onClear,
    required this.onRefresh,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      color: AppTheme.surface.withOpacity(0.6),
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
      child: Column(
        children: [
          CyberSearchBar(
            controller: searchCtrl,
            hint: 'Buscar por nombre, descripción o serie…',
            onSubmitted: (_) => onApply(),
            onClear: () { searchCtrl.clear(); onApply(); },
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: CyberDropdownFilter<String>(
                  hint: 'Estado',
                  value: estadoFiltro,
                  items: _estados.toList(),
                  onChanged: onEstadoChanged,
                ),
              ),
              const SizedBox(width: 8),
              ElevatedButton(
                onPressed: onApply,
                style: ElevatedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                  minimumSize: const Size(0, 0),
                ),
                child: const Text('Filtrar'),
              ),
              const SizedBox(width: 4),
              IconButton(
                icon: const Icon(Icons.clear, color: AppTheme.textSecondary),
                tooltip: 'Limpiar filtros',
                onPressed: onClear,
              ),
              IconButton(
                icon: const Icon(Icons.refresh_rounded, color: AppTheme.primary),
                tooltip: 'Actualizar',
                onPressed: onRefresh,
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _EquipamientoListBody extends StatelessWidget {
  final bool canWrite;
  const _EquipamientoListBody({required this.canWrite});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<EquipamientoProvider>();

    return switch (provider.listStatus) {
      EquipamientoStatus.idle    => const SizedBox.shrink(),
      EquipamientoStatus.loading => const Center(
          child: CircularProgressIndicator(color: AppTheme.primary)),
      EquipamientoStatus.error => CyberErrorView(
          message: provider.listError ?? 'Error desconocido',
          onRetry: () => context.read<EquipamientoProvider>().fetchEquipamientos(),
        ),
      EquipamientoStatus.success when provider.equipamientos.isEmpty => const CyberEmptyView(
          icon: Icons.devices_other_outlined,
          title: 'No hay equipamiento',
          subtitle: 'Prueba ajustando los filtros',
        ),
      _ => NotificationListener<ScrollNotification>(
          onNotification: (notification) {
            if (notification.metrics.pixels >=
                notification.metrics.maxScrollExtent - 200) {
              context.read<EquipamientoProvider>().loadMoreEquipamientos();
            }
            return true;
          },
          child: RefreshIndicator(
            color: AppTheme.primary,
            onRefresh: () => context.read<EquipamientoProvider>().fetchEquipamientos(),
            child: GridView.builder(
              padding: const EdgeInsets.all(16),
              gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                maxCrossAxisExtent: 190,
                mainAxisSpacing: 14,
                crossAxisSpacing: 14,
                childAspectRatio: 0.60,
              ),
              itemCount: provider.equipamientos.length + (provider.hasMore ? 1 : 0),
              itemBuilder: (ctx, i) {
                if (i >= provider.equipamientos.length) {
                  return const _LoadMoreIndicator();
                }
                return _EquipamientoCard(equip: provider.equipamientos[i], canWrite: canWrite);
              },
            ),
          ),
        ),
    };
  }
}

class _LoadMoreIndicator extends StatelessWidget {
  const _LoadMoreIndicator();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: SizedBox(
        width: 22,
        height: 22,
        child: CircularProgressIndicator(strokeWidth: 2.4, color: AppTheme.primary),
      ),
    );
  }
}

class _EquipamientoCard extends StatelessWidget {
  final EquipamientoResumenEntity equip;
  final bool canWrite;
  const _EquipamientoCard({required this.equip, required this.canWrite});

  void _openEditForm(BuildContext context) async {
    final provider = context.read<EquipamientoProvider>();
    await provider.fetchEquipamiento(equip.id);
    if (!context.mounted) return;
    final full = provider.selected;
    if (full == null) return;
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => EquipamientoFormView(equipamiento: full)),
    );
    if (context.mounted) provider.fetchEquipamientos();
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => Navigator.push(
          context,
          MaterialPageRoute(builder: (_) => EquipamientoDetailView(equipamientoId: equip.id)),
        ).then((_) => context.read<EquipamientoProvider>().fetchEquipamientos()),
        child: Padding(
          padding: const EdgeInsets.all(10),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Stack(
                children: [
                  CyberSquareThumb(
                    imageUrl: ApiService.buildMediaUrl(equip.imagenUrl),
                    fallbackIcon: Icons.devices_other,
                  ),
                  if (canWrite)
                    Positioned(
                      left: 2, top: 2,
                      child: _MiniIconButton(
                        icon: Icons.edit_outlined,
                        onTap: () => _openEditForm(context),
                      ),
                    ),
                ],
              ),
              const SizedBox(height: 8),
              Text(equip.nombre,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14, color: AppTheme.textPrimary)),
              const SizedBox(height: 4),
              Row(
                children: [
                  const Icon(Icons.inventory_2_outlined, size: 12, color: AppTheme.textSecondary),
                  const SizedBox(width: 3),
                  Text('x${equip.cantidad}',
                      style: const TextStyle(fontSize: 11, color: AppTheme.textSecondary)),
                ],
              ),
              const SizedBox(height: 4),
              equipamientoEstadoBadge(equip.estado, equip.estadoDisplay),
            ],
          ),
        ),
      ),
    );
  }
}

class _MiniIconButton extends StatelessWidget {
  final IconData icon;
  final VoidCallback onTap;
  const _MiniIconButton({required this.icon, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.black.withValues(alpha: 0.55),
      shape: const CircleBorder(),
      child: InkWell(
        customBorder: const CircleBorder(),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(6),
          child: Icon(icon, size: 15, color: Colors.white),
        ),
      ),
    );
  }
}