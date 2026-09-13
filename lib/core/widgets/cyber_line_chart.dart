// lib/core/widgets/cyber_line_chart.dart
//
// MODIFICACIÓN (Módulo 6 - Analítica): gráfico de líneas/áreas reutilizable
// en Flutter puro. Soporta varias series simultáneas (comparativos, ej.
// varios programas) y relleno bajo la línea (área). Interactivo: al
// tocar/pasar el mouse se ancla una línea vertical con los valores de
// todas las series en ese punto.
import 'package:flutter/material.dart';
import '../theme/theme.dart';

class LineSeries {
  final String label;
  final Color color;
  final List<double> values;
  final bool filled;
  const LineSeries({
    required this.label,
    required this.color,
    required this.values,
    this.filled = false,
  });
}

class CyberLineChart extends StatefulWidget {
  final List<String> xLabels;
  final List<LineSeries> series;
  final double height;
  final String Function(double)? formatValue;

  const CyberLineChart({
    super.key,
    required this.xLabels,
    required this.series,
    this.height = 220,
    this.formatValue,
  });

  @override
  State<CyberLineChart> createState() => _CyberLineChartState();
}

class _CyberLineChartState extends State<CyberLineChart> {
  int? _hoverIndex;

  @override
  Widget build(BuildContext context) {
    if (widget.xLabels.isEmpty || widget.series.isEmpty) {
      return SizedBox(
        height: widget.height,
        child: const Center(
          child: Text('Sin datos para graficar',
              style: TextStyle(color: AppTheme.textSecondary)),
        ),
      );
    }

    final allValues = widget.series.expand((s) => s.values);
    final maxValue = allValues.fold<double>(0, (a, b) => a > b ? a : b);
    final minValue = allValues.fold<double>(maxValue, (a, b) => a < b ? a : b);
    final ceiling = maxValue <= 0 ? 1.0 : maxValue * 1.15;
    final floor = minValue < 0 ? minValue * 1.15 : 0.0;
    final fmt = widget.formatValue ?? (v) => v.toStringAsFixed(0);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (widget.series.length > 1)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Wrap(
              spacing: 14,
              children: widget.series
                  .map((s) => _LegendDot(color: s.color, label: s.label))
                  .toList(),
            ),
          ),
        SizedBox(
          height: widget.height,
          child: LayoutBuilder(
            builder: (context, constraints) {
              return GestureDetector(
                onTapUp: (d) => _updateHover(d.localPosition, constraints.biggest),
                onPanUpdate: (d) => _updateHover(d.localPosition, constraints.biggest),
                onPanEnd: (_) => setState(() => _hoverIndex = null),
                child: MouseRegion(
                  onHover: (e) => _updateHover(e.localPosition, constraints.biggest),
                  onExit: (_) => setState(() => _hoverIndex = null),
                  child: CustomPaint(
                    size: constraints.biggest,
                    painter: _LineChartPainter(
                      xLabels: widget.xLabels,
                      series: widget.series,
                      ceiling: ceiling,
                      floor: floor,
                      hoverIndex: _hoverIndex,
                      formatValue: fmt,
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  void _updateHover(Offset pos, Size size) {
    const plotLeft = 40.0;
    final plotWidth = size.width - plotLeft;
    if (pos.dx < plotLeft) return;
    final step = widget.xLabels.length > 1 ? plotWidth / (widget.xLabels.length - 1) : plotWidth;
    final index = ((pos.dx - plotLeft) / step).round().clamp(0, widget.xLabels.length - 1);
    setState(() => _hoverIndex = index);
  }
}

class _LegendDot extends StatelessWidget {
  final Color color;
  final String label;
  const _LegendDot({required this.color, required this.label});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 8,
          height: 8,
          decoration: BoxDecoration(color: color, shape: BoxShape.circle),
        ),
        const SizedBox(width: 5),
        Text(label, style: const TextStyle(color: AppTheme.textSecondary, fontSize: 11)),
      ],
    );
  }
}

class _LineChartPainter extends CustomPainter {
  final List<String> xLabels;
  final List<LineSeries> series;
  final double ceiling;
  final double floor;
  final int? hoverIndex;
  final String Function(double) formatValue;

  _LineChartPainter({
    required this.xLabels,
    required this.series,
    required this.ceiling,
    required this.floor,
    required this.hoverIndex,
    required this.formatValue,
  });

  @override
  void paint(Canvas canvas, Size size) {
    const plotLeft = 40.0;
    const plotTop = 12.0;
    final plotBottom = size.height - 24;
    final plotHeight = plotBottom - plotTop;
    final plotWidth = size.width - plotLeft;
    final range = (ceiling - floor) <= 0 ? 1.0 : (ceiling - floor);

    final gridPaint = Paint()
      ..color = AppTheme.border.withOpacity(0.4)
      ..strokeWidth = 1;
    const labelStyle = TextStyle(color: AppTheme.textSecondary, fontSize: 10);

    for (int i = 0; i <= 4; i++) {
      final y = plotTop + plotHeight * (i / 4);
      canvas.drawLine(Offset(plotLeft, y), Offset(size.width, y), gridPaint);
      final value = ceiling - range * (i / 4);
      final tp = TextPainter(
        text: TextSpan(text: formatValue(value), style: labelStyle),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, Offset(0, y - tp.height / 2));
    }

    double xFor(int i) =>
        xLabels.length > 1 ? plotLeft + plotWidth * (i / (xLabels.length - 1)) : plotLeft + plotWidth / 2;
    double yFor(double v) => plotBottom - ((v - floor) / range) * plotHeight;

    for (final s in series) {
      final points = <Offset>[
        for (int i = 0; i < s.values.length && i < xLabels.length; i++)
          Offset(xFor(i), yFor(s.values[i])),
      ];
      if (points.isEmpty) continue;

      if (s.filled) {
        final fillPath = Path()..moveTo(points.first.dx, plotBottom);
        for (final p in points) {
          fillPath.lineTo(p.dx, p.dy);
        }
        fillPath.lineTo(points.last.dx, plotBottom);
        fillPath.close();
        canvas.drawPath(
          fillPath,
          Paint()
            ..shader = LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: [s.color.withOpacity(0.28), s.color.withOpacity(0.02)],
            ).createShader(Rect.fromLTWH(0, plotTop, size.width, plotHeight)),
        );
      }

      final linePath = Path()..moveTo(points.first.dx, points.first.dy);
      for (final p in points.skip(1)) {
        linePath.lineTo(p.dx, p.dy);
      }
      canvas.drawPath(
        linePath,
        Paint()
          ..color = s.color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.2
          ..strokeCap = StrokeCap.round,
      );

      for (int i = 0; i < points.length; i++) {
        final isHover = hoverIndex == i;
        canvas.drawCircle(
          points[i],
          isHover ? 4.5 : 2.5,
          Paint()..color = isHover ? Colors.white : s.color,
        );
      }
    }

    // X labels (solo algunos, para no amontonar)
    final labelStep = (xLabels.length / 6).ceil().clamp(1, xLabels.length);
    for (int i = 0; i < xLabels.length; i += labelStep) {
      final tp = TextPainter(
        text: TextSpan(text: xLabels[i], style: labelStyle),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, Offset(xFor(i) - tp.width / 2, plotBottom + 6));
    }

    // Crosshair + tooltip
    if (hoverIndex != null && hoverIndex! < xLabels.length) {
      final x = xFor(hoverIndex!);
      canvas.drawLine(
        Offset(x, plotTop),
        Offset(x, plotBottom),
        Paint()
          ..color = AppTheme.textSecondary.withOpacity(0.4)
          ..strokeWidth = 1,
      );

      final lines = <String>[xLabels[hoverIndex!]];
      for (final s in series) {
        if (hoverIndex! < s.values.length) {
          lines.add('${s.label}: ${formatValue(s.values[hoverIndex!])}');
        }
      }
      final tp = TextPainter(
        text: TextSpan(
          children: [
            TextSpan(
              text: '${lines.first}\n',
              style: const TextStyle(
                  color: AppTheme.textPrimary, fontSize: 11, fontWeight: FontWeight.w700),
            ),
            ...lines.skip(1).map(
                  (l) => TextSpan(
                    text: '$l\n',
                    style: const TextStyle(color: AppTheme.textSecondary, fontSize: 10),
                  ),
                ),
          ],
        ),
        textDirection: TextDirection.ltr,
      )..layout();

      final boxLeft = (x + 8).clamp(0, size.width - tp.width - 16).toDouble();
      final boxRect = Rect.fromLTWH(boxLeft, plotTop + 4, tp.width + 12, tp.height + 8);
      canvas.drawRRect(
        RRect.fromRectAndRadius(boxRect, const Radius.circular(6)),
        Paint()..color = AppTheme.surface.withOpacity(0.96),
      );
      canvas.drawRRect(
        RRect.fromRectAndRadius(boxRect, const Radius.circular(6)),
        Paint()
          ..color = AppTheme.border
          ..style = PaintingStyle.stroke,
      );
      tp.paint(canvas, Offset(boxRect.left + 6, boxRect.top + 4));
    }
  }

  @override
  bool shouldRepaint(covariant _LineChartPainter old) =>
      old.series != series || old.hoverIndex != hoverIndex;
}
