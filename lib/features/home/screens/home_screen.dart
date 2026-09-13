import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../core/constants/app_roles.dart';
import '../../../core/theme/theme.dart';
import '../../../core/widgets/widgets.dart';
import '../../auth/providers/auth_provider.dart';
import '../providers/home_navigation_provider.dart';
import '../widgets/home_background.dart';
import '../widgets/home_bottom_nav.dart';
import '../widgets/home_drawer.dart';
import 'home_router.dart';

/// Pantalla principal de la aplicación - Shell navegación
/// Maneja la navegación entre diferentes módulos según el rol del usuario
/// Utiliza HomeNavigationProvider para el estado de navegación
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  bool _isDesktop(BuildContext context) =>
      MediaQuery.of(context).size.width >= 1000;

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final navProvider = context.watch<HomeNavigationProvider>();
    final user = auth.user;

    if (user == null) return _NoSessionView();

    final role = user.rol;
    final bool isManager = AppRoles.managers.contains(role);
    final bool isStaff = AppRoles.staff.contains(role);
    final bool isEstudiante = role == AppRoles.estudiante;

    final screens = HomeRouter.buildScreens(
      role: role,
      userId: user.id,
      isManager: isManager,
      isStaff: isStaff,
      isEstudiante: isEstudiante,
    );
    final drawerItems = HomeRouter.buildDrawerItems(
      isManager: isManager,
      isStaff: isStaff,
      isEstudiante: isEstudiante,
    );

    final safeIndex = navProvider.currentIndex.clamp(0, screens.length - 1);
    final isDesktop = _isDesktop(context);

    return Scaffold(
      // El drawer (perfil, editar perfil, logout, y las secciones propias
      // del rol) está disponible para TODOS los roles, no solo gestión.
      // Antes se ocultaba por completo para ESTUDIANTE, dejándolo sin
      // forma de ver/editar su perfil o cerrar sesión.
      drawer: !isDesktop
          ? _buildHomeDrawer(
              context: context,
              auth: auth,
              drawerItems: drawerItems,
              safeIndex: safeIndex,
              permanent: false,
            )
          : null,
      body: Stack(
        children: [
          const HomeBackground(),
          Row(
            children: [
              if (isDesktop) ...[
                AnimatedContainer(
                  duration: const Duration(milliseconds: 220),
                  curve: Curves.easeInOut,
                  width: navProvider.sidebarCollapsed ? 76 : 280,
                  child: _buildHomeDrawer(
                    context: context,
                    auth: auth,
                    drawerItems: drawerItems,
                    safeIndex: safeIndex,
                    permanent: true,
                    collapsed: navProvider.sidebarCollapsed,
                    onToggleCollapse: () => context
                        .read<HomeNavigationProvider>()
                        .toggleSidebarCollapsed(),
                  ),
                ),
                // Separación visual clara entre el panel de navegación y
                // el contenido, en vez de quedar pegados uno al otro.
                Container(width: 1, color: AppTheme.border.withValues(alpha: 0.6)),
              ],
              Expanded(
                child:
                    IndexedStack(index: safeIndex, children: screens),
              ),
            ],
          ),
          if (!isDesktop)
            // MODIFICACIÓN: en pantallas angostas (móvil, o ventana no
            // maximizada) el Drawer existía en el código -- perfil,
            // editar perfil y logout ya no se ocultan por rol -- pero no
            // había NINGUNA forma visible de abrirlo. El HomeBottomNav del
            // estudiante tiene 3 tabs fijos sin acceso al drawer; la
            // única vía era un swipe desde el borde, poco fiable en
            // Flutter Web y nada descubrible. Por eso se sentía
            // "bloqueado por completo" aunque el contenido ya estuviera
            // arreglado. Se usa un Builder para obtener un context
            // descendiente de ESTE Scaffold (el de HomeScreen, dueño del
            // drawer) y poder llamar Scaffold.of(context).openDrawer().
            Builder(
              builder: (innerContext) => _MobileMenuButton(
                onTap: () => Scaffold.of(innerContext).openDrawer(),
              ),
            ),
        ],
      ),
      bottomNavigationBar: isEstudiante
          ? HomeBottomNav(
              currentIndex: safeIndex,
              onTap: (index) =>
                  context.read<HomeNavigationProvider>().setCurrentIndex(index),
            )
          : null,
    );
  }

  /// Construye el drawer con los items basados en el rol
  HomeDrawer _buildHomeDrawer({
    required BuildContext context,
    required AuthProvider auth,
    required List<DrawerItem> drawerItems,
    required int safeIndex,
    required bool permanent,
    bool collapsed = false,
    VoidCallback? onToggleCollapse,
  }) =>
      HomeDrawer(
        auth: auth,
        items: drawerItems,
        currentIndex: safeIndex,
        onTap: (index) =>
            context.read<HomeNavigationProvider>().setCurrentIndex(index),
        permanent: permanent,
        collapsed: collapsed,
        onToggleCollapse: onToggleCollapse,
      );
}

// ── Sin sesión ────────────────────────────────────────────────────────────────
class _NoSessionView extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return CyberScaffold(
      child: Center(
        child: Padding(
          padding: const EdgeInsets.all(32),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.person_off, size: 56, color: AppTheme.primary),
              const SizedBox(height: 16),
              Text('No hay sesión activa',
                  style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: 20),
              CyberButton(
                label: 'Iniciar sesión',
                onPressed: () =>
                    Navigator.pushReplacementNamed(context, '/login'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

// ── Botón flotante para abrir el drawer en layouts angostos ────────────────
// Abajo-derecha a propósito: varias pantallas hijas (Asistente, Horarios)
// tienen su propio AppBar arriba -- ponerlo arriba chocaría con esos.
class _MobileMenuButton extends StatelessWidget {
  final VoidCallback onTap;
  const _MobileMenuButton({required this.onTap});

  @override
  Widget build(BuildContext context) {
    return Positioned(
      bottom: 16,
      right: 16,
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(28),
          child: Container(
            width: 52,
            height: 52,
            decoration: BoxDecoration(
              color: AppTheme.surface.withOpacity(0.92),
              shape: BoxShape.circle,
              border: Border.all(color: AppTheme.border),
              boxShadow: [
                BoxShadow(
                  color: AppTheme.glow.withOpacity(0.25),
                  blurRadius: 12,
                ),
              ],
            ),
            child: const Icon(
              Icons.menu_rounded,
              color: AppTheme.primary,
              size: 24,
            ),
          ),
        ),
      ),
    );
  }
}

