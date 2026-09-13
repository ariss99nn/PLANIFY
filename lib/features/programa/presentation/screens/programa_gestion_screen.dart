// lib/features/programa/presentation/screens/programa_gestion_screen.dart
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../../core/role_helper.dart';
import '../../../../core/theme/theme.dart';
import '../../../../core/widgets/cyber_home_back_button.dart';
import '../../domain/entities/version_programa_entity.dart';
import '../providers/programa_provider.dart';
import '../providers/version_provider.dart';
import '../providers/modulo_provider.dart';
import '../widgets/views/programa_list_view.dart';
import '../widgets/views/programa_form_view.dart';
import '../widgets/views/modulo_list_view.dart';
import '../widgets/views/modulo_form_view.dart';

/// Punto de entrada único al módulo de programas.
///
/// Inyecta los tres providers del módulo —[ProgramaProvider],
/// [VersionProvider] y [ModuloProvider]— de modo que todas las
/// views descendientes los encuentren en el árbol sin necesidad
/// de providers globales o inyección adicional en main.dart.
///
/// La navegación interna entre listado → detalle → formularios se
/// gestiona mediante [Navigator.push] dentro de cada view. La única
/// excepción es la pestaña "Módulos": al no colgar de un programa o
/// versión concretos, se muestra como listado propio (búsqueda +
/// filtros por versión/estado) usando el CRUD de módulo que ya existía
/// en el backend/dominio pero no tenía una vista general en el frontend.
class ProgramaGestionScreen extends StatefulWidget {
  const ProgramaGestionScreen({super.key});

  @override
  State<ProgramaGestionScreen> createState() => _ProgramaGestionScreenState();
}

class _ProgramaGestionScreenState extends State<ProgramaGestionScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tabController;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _crearPrograma(BuildContext context, ProgramaProvider provider) async {
    final created = await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => ChangeNotifierProvider.value(
          value: provider,
          child: const ProgramaFormView(),
        ),
      ),
    );
    if (created != null) provider.fetchList();
  }

  Future<void> _crearModulo(BuildContext context) async {
    final versionProv = context.read<VersionProvider>();
    await versionProv.fetchVersionesForDropdown();
    if (!context.mounted) return;

    final elegida = await showModalBottomSheet<VersionResumenEntity>(
      context: context,
      isScrollControlled: true,
      builder: (_) => ChangeNotifierProvider.value(
        value: versionProv,
        child: const _VersionPickerSheet(),
      ),
    );
    if (elegida == null || !context.mounted) return;

    final moduloProv = context.read<ModuloProvider>();
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => ChangeNotifierProvider.value(
          value: moduloProv,
          child: ModuloFormView(
            versionId: elegida.id,
            versionNumero: elegida.numero,
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final canManage = isManagerRole(context);

    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => ProgramaProvider()),
        ChangeNotifierProvider(create: (_) => VersionProvider()),
        ChangeNotifierProvider(create: (_) => ModuloProvider()),
      ],
      child: Scaffold(
        appBar: AppBar(
          leading: const CyberHomeBackButton(),
          title: const Text('Programas'),
          bottom: TabBar(
            controller: _tabController,
            labelColor: AppTheme.primary,
            unselectedLabelColor: AppTheme.textSecondary,
            indicatorColor: AppTheme.primary,
            tabs: const [
              Tab(text: 'Programas', icon: Icon(Icons.school_outlined, size: 20)),
              Tab(text: 'Módulos', icon: Icon(Icons.view_module_outlined, size: 20)),
            ],
          ),
        ),
        floatingActionButton: canManage
            ? AnimatedBuilder(
                animation: _tabController,
                builder: (context, _) {
                  if (_tabController.index == 0) {
                    return Consumer<ProgramaProvider>(
                      builder: (context, provider, _) => FloatingActionButton.extended(
                        heroTag: 'fab_nuevo_programa',
                        onPressed: () => _crearPrograma(context, provider),
                        icon: const Icon(Icons.add),
                        label: const Text('Nuevo programa'),
                        backgroundColor: AppTheme.primary,
                        foregroundColor: AppTheme.background,
                      ),
                    );
                  }
                  return FloatingActionButton.extended(
                    heroTag: 'fab_nuevo_modulo',
                    onPressed: () => _crearModulo(context),
                    icon: const Icon(Icons.add),
                    label: const Text('Nuevo módulo'),
                    backgroundColor: AppTheme.primary,
                    foregroundColor: AppTheme.background,
                  );
                },
              )
            : null,
        body: TabBarView(
          controller: _tabController,
          children: const [
            ProgramaListView(),
            ModuloListView(),
          ],
        ),
      ),
    );
  }
}

/// Bottom sheet para elegir la versión a la que pertenecerá el módulo
/// nuevo. Un módulo siempre cuelga de una versión concreta -- por eso
/// crear desde el listado general de módulos exige elegirla primero,
/// en vez de exponer un formulario "huérfano".
class _VersionPickerSheet extends StatelessWidget {
  const _VersionPickerSheet();

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<VersionProvider>();

    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 12),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              '¿A qué versión pertenece el nuevo módulo?',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 12),
            if (provider.isLoadingDropdown)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 24),
                child: Center(child: CircularProgressIndicator(color: AppTheme.primary)),
              )
            else if (provider.dropdownError != null)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 16),
                child: Text(
                  provider.dropdownError!,
                  style: const TextStyle(color: Colors.redAccent),
                ),
              )
            else if (provider.dropdownItems.isEmpty)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 16),
                child: Text(
                  'Todavía no hay versiones creadas. Crea una versión de un '
                  'programa antes de agregar módulos.',
                  style: TextStyle(color: AppTheme.textSecondary),
                ),
              )
            else
              Flexible(
                child: ListView.builder(
                  shrinkWrap: true,
                  itemCount: provider.dropdownItems.length,
                  itemBuilder: (context, index) {
                    final v = provider.dropdownItems[index];
                    return ListTile(
                      leading: const Icon(Icons.dns_outlined, color: AppTheme.primary),
                      title: Text('${v.programaNombre} · v${v.numero}'),
                      subtitle: Text(
                        v.vigente ? 'Vigente' : 'No vigente',
                        style: const TextStyle(fontSize: 12),
                      ),
                      onTap: () => Navigator.pop(context, v),
                    );
                  },
                ),
              ),
          ],
        ),
      ),
    );
  }
}
