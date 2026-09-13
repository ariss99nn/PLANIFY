import 'package:flutter/material.dart';
import 'cyber_dialog.dart';

/// Flujo estándar de doble confirmación para eliminar definitivamente una
/// entidad: 1) advertencia explícita de que es irreversible, 2) escribir el
/// valor exacto (código o nombre) de la entidad a eliminar. El backend
/// vuelve a validar ambas cosas; esto solo evita un viaje al servidor en
/// vano y guía al usuario.
///
/// Devuelve `true` solo si ambos pasos fueron confirmados.
Future<bool> confirmarEliminacionDefinitiva(
  BuildContext context, {
  required String entidad,
  required String valorEsperado,
  String etiquetaCampo = 'el código',
  String? notaExtra,
}) async {
  final advertido = await CyberDialog.confirm<bool>(
    context: context,
    title: 'Eliminar definitivamente',
    message: 'Esta acción es IRREVERSIBLE. Se eliminará permanentemente '
        '$entidad y no podrá recuperarse.'
        '${notaExtra != null ? '\n\n$notaExtra' : ''}'
        '\n\n¿Deseas continuar?',
    confirmLabel: 'Continuar',
    cancelLabel: 'Cancelar',
    icon: Icons.warning_amber_rounded,
    destructive: true,
  );
  if (advertido != true || !context.mounted) return false;

  return CyberDialog.confirmWithText(
    context: context,
    title: 'Confirma escribiendo $etiquetaCampo',
    message: 'Para confirmar, escribe exactamente:\n$valorEsperado',
    valorEsperado: valorEsperado,
    label: etiquetaCampo,
  );
}
