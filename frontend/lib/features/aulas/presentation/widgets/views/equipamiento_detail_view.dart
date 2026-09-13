// lib/features/aulas/presentation/widgets/views/equipamiento_detail_view.dart

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../../../core/api/api_service.dart';
import '../../../../../core/constants/app_roles.dart';
import '../../../../../core/theme/theme.dart';
import '../../../../../core/widgets/widgets.dart';
import '../../../../auth/providers/auth_provider.dart';
import '../../../domain/entities/equipamiento_entity.dart';
import '../../providers/equipamiento_provider.dart';
import 'equipamiento_form_view.dart';
import 'equipamiento_estado_badge.dart';

class EquipamientoDetailView extends StatefulWidget {
  final int equipamientoId;
  const EquipamientoDetailView({super.key, required this.equipamientoId});

  @override
  State<EquipamientoDetailView> createState() => _EquipamientoDetailViewState();
}

class _EquipamientoDetailViewState extends State<EquipamientoDetailView> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<EquipamientoProvider>().fetchEquipamiento(widget.equipamientoId);
    });
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<EquipamientoProvider>();
    final rol      = context.watch<AuthProvider>().user?.rol ?? '';
    final canWrite = AppRoles.managers.contains(rol);

    return Scaffold(
      appBar: AppBar(
        title: Text(provider.selected?.nombre ?? 'Detalle'),
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(1),
          child: Container(height: 1, color: AppTheme.border),
        ),
        actions: [
          if (canWrite && provider.selected != null) ...[
            IconButton(
              icon: const Icon(Icons.edit_outlined),
              tooltip: 'Editar',
              onPressed: () => Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => EquipamientoFormView(equipamiento: provider.selected)),
              ).then((_) => context.read<EquipamientoProvider>().fetchEquipamiento(widget.equipamientoId)),
            ),
            IconButton(
              icon: const Icon(Icons.delete_outline, color: Colors.redAccent),
              tooltip: 'Eliminar definitivamente',
              onPressed: () => _eliminar(context, provider.selected!),
            ),
          ],
        ],
      ),
      body: switch (provider.detailStatus) {
        EquipamientoStatus.loading || EquipamientoStatus.idle =>
          const Center(child: CircularProgressIndicator(color: AppTheme.primary)),
        EquipamientoStatus.error => CyberErrorView(
            message: provider.detailError ?? 'Error cargando equipamiento',
            onRetry: () => context.read<EquipamientoProvider>().fetchEquipamiento(widget.equipamientoId),
          ),
        EquipamientoStatus.success => _EquipamientoDetailBody(equip: provider.selected!),
      },
    );
  }

  Future<void> _eliminar(BuildContext context, EquipamientoDetalleEntity equip) async {
    final enUso = equip.totalAulas > 0;
    final confirmado = await confirmarEliminacionDefinitiva(
      context,
      entidad: 'el equipo "${equip.nombre}"',
      valorEsperado: equip.nombre,
      etiquetaCampo: 'el nombre exacto (${equip.nombre})',
      notaExtra: enUso
          ? 'Este equipo está asignado en ${equip.totalAulas} aula(s): al '
              'eliminarlo se quitará automáticamente de esas relaciones.'
          : null,
    );
    if (!confirmado || !context.mounted) return;

    final provider = context.read<EquipamientoProvider>();
    final ok = await provider.eliminarEquipamiento(equip.id, confirmarNombre: equip.nombre);
    if (!context.mounted) return;

    if (ok) {
      CyberSnackbar.success(context, 'Equipo eliminado definitivamente.');
      Navigator.pop(context);
    } else {
      CyberSnackbar.error(context, provider.deleteError ?? 'No se pudo eliminar el equipo.');
    }
  }
}

class _EquipamientoDetailBody extends StatelessWidget {
  final EquipamientoDetalleEntity equip;
  const _EquipamientoDetailBody({required this.equip});

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (equip.imagenUrl != null) ...[
            ClipRRect(
              borderRadius: BorderRadius.circular(16),
              child: Container(
                height: 240,
                width: double.infinity,
                color: AppTheme.surfaceLight,
                child: Image.network(
                  ApiService.buildMediaUrl(equip.imagenUrl)!,
                  fit: BoxFit.contain,
                  errorBuilder: (_, __, ___) => const SizedBox.shrink(),
                ),
              ),
            ),
            const SizedBox(height: 16),
          ],
          Row(
            children: [
              Expanded(
                child: Text(equip.nombre,
                    style: Theme.of(context).textTheme.headlineMedium?.copyWith(fontSize: 22)),
              ),
              equipamientoEstadoBadge(equip.estado, equip.estadoDisplay),
            ],
          ),
          const SizedBox(height: 20),
          Divider(color: AppTheme.border),
          const SizedBox(height: 12),
          CyberInfoList(
            items: [
              CyberInfoListItem(icon: Icons.inventory_2_outlined, label: 'Cantidad', value: '${equip.cantidad} unidades'),
              CyberInfoListItem(icon: Icons.flag_outlined, label: 'Estado', value: equip.estadoDisplay),
              if (equip.numeroSerie != null)
                CyberInfoListItem(icon: Icons.qr_code_outlined, label: 'N.º de serie', value: equip.numeroSerie!),
              if (equip.fechaAdquisicion != null)
                CyberInfoListItem(icon: Icons.calendar_today_outlined, label: 'Adquisición', value: equip.fechaAdquisicion!),
            ],
          ),
          const SizedBox(height: 20),
          if (equip.descripcion.isNotEmpty) ...[
            const CyberSectionLabel(label: 'Descripción'),
            const SizedBox(height: 8),
            Text(equip.descripcion, style: Theme.of(context).textTheme.bodyMedium),
          ],
        ],
      ),
    );
  }
}