import 'package:flutter/material.dart';

/// Provider para manejar el estado de navegación del Home
/// Controla el índice actual y si la barra lateral (desktop) está colapsada
/// a un modo compacto de solo iconos.
class HomeNavigationProvider extends ChangeNotifier {
  int _currentIndex = 0;
  bool _sidebarCollapsed = false;

  int get currentIndex => _currentIndex;
  bool get sidebarCollapsed => _sidebarCollapsed;

  /// Cambiar el índice de la pantalla actual
  void setCurrentIndex(int index) {
    if (_currentIndex != index) {
      _currentIndex = index;
      notifyListeners();
    }
  }

  /// Alternar entre la barra lateral expandida (con etiquetas) y colapsada
  /// (solo iconos). La barra siempre permanece visible en desktop.
  void toggleSidebarCollapsed() {
    _sidebarCollapsed = !_sidebarCollapsed;
    notifyListeners();
  }

  /// Resetear a valores por defecto
  void reset() {
    _currentIndex = 0;
    _sidebarCollapsed = false;
    notifyListeners();
  }
}
