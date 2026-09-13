import 'package:flutter/material.dart';
import '../theme/theme.dart';

/// Fila de datos para [CyberInfoList]: icono + etiqueta a la izquierda,
/// valor a la derecha.
class CyberInfoListItem {
  final IconData icon;
  final String label;
  final String value;

  const CyberInfoListItem({
    required this.icon,
    required this.label,
    required this.value,
  });
}

/// Lista de datos en formato "ficha técnica": una sola tarjeta con filas
/// separadas por líneas finas (etiqueta + valor), en vez de celdas
/// cuadradas independientes. Pensada para pantallas de detalle.
class CyberInfoList extends StatelessWidget {
  final List<CyberInfoListItem> items;

  const CyberInfoList({super.key, required this.items});

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: AppTheme.surfaceLight,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.border.withValues(alpha: 0.6)),
      ),
      child: Column(
        children: [
          for (int i = 0; i < items.length; i++) ...[
            if (i > 0)
              Divider(
                height: 1,
                thickness: 1,
                color: AppTheme.border.withValues(alpha: 0.4),
                indent: 16,
                endIndent: 16,
              ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
              child: Row(
                children: [
                  Icon(items[i].icon, size: 18, color: AppTheme.primary),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Text(
                      items[i].label,
                      style: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Flexible(
                    child: Text(
                      items[i].value,
                      textAlign: TextAlign.right,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w600,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}
