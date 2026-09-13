import 'package:flutter/material.dart';
import '../theme/theme.dart';

class CyberDialog {
  static Future<void> error({
    required BuildContext context,
    required String title,
    required String message,
    IconData icon = Icons.person_off_outlined,
    String buttonLabel = 'Entendido',
  }) {
    return showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (_) => AlertDialog(
        backgroundColor: AppTheme.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: const BorderSide(color: AppTheme.border),
        ),
        icon: Icon(icon, color: Colors.redAccent, size: 48),
        title: Text(title),
        content: Text(
          message,
          style: const TextStyle(color: AppTheme.textSecondary, height: 1.5),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: Text(buttonLabel),
          ),
        ],
      ),
    );
  }

  static Future<T?> confirm<T>({
    required BuildContext context,
    required String title,
    required String message,
    String confirmLabel = 'Confirmar',
    String cancelLabel  = 'Cancelar',
    IconData icon       = Icons.help_outline,
    bool destructive    = false,
  }) {
    return showDialog<T>(
      context: context,
      builder: (_) => AlertDialog(
        backgroundColor: AppTheme.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: const BorderSide(color: AppTheme.border),
        ),
        icon: Icon(
          icon,
          color: destructive ? Colors.redAccent : AppTheme.primary,
          size: 40,
        ),
        title: Text(title),
        content: Text(
          message,
          style: const TextStyle(color: AppTheme.textSecondary, height: 1.5),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: Text(cancelLabel),
          ),
          ElevatedButton(
            style: destructive
                ? ElevatedButton.styleFrom(
                    backgroundColor: Colors.red.shade800,
                    foregroundColor: Colors.white,
                  )
                : null,
            onPressed: () => Navigator.of(context).pop(true),
            child: Text(confirmLabel),
          ),
        ],
      ),
    );
  }

  /// Segunda confirmación del patrón "escribe para confirmar" (mismo estilo
  /// que usan GitHub/GitLab en acciones destructivas): el botón de
  /// confirmar queda deshabilitado hasta que el texto escrito coincida
  /// exactamente con [valorEsperado].
  static Future<bool> confirmWithText({
    required BuildContext context,
    required String title,
    required String message,
    required String valorEsperado,
    String label        = 'Escribe para confirmar',
    String confirmLabel = 'Eliminar definitivamente',
    String cancelLabel  = 'Cancelar',
    IconData icon       = Icons.delete_forever,
  }) async {
    final ctrl = TextEditingController();
    final result = await showDialog<bool>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setDialogState) {
          final coincide =
              ctrl.text.trim().toLowerCase() == valorEsperado.trim().toLowerCase();
          return AlertDialog(
            backgroundColor: AppTheme.surface,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(20),
              side: const BorderSide(color: AppTheme.border),
            ),
            icon: Icon(icon, color: Colors.redAccent, size: 40),
            title: Text(title),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(message,
                    style: const TextStyle(color: AppTheme.textSecondary, height: 1.5)),
                const SizedBox(height: 12),
                TextField(
                  controller: ctrl,
                  autofocus: true,
                  decoration: InputDecoration(labelText: label),
                  onChanged: (_) => setDialogState(() {}),
                ),
              ],
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(context).pop(false),
                child: Text(cancelLabel),
              ),
              ElevatedButton(
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.red.shade800,
                  foregroundColor: Colors.white,
                ),
                onPressed: coincide ? () => Navigator.of(context).pop(true) : null,
                child: Text(confirmLabel),
              ),
            ],
          );
        },
      ),
    );
    return result ?? false;
  }
}