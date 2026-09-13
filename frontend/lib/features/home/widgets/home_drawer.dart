import 'package:flutter/material.dart';

import '../../../core/api/api_service.dart';
import '../../../core/theme/theme.dart';
import '../../../core/widgets/widgets.dart';
import '../../auth/providers/auth_provider.dart';
import '../screens/home_router.dart';

class HomeDrawer extends StatelessWidget {
  final AuthProvider     auth;
  final List<DrawerItem> items;
  final int              currentIndex;
  final ValueChanged<int> onTap;
  final bool             permanent;
  /// Solo aplica cuando [permanent] es true (desktop): la barra lateral
  /// nunca se oculta del todo, se colapsa a un riel de solo iconos.
  final bool             collapsed;
  final VoidCallback?    onToggleCollapse;

  const HomeDrawer({
    super.key,
    required this.auth,
    required this.items,
    required this.currentIndex,
    required this.onTap,
    required this.permanent,
    this.collapsed = false,
    this.onToggleCollapse,
  });

  bool get _isRail => permanent && collapsed;

  @override
  Widget build(BuildContext context) {
    final user      = auth.user!;
    final avatarUrl = ApiService.buildMediaUrl(user.imagenUrl);

    return Drawer(
      elevation:       permanent ? 0 : 4,
      backgroundColor: AppTheme.surface.withValues(alpha: 0.92),
      child: SafeArea(
        child: Column(
          children: [
            const SizedBox(height: 12),
            _Header(permanent: permanent, isRail: _isRail, onToggleCollapse: onToggleCollapse),
            SizedBox(height: _isRail ? 16 : 24),
            _Avatar(avatarUrl: avatarUrl, isRail: _isRail),
            if (!_isRail) ...[
              const SizedBox(height: 12),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 12),
                child: Text(
                  user.nombreCompleto,
                  style: Theme.of(context)
                      .textTheme
                      .titleLarge
                      ?.copyWith(fontSize: 16),
                  textAlign: TextAlign.center,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(height: 4),
              Text(user.email,
                  style: Theme.of(context).textTheme.bodySmall,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis),
              const SizedBox(height: 8),
              TextButton.icon(
                onPressed: () =>
                    Navigator.pushNamed(context, '/edit-profile'),
                icon: const Icon(Icons.edit_outlined,
                    size: 16, color: AppTheme.primary),
                label: const Text('Editar perfil'),
              ),
            ],
            Divider(color: AppTheme.border, height: 28, indent: _isRail ? 16 : 20, endIndent: _isRail ? 16 : 20),
            Expanded(
              child: _NavList(
                items:        items,
                currentIndex: currentIndex,
                permanent:    permanent,
                isRail:       _isRail,
                onTap:        onTap,
              ),
            ),
            Divider(color: AppTheme.border, height: 1, indent: _isRail ? 16 : 20, endIndent: _isRail ? 16 : 20),
            const SizedBox(height: 8),
            _LogoutTile(auth: auth, permanent: permanent, isRail: _isRail),
            const SizedBox(height: 8),
          ],
        ),
      ),
    );
  }
}

class _Header extends StatelessWidget {
  final bool permanent;
  final bool isRail;
  final VoidCallback? onToggleCollapse;

  const _Header({required this.permanent, required this.isRail, this.onToggleCollapse});

  @override
  Widget build(BuildContext context) {
    final logo = Row(
      mainAxisSize: isRail ? MainAxisSize.min : MainAxisSize.max,
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        const Icon(Icons.bolt_rounded, color: AppTheme.primary, size: 22),
        if (!isRail) ...[
          const SizedBox(width: 6),
          Flexible(
            child: Text(
              'PLANIFY',
              overflow: TextOverflow.ellipsis,
              style: Theme.of(context)
                  .textTheme
                  .headlineMedium
                  ?.copyWith(fontSize: 20, letterSpacing: 1.4),
            ),
          ),
        ],
      ],
    );

    if (!permanent) {
      // Móvil: el drawer es un overlay temporal, sin control de colapso.
      return Padding(
        padding: const EdgeInsets.symmetric(horizontal: 20),
        child: logo,
      );
    }

    if (isRail) {
      return Column(
        children: [
          logo,
          const SizedBox(height: 10),
          _ToggleButton(collapsed: true, onTap: onToggleCollapse),
        ],
      );
    }

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12),
      child: Row(
        children: [
          Expanded(child: logo),
          _ToggleButton(collapsed: false, onTap: onToggleCollapse),
        ],
      ),
    );
  }
}

class _ToggleButton extends StatelessWidget {
  final bool collapsed;
  final VoidCallback? onTap;
  const _ToggleButton({required this.collapsed, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return Tooltip(
      message: collapsed ? 'Expandir menú' : 'Colapsar menú',
      child: Material(
        color: AppTheme.surfaceLight,
        shape: const CircleBorder(),
        child: InkWell(
          customBorder: const CircleBorder(),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(8),
            child: Icon(
              Icons.menu_rounded,
              size: 18,
              color: AppTheme.textSecondary,
            ),
          ),
        ),
      ),
    );
  }
}

class _Avatar extends StatelessWidget {
  final String? avatarUrl;
  final bool isRail;
  const _Avatar({required this.avatarUrl, required this.isRail});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: () => Navigator.pushNamed(context, '/profile'),
      child: CyberProfileAvatar(imageUrl: avatarUrl, radius: isRail ? 14 : 42),
    );
  }
}

class _NavList extends StatelessWidget {
  final List<DrawerItem> items;
  final int              currentIndex;
  final bool             permanent;
  final bool             isRail;
  final ValueChanged<int> onTap;

  const _NavList({
    required this.items,
    required this.currentIndex,
    required this.permanent,
    required this.isRail,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return ListView.builder(
      padding:   const EdgeInsets.symmetric(vertical: 4),
      itemCount: items.length,
      itemBuilder: (_, index) {
        final item     = items[index];
        final selected = currentIndex == index;

        if (isRail) {
          return Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
            child: Tooltip(
              message: item.label,
              waitDuration: const Duration(milliseconds: 400),
              child: Material(
                color: selected ? AppTheme.primary.withValues(alpha: 0.14) : Colors.transparent,
                borderRadius: BorderRadius.circular(12),
                child: InkWell(
                  borderRadius: BorderRadius.circular(12),
                  onTap: () => onTap(index),
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Icon(
                      item.icon,
                      color: selected ? AppTheme.primary : AppTheme.textSecondary,
                      size: 20,
                    ),
                  ),
                ),
              ),
            ),
          );
        }

        return Padding(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
          child: ListTile(
            shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12)),
            leading: Icon(
              item.icon,
              color: selected ? AppTheme.primary : AppTheme.textSecondary,
              size: 20,
            ),
            title: Text(
              item.label,
              style: TextStyle(
                fontSize:   14,
                color:      selected ? AppTheme.primary : AppTheme.textPrimary,
                fontWeight: selected ? FontWeight.w600 : FontWeight.normal,
              ),
            ),
            selected:          selected,
            selectedTileColor: AppTheme.primary.withValues(alpha: 0.1),
            onTap: () {
              onTap(index);
              if (!permanent) Navigator.pop(context);
            },
          ),
        );
      },
    );
  }
}

class _LogoutTile extends StatelessWidget {
  final AuthProvider auth;
  final bool         permanent;
  final bool         isRail;
  const _LogoutTile({required this.auth, required this.permanent, required this.isRail});

  Future<void> _handleLogout(BuildContext context) async {
    if (!permanent) Navigator.pop(context);
    final confirm = await CyberDialog.confirm(
      context: context,
      icon:         Icons.logout,
      title:        'Cerrar sesión',
      message:      '¿Estás seguro de que quieres cerrar sesión?',
      confirmLabel: 'Cerrar sesión',
      destructive:  true,
    );
    if (confirm == true && context.mounted) {
      await auth.logout();
      if (!context.mounted) return;
      Navigator.pushNamedAndRemoveUntil(
          context, '/login', (_) => false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (isRail) {
      return Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12),
        child: Tooltip(
          message: 'Cerrar sesión',
          child: Material(
            color: Colors.transparent,
            child: InkWell(
              borderRadius: BorderRadius.circular(12),
              onTap: () => _handleLogout(context),
              child: const Padding(
                padding: EdgeInsets.all(12),
                child: Icon(Icons.logout, color: Colors.redAccent, size: 20),
              ),
            ),
          ),
        ),
      );
    }

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 10),
      child: ListTile(
        shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12)),
        leading: const Icon(Icons.logout, color: Colors.redAccent, size: 20),
        title: const Text('Cerrar sesión',
            style: TextStyle(color: Colors.redAccent, fontSize: 14)),
        onTap: () => _handleLogout(context),
      ),
    );
  }
}
