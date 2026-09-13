// lib/core/widgets/cyber_bar_chart.dart
//
// MODIFICACIÓN (Módulo 6 - Analítica): gráfico de barras reutilizable,
// escrito en Flutter puro (CustomPainter) para no depender de un paquete
// de charts que no estaba confirmado en el pubspec del proyecto. Soporta
// tanto barras simples como grupos comparativos (varias series por
// categoría, ej. "Lectiva vs Productiva" por programa).
import 'package:flutter/material.dart';
import '../theme/theme.dart';

/// Un valor con nombre dentro de una categoría (una barra dentro de un
/// grupo). `color` opcional -- si no se da, se usa la paleta por defecto.
class BarValue {
  final String label;
  final double value;
  final Color? color;
  const BarValue({required this.label, required this.value, this.color});
}

/// Una categoría del eje X, con una o más barras (comparativo si > 1).
class BarGroup {
  final String label;
  final List<BarValue> values;
  const BarGroup({required this.label, required this.values});
}

class CyberBarChart extends StatefulWidget {
  final List<BarGroup> groups;
  final double height;
  final String Function(double)? formatValue;

  const CyberBarChart({
    super.key,
    required this.groups,
    this.height = 220,
    this.formatValue,
  });

  @override
  State<CyberBarChart> createState() => _CyberBarChartState();
}

class _CyberBarChartState extends State<CyberBarChart> {
  int? _hoverGroup;
  int? _hoverBar;

  static const _palette = [
    AppTheme.primary,
    AppTheme.accent,
    Color(0xFFFFC542),
    Color(0xFFFF6B6B),
  ];

  @override
  Widget build(BuildContext context) {
    if (widget.groups.isEmpty) {
      return SizedBox(
        height: widget.height,
        child: const Center(
          child: Text('Sin datos para graficar',
              style: TextStyle(color: AppTheme.textSecondary)),
        ),
      );
    }

    final maxValue = widget.groups
        .expand((g) => g.values)
        .map((v) => v.value)
        .fold<double>(0, (a, b) => a > b ? a : b);
    final ceiling = maxValue <= 0 ? 1.0 : maxValue * 1.15;

    return SizedBox(
      height: widget.height,
      child: LayoutBuilder(
        builder: (context, constraints) {
          return GestureDetector(
            onTapUp: (details) => _handleTap(details.localPosition, constraints.biggest),
            child: MouseRegion(
              onHover: (e) => _handleHover(e.localPosition, constraints.biggest),
              onExit: (_) => setState(() {
                _hoverGroup = null;
                _hoverBar = null;
              }),
              child: CustomPaint(
                size: constraints.biggest,
                painter: _BarChartPainter(
                  groups: widget.groups,
                  ceiling: ceiling,
                  palette: _palette,
                  hoverGroup: _hoverGroup,
                  hoverBar: _hoverBar,
                  formatValue: widget.formatValue ?? (v) => v.toStringAsFixed(0),
                ),
              ),
            ),
          );
        },
      ),
    );
  }

  void _handleTap(Offset pos, Size size) => _resolveHover(pos, size, persist: true);
  void _handleHover(Offset pos, Size size) => _resolveHover(pos, size, persist: false);

  void _resolveHover(Offset pos, Size size, {required bool persist}) {
    final geo = _BarChartPainter.geometry(size, widget.groups.length);
    if (pos.dy > geo.plotBottom || pos.dx < geo.plotLeft) return;
    final groupWidth = (size.width - geo.plotLeft) / widget.groups.length;
    final groupIndex = ((pos.dx - geo.plotLeft) / groupWidth).floor();
    if (groupIndex < 0 || groupIndex >= widget.groups.length) return;
    final group = widget.groups[groupIndex];
    if (group.values.isEmpty) return;
    final barWidth = groupWidth / (group.values.length + 1);
    final localX = pos.dx - geo.plotLeft - groupIndex * groupWidth;
    final barIndex = ((localX - barWidth / 2) / barWidth).floor().clamp(0, group.values.length - 1);
    setState(() {
      _hoverGroup = groupIndex;
      _hoverBar = barIndex;
    });
  }
}

class _ChartGeometry {
  final double plotLeft;
  final double plotBottom;
  const _ChartGeometry(this.plotLeft, this.plotBottom);
}

class _BarChartPainter extends CustomPainter {
  final List<BarGroup> groups;
  final double ceiling;
  final List<Color> palette;
  final int? hoverGroup;
  final int? hoverBar;
  final String Function(double) formatValue;

  _BarChartPainter({
    required this.groups,
    required this.ceiling,
    required this.palette,
    required this.hoverGroup,
    required this.hoverBar,
    required this.formatValue,
  });

  static _ChartGeometry geometry(Size size, int groupCount) =>
      _ChartGeometry(40, size.height - 28);

  @override
  void paint(Canvas canvas, Size size) {
    final geo = geometry(size, groups.length);
    final plotTop = 12.0;
    final plotHeight = geo.plotBottom - plotTop;
    final plotWidth = size.width - geo.plotLeft;

    // ── Ejes / grilla horizontal (4 líneas) ──────────────────────────────
    final gridPaint = Paint()
      ..color = AppTheme.border.withOpacity(0.4)
      ..strokeWidth = 1;
    final labelStyle = TextStyle(color: AppTheme.textSecondary, fontSize: 10);

    for (int i = 0; i <= 4; i++) {
      final y = plotTop + plotHeight * (i / 4);
      canvas.drawLine(Offset(geo.plotLeft, y), Offset(size.width, y), gridPaint);
      final value = ceiling * (1 - i / 4);
      final tp = TextPainter(
        text: TextSpan(text: formatValue(value), style: labelStyle),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, Offset(0, y - tp.height / 2));
    }

    // ── Barras ────────────────────────────────────────────────────────────
    final groupWidth = plotWidth / groups.length;
    for (int gi = 0; gi < groups.length; gi++) {
      final group = groups[gi];
      final barWidth = groupWidth / (group.values.length + 1);
      for (int bi = 0; bi < group.values.length; bi++) {
        final val = group.values[bi];
        final color = val.color ?? palette[bi % palette.length];
        final barHeight = ceiling <= 0 ? 0.0 : (val.value / ceiling) * plotHeight;
        final x = geo.plotLeft + gi * groupWidth + barWidth * (bi + 0.5);
        final isHover = hoverGroup == gi && hoverBar == bi;

        final rect = RRect.fromLTRBAndCorners(
          x - barWidth * 0.35,
          geo.plotBottom - barHeight,
          x + barWidth * 0.35,
          geo.plotBottom,
          topLeft: const Radius.circular(4),
          topRight: const Radius.circular(4),
        );
        final paint = Paint()
          ..color = isHover ? color : color.withOpacity(0.82)
          ..style = PaintingStyle.fill;
        canvas.drawRRect(rect, paint);

        if (isHover) {
          canvas.drawRRect(
            rect,
            Paint()
              ..color = color
              ..style = PaintingStyle.stroke
              ..strokeWidth = 1.5,
          );
          final tooltip = TextPainter(
            text: TextSpan(
              text: '${val.label}: ${formatValue(val.value)}',
              style: const TextStyle(
                color: AppTheme.textPrimary,
                fontSize: 11,
                fontWeight: FontWeight.w600,
              ),
            ),
            textDirection: TextDirection.ltr,
          )..layout();
          final tooltipRect = Rect.fromLTWH(
            (x - tooltip.width / 2 - 6).clamp(0, size.width - tooltip.width - 12),
            geo.plotBottom - barHeight - tooltip.height - 14,
            tooltip.width + 12,
            tooltip.height + 6,
          );
          canvas.drawRRect(
            RRect.fromRectAndRadius(tooltipRect, const Radius.circular(6)),
            Paint()..color = AppTheme.surface,
          );
          canvas.drawRRect(
            RRect.fromRectAndRadius(tooltipRect, const Radius.circular(6)),
            Paint()
              ..color = color
              ..style = PaintingStyle.stroke
              ..strokeWidth = 1,
          );
          tooltip.paint(canvas, Offset(tooltipRect.left + 6, tooltipRect.top + 3));
        }
      }

      // Etiqueta de categoría (eje X)
      final labelTp = TextPainter(
        text: TextSpan(text: group.label, style: labelStyle),
        textDirection: TextDirection.ltr,
        maxLines: 1,
        ellipsis: '…',
      )..layout(maxWidth: groupWidth);
      labelTp.paint(
        canvas,
        Offset(geo.plotLeft + gi * groupWidth + groupWidth / 2 - labelTp.width / 2,
            geo.plotBottom + 6),
      );
    }
  }

  @override
  bool shouldRepaint(covariant _BarChartPainter old) =>
      old.groups != groups || old.hoverGroup != hoverGroup || old.hoverBar != hoverBar;
}
