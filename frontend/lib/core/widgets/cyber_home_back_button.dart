// lib/core/widgets/cyber_home_back_button.dart

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../features/home/providers/home_navigation_provider.dart';

/// Botón de retorno para pantallas raíz de un módulo (las que cuelgan
/// directamente del IndexedStack de HomeScreen, sin ruta que hacer pop).
///
/// Si la pantalla fue alcanzada vía [Navigator.push] (p.ej. como sub-ruta
/// desde otra pantalla), delega en el back automático de Flutter
/// ([BackButton], que hace pop). Si no hay nada que hacer pop -- caso
/// normal para estas pantallas, servidas por HomeScreen sin Navigator --
/// vuelve al Dashboard (índice 0) vía [HomeNavigationProvider].
class CyberHomeBackButton extends StatelessWidget {
  final String tooltip;
  const CyberHomeBackButton({super.key, this.tooltip = 'Volver al inicio'});

  @override
  Widget build(BuildContext context) {
    if (Navigator.canPop(context)) {
      return const BackButton();
    }
    return IconButton(
      icon: const Icon(Icons.arrow_back_rounded),
      tooltip: tooltip,
      onPressed: () =>
          context.read<HomeNavigationProvider>().setCurrentIndex(0),
    );
  }
}
