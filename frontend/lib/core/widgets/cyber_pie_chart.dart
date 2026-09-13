// lib/core/widgets/cyber_pie_chart.dart
//
// MODIFICACIÓN (Módulo 6 - Analítica): gráfico de pastel/donut reutilizable
// en Flutter puro. Interactivo: tocar una porción la resalta y ancla su
// detalle en la leyenda.
import 'package:flutter/material.dart';
import '../theme/theme.dart';

class PieSlice {
  final String label;
  final double value;
  final Color color;
  const PieSlice({required this.label, required this.value, required this.color});
}

class CyberPieChart extends StatefulWidget {
  final List<PieSlice> slices;
  final double size;
  final String Function(double)? formatValue;

  const CyberPieChart({
    super.key,
    required this.slices,
    this.size = 180,
    this.formatValue,
  });

  @override
  State<CyberPieChart> createState() => _CyberPieChartState();
}

class _CyberPieChartState extends State<CyberPieChart> {
  int? _selected;

  @override
  Widget build(BuildContext context) {
    final total = widget.slices.fold<double>(0, (a, b) => a + b.value);
    final fmt = widget.formatValue ?? (v) => v.toStringAsFixed(0);

    if (widget.slices.isEmpty || total <= 0) {
      return SizedBox(
        height: widget.size,
        child: const Center(
          child: Text('Sin datos para graficar',
              style: TextStyle(color: AppTheme.textSecondary)),
        ),
      );
    }

    return Row(
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        GestureDetector(
          onTapUp: (d) => _handleTap(d.localPosition, total),
          child: CustomPaint(
            size: Size(widget.size, widget.size),
            painter: _PieChartPainter(
              slices: widget.slices,
              total: total,
              selected: _selected,
            ),
          ),
        ),
        const SizedBox(width: 20),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: widget.slices.asMap().entries.map((entry) {
              final i = entry.key;
              final slice = entry.value;
              final pct = (slice.value / total * 100);
              final isSelected = _selected == i;
              return Padding(
                padding: const EdgeInsets.symmetric(vertical: 4),
                child: InkWell(
                  onTap: () => setState(() => _selected = isSelected ? null : i),
                  borderRadius: BorderRadius.circular(6),
                  child: Row(
                    children: [
                      Container(
                        width: 10,
                        height: 10,
                        decoration: BoxDecoration(
                          color: slice.color,
                          shape: BoxShape.circle,
                          boxShadow: isSelected
                              ? [BoxShadow(color: slice.color.withOpacity(0.6), blurRadius: 6)]
                              : null,
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          slice.label,
                          style: TextStyle(
                            color: isSelected ? AppTheme.textPrimary : AppTheme.textSecondary,
                            fontSize: 12,
                            fontWeight: isSelected ? FontWeight.w700 : FontWeight.normal,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      Text(
                        '${fmt(slice.value)} (${pct.toStringAsFixed(0)}%)',
                        style: TextStyle(
                          color: isSelected ? AppTheme.primary : AppTheme.textSecondary,
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ),
                ),
              );
            }).toList(),
          ),
        ),
      ],
    );
  }

  void _handleTap(Offset pos, double total) {
    final center = Offset(widget.size / 2, widget.size / 2);
    final dx = pos.dx - center.dx;
    final dy = pos.dy - center.dy;
    final distance = (dx * dx + dy * dy);
    if (distance > (widget.size / 2) * (widget.size / 2)) return;

    var angle = (atan2Custom(dy, dx)) + (3.14159265 / 2);
    if (angle < 0) angle += 2 * 3.14159265;

    double acc = 0;
    for (int i = 0; i < widget.slices.length; i++) {
      final sweep = widget.slices[i].value / total * 2 * 3.14159265;
      if (angle >= acc && angle < acc + sweep) {
        setState(() => _selected = _selected == i ? null : i);
        return;
      }
      acc += sweep;
    }
  }

  double atan2Custom(double y, double x) {
    // Evita importar dart:math solo para esto en el widget; se usa
    // Offset.direction, que internamente es atan2.
    return Offset(x, y).direction;
  }
}

class _PieChartPainter extends CustomPainter {
  final List<PieSlice> slices;
  final double total;
  final int? selected;

  _PieChartPainter({required this.slices, required this.total, required this.selected});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = size.width / 2;
    double startAngle = -3.14159265 / 2;

    for (int i = 0; i < slices.length; i++) {
      final slice = slices[i];
      final sweep = total <= 0 ? 0.0 : (slice.value / total) * 2 * 3.14159265;
      final isSelected = selected == i;
      final r = isSelected ? radius : radius * 0.92;

      final paint = Paint()
        ..color = isSelected ? slice.color : slice.color.withOpacity(0.85)
        ..style = PaintingStyle.fill;
      canvas.drawArc(
        Rect.fromCircle(center: center, radius: r),
        startAngle,
        sweep,
        true,
        paint,
      );
      startAngle += sweep;
    }

    // Donut hole
    canvas.drawCircle(center, radius * 0.5, Paint()..color = AppTheme.background);
  }

  @override
  bool shouldRepaint(covariant _PieChartPainter old) =>
      old.slices != slices || old.selected != selected;
}
