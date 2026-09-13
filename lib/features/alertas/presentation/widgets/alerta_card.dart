import 'package:flutter/material.dart';

import '../../../../core/theme/theme.dart';
import '../../domain/entities/alerta_entity.dart';

class AlertaCard extends StatelessWidget {
  final AlertaEntity alerta;
  final VoidCallback? onTap;

  const AlertaCard({super.key, required this.alerta, this.onTap});

  @override
  Widget build(BuildContext context) {
    final isUnread = !alerta.isLeida;
    final isUrgente = alerta.esUrgente;
    final cardColor = Theme.of(context).cardColor;
    final borderColor = Theme.of(context).dividerColor;

    return GestureDetector(
      onTap: onTap,
      child: Container(
        margin: const EdgeInsets.only(bottom: 8),
        decoration: BoxDecoration(
          color: cardColor,
          borderRadius: BorderRadius.circular(14),
          border: Border(
            left: isUnread
                ? BorderSide(
                    color: isUrgente ? AppTheme.alertaConflictoTexto : AppTheme.primary,
                    width: isUrgente ? 4 : 3,
                  )
                : BorderSide.none,
            top: BorderSide(color: borderColor, width: 0.5),
            right: BorderSide(color: borderColor, width: 0.5),
            bottom: BorderSide(color: borderColor, width: 0.5),
          ),
        ),
        child: Padding(
          padding: EdgeInsets.fromLTRB(isUnread ? 10 : 12, 12, 12, 12),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _IconBubble(tipo: alerta.tipo),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        if (isUrgente) ...[
                          const Icon(
                            Icons.priority_high_rounded,
                            size: 13,
                            color: AppTheme.alertaConflictoTexto,
                          ),
                          const SizedBox(width: 2),
                        ],
                        Flexible(
                          child: Text(
                            alerta.tipoDisplay,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.w600,
                              color: _tipoColor(alerta.tipo),
                            ),
                          ),
                        ),
                        if (!alerta.esAutomatica) ...[
                          const SizedBox(width: 4),
                          Icon(
                            Icons.person_pin_circle_outlined,
                            size: 12,
                            color: Theme.of(context).colorScheme.onSurface.withOpacity(0.35),
                          ),
                        ],
                        const Spacer(),
                        Text(
                          _formatTime(alerta.fechaCreacion),
                          style: TextStyle(
                            fontSize: 11,
                            color: Theme.of(context)
                                .colorScheme
                                .onSurface
                                .withOpacity(0.4),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 3),
                    Text(
                      alerta.descripcion,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 13, height: 1.4),
                    ),
                    const SizedBox(height: 6),
                    Row(
                      children: [
                        _EstadoBadge(
                          estado: alerta.estado,
                          display: alerta.estadoDisplay,
                        ),
                        const Spacer(),
                        if (alerta.destinatarioNombre != null)
                          _DestinatarioLabel(
                            nombre: alerta.destinatarioNombre!,
                          ),
                      ],
                    ),
                  ],
                ),
              ),
              if (isUnread) ...[
                const SizedBox(width: 6),
                Container(
                  width: 7,
                  height: 7,
                  margin: const EdgeInsets.only(top: 4),
                  decoration: BoxDecoration(
                    color: isUrgente ? AppTheme.alertaConflictoTexto : AppTheme.primary,
                    shape: BoxShape.circle,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  // ── Helpers estáticos (no acceden a instancia, no recalculan por rebuild) ─

  static String _formatTime(DateTime dt) {
    final now = DateTime.now();
    if (DateUtils.dateOnly(dt) == DateUtils.dateOnly(now)) {
      return '${dt.hour.toString().padLeft(2, '0')}:'
          '${dt.minute.toString().padLeft(2, '0')}';
    }
    return '${dt.day}/${dt.month}';
  }

  static Color _tipoColor(TipoAlerta tipo) => _visual(tipo).$3;
}

// ── Mapeo visual centralizado por tipo ──────────────────────────────────────
// Un solo lugar para (icono, fondo, color de texto) de cada TipoAlerta.
// Los tipos nuevos que aún no tengan una paleta propia en el tema caen en
// una de las 3 familias existentes según su naturaleza:
//   - "problema activo"  → paleta de conflicto (rojo)
//   - "falta algo"       → paleta de disponibilidad (naranja)
//   - "informativa"      → paleta de sistema (azul)
(IconData, Color, Color) _visual(TipoAlerta tipo) => switch (tipo) {
      TipoAlerta.conflicto => (
          Icons.warning_amber_rounded,
          AppTheme.alertaConflictoFondo,
          AppTheme.alertaConflictoTexto,
        ),
      TipoAlerta.docenteSobrecargado => (
          Icons.person_off_outlined,
          AppTheme.alertaConflictoFondo,
          AppTheme.alertaConflictoTexto,
        ),
      TipoAlerta.aulaMantenimiento => (
          Icons.meeting_room_outlined,
          AppTheme.alertaConflictoFondo,
          AppTheme.alertaConflictoTexto,
        ),
      TipoAlerta.equipamientoDanado => (
          Icons.build_circle_outlined,
          AppTheme.alertaConflictoFondo,
          AppTheme.alertaConflictoTexto,
        ),
      TipoAlerta.disponibilidad => (
          Icons.calendar_today_outlined,
          AppTheme.alertaDisponibilidadFondo,
          AppTheme.alertaDisponibilidadTexto,
        ),
      TipoAlerta.fichaSinPlan => (
          Icons.assignment_late_outlined,
          AppTheme.alertaDisponibilidadFondo,
          AppTheme.alertaDisponibilidadTexto,
        ),
      TipoAlerta.planSinDocente => (
          Icons.person_search_outlined,
          AppTheme.alertaDisponibilidadFondo,
          AppTheme.alertaDisponibilidadTexto,
        ),
      TipoAlerta.fichaSinHorario => (
          Icons.event_busy_outlined,
          AppTheme.alertaDisponibilidadFondo,
          AppTheme.alertaDisponibilidadTexto,
        ),
      TipoAlerta.sistema => (
          Icons.settings_outlined,
          AppTheme.alertaSistemaFondo,
          AppTheme.alertaSistemaTexto,
        ),
      TipoAlerta.otra => (
          Icons.info_outline,
          AppTheme.alertaSistemaFondo,
          AppTheme.alertaSistemaTexto,
        ),
      TipoAlerta.desconocido => (
          Icons.help_outline,
          Color(0xFFF5F5F5),
          Colors.grey,
        ),
    };

// ── Subwidgets privados ───────────────────────────────────────────────────────

class _IconBubble extends StatelessWidget {
  final TipoAlerta tipo;

  const _IconBubble({required this.tipo});

  @override
  Widget build(BuildContext context) {
    final (icon, bg, fg) = _visual(tipo);

    return Container(
      width: 36,
      height: 36,
      decoration: BoxDecoration(color: bg, shape: BoxShape.circle),
      child: Icon(icon, size: 18, color: fg),
    );
  }
}

class _EstadoBadge extends StatelessWidget {
  final EstadoAlerta estado;
  final String display;

  const _EstadoBadge({required this.estado, required this.display});

  @override
  Widget build(BuildContext context) {
    final (bg, fg) = switch (estado) {
      EstadoAlerta.pendiente => (
          AppTheme.alertaSistemaFondo,
          AppTheme.alertaSistemaTexto,
        ),
      EstadoAlerta.enviada => (
          AppTheme.alertaDisponibilidadFondo,
          AppTheme.alertaDisponibilidadTexto,
        ),
      EstadoAlerta.leida => (
          const Color(0xFFF1EFE8),
          const Color(0xFF5F5E5A),
        ),
      EstadoAlerta.desconocido => (
          Colors.grey.shade100,
          Colors.grey,
        ),
    };

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(
        display,
        style: TextStyle(
          fontSize: 10,
          fontWeight: FontWeight.w600,
          color: fg,
        ),
      ),
    );
  }
}

class _DestinatarioLabel extends StatelessWidget {
  final String nombre;

  const _DestinatarioLabel({required this.nombre});

  @override
  Widget build(BuildContext context) {
    final color = Theme.of(context).colorScheme.onSurface.withOpacity(0.4);
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(Icons.person_outline, size: 11, color: color),
        const SizedBox(width: 2),
        Text(
          nombre,
          style: TextStyle(fontSize: 11, color: color),
        ),
      ],
    );
  }
}
