// lib/core/widgets/cyber_square_thumb.dart

import 'package:flutter/material.dart';
import '../theme/theme.dart';

/// Miniatura cuadrada reutilizable para tarjetas de grid (bloques, aulas,
/// equipamiento, etc). Muestra la imagen de red si existe; si no, cae a un
/// ícono centrado sobre fondo sutil.
class CyberSquareThumb extends StatelessWidget {
  final String? imageUrl;
  final IconData fallbackIcon;
  final double borderRadius;

  const CyberSquareThumb({
    super.key,
    required this.imageUrl,
    required this.fallbackIcon,
    this.borderRadius = 14,
  });

  @override
  Widget build(BuildContext context) {
    final url = imageUrl;
    return ClipRRect(
      borderRadius: BorderRadius.circular(borderRadius),
      child: AspectRatio(
        aspectRatio: 1,
        child: Container(
          color: AppTheme.surfaceLight,
          child: url != null && url.isNotEmpty
              ? Image.network(
                  url,
                  fit: BoxFit.cover,
                  errorBuilder: (_, __, ___) => _fallback(),
                  loadingBuilder: (ctx, child, progress) {
                    if (progress == null) return child;
                    return _fallback(loading: true);
                  },
                )
              : _fallback(),
        ),
      ),
    );
  }

  Widget _fallback({bool loading = false}) {
    return Center(
      child: loading
          ? const SizedBox(
              width: 20, height: 20,
              child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.primary),
            )
          : Icon(fallbackIcon, color: AppTheme.primary, size: 30),
    );
  }
}
