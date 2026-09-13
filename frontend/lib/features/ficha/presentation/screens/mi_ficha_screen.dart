// lib/features/ficha/presentation/screens/mi_ficha_screen.dart

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../../core/theme/theme.dart';
import '../../../../core/widgets/widgets.dart';
import '../../domain/entities/ficha_entity.dart';
import '../../domain/entities/mi_ficha_entity.dart';
import '../providers/mi_ficha_provider.dart';

/// Vista de autoservicio del estudiante sobre su propia ficha: programa,
/// nivel, jornada, trimestre, jefe de grupo y las competencias del
/// trimestre en curso — todo en texto legible, sin ids crudos.
class MiFichaScreen extends StatelessWidget {
  const MiFichaScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) => MiFichaProvider()..cargar(),
      child: const _MiFichaBody(),
    );
  }
}

class _MiFichaBody extends StatelessWidget {
  const _MiFichaBody();

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<MiFichaProvider>();

    Widget content;
    switch (provider.status) {
      case MiFichaStatus.initial:
      case MiFichaStatus.loading:
        content = const CyberLoadingView(mensaje: 'Cargando tu ficha…');
        break;
      case MiFichaStatus.error:
        content = CyberErrorView(
          message: provider.errorMessage ?? 'No se pudo cargar tu ficha.',
          onRetry: () => context.read<MiFichaProvider>().cargar(),
        );
        break;
      case MiFichaStatus.loaded:
        final miFicha = provider.miFicha;
        content = miFicha == null
            ? const CyberEmptyView(
                icon: Icons.folder_off_rounded,
                title: 'Sin ficha activa',
                message: 'No tienes una ficha asignada en este momento.',
              )
            : _MiFichaContent(miFicha: miFicha);
    }

    return Scaffold(
      appBar: AppBar(
        leading: const CyberHomeBackButton(),
        title: const Text('Mi Ficha'),
      ),
      body: SafeArea(
        child: CyberPageWrapper(
          maxWidth: 720,
          child: content,
        ),
      ),
    );
  }
}

class _MiFichaContent extends StatelessWidget {
  final MiFichaEntity miFicha;
  const _MiFichaContent({required this.miFicha});

  @override
  Widget build(BuildContext context) {
    final ficha = miFicha.ficha;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _Header(ficha: ficha),
        const SizedBox(height: 20),
        CyberCard(child: _DatosGenerales(ficha: ficha)),
        const SizedBox(height: 20),
        CyberCard(child: _JefeDeFicha(ficha: ficha)),
        const SizedBox(height: 20),
        if (miFicha.tieneCompetencias)
          CyberCard(child: _Competencias(miFicha: miFicha))
        else
          const CyberEmptyView(
            icon: Icons.menu_book_outlined,
            title: 'Aún no hay competencias publicadas',
            message: 'para el trimestre actual de tu programa.',
          ),
        const SizedBox(height: 24),
      ],
    );
  }
}

class _Header extends StatelessWidget {
  final FichaEntity ficha;
  const _Header({required this.ficha});

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                ficha.programaNombre,
                style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                      fontSize: 22,
                    ),
              ),
              const SizedBox(height: 4),
              Text(
                'Ficha ${ficha.codigoFicha} · ${ficha.programaNivel}',
                style: const TextStyle(
                  color: AppTheme.textSecondary,
                  fontSize: 13,
                ),
              ),
            ],
          ),
        ),
        CyberEstadoBadge.fromCodigo(
          ficha.estaActiva ? 'ACT' : (ficha.estaCerrada ? 'CERRADA' : 'INAC'),
          ficha.estado,
        ),
      ],
    );
  }
}

class _DatosGenerales extends StatelessWidget {
  final FichaEntity ficha;
  const _DatosGenerales({required this.ficha});

  @override
  Widget build(BuildContext context) {
    final restantes = ficha.trimestresRestantes;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const CyberSectionLabel(label: 'Mi formación'),
        const SizedBox(height: 10),
        CyberDetailGrid(
          crossAxisCount: 2,
          items: [
            CyberDetailGridItem(
              icon: Icons.school_rounded,
              label: 'Nivel',
              value: ficha.programaNivel,
            ),
            CyberDetailGridItem(
              icon: Icons.wb_sunny_outlined,
              label: 'Jornada',
              value: ficha.jornadaDisplay,
            ),
            CyberDetailGridItem(
              icon: Icons.timeline_rounded,
              label: 'Etapa actual',
              value: ficha.etapaDisplay,
            ),
            CyberDetailGridItem(
              icon: Icons.event_repeat_rounded,
              label: 'Trimestre',
              value: restantes != null
                  ? '${ficha.trimestre} (faltan $restantes)'
                  : '${ficha.trimestre}',
            ),
          ],
        ),
      ],
    );
  }
}

class _JefeDeFicha extends StatelessWidget {
  final FichaEntity ficha;
  const _JefeDeFicha({required this.ficha});

  @override
  Widget build(BuildContext context) {
    final tieneJefe = ficha.jefeGrupoNombre != null;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const CyberSectionLabel(label: 'Jefe de ficha'),
        const SizedBox(height: 10),
        if (!tieneJefe)
          const Text(
            'Aún no se ha asignado un jefe de ficha.',
            style: TextStyle(color: AppTheme.textSecondary, fontSize: 13),
          )
        else ...[
          _DatoRow(icon: Icons.person_rounded, label: 'Nombre', value: ficha.jefeGrupoNombre!),
          if (ficha.jefeGrupoEmail != null)
            _DatoRow(icon: Icons.email_outlined, label: 'Correo', value: ficha.jefeGrupoEmail!),
          if (ficha.jefeGrupoEspecialidad != null)
            _DatoRow(
              icon: Icons.workspace_premium_outlined,
              label: 'Especialidad',
              value: ficha.jefeGrupoEspecialidad!,
            ),
        ],
      ],
    );
  }
}

class _DatoRow extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  const _DatoRow({required this.icon, required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 16, color: AppTheme.primary),
          const SizedBox(width: 8),
          SizedBox(
            width: 96,
            child: Text(label,
                style: const TextStyle(
                    color: AppTheme.textSecondary, fontSize: 12.5)),
          ),
          Expanded(
            child: Text(value,
                style: const TextStyle(
                    color: AppTheme.textPrimary,
                    fontSize: 13,
                    fontWeight: FontWeight.w500)),
          ),
        ],
      ),
    );
  }
}

class _Competencias extends StatelessWidget {
  final MiFichaEntity miFicha;
  const _Competencias({required this.miFicha});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const CyberSectionLabel(label: 'Competencias de este trimestre'),
        const SizedBox(height: 6),
        for (final modulo in miFicha.competenciasTrimestre)
          _ModuloTile(modulo: modulo),
        if (miFicha.competenciasTransversales.isNotEmpty) ...[
          const SizedBox(height: 14),
          const CyberSectionLabel(label: 'Transversales'),
          const SizedBox(height: 6),
          for (final c in miFicha.competenciasTransversales)
            _CompetenciaTile(competencia: c),
        ],
      ],
    );
  }
}

class _ModuloTile extends StatelessWidget {
  final ModuloCompetenciasEntity modulo;
  const _ModuloTile({required this.modulo});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            modulo.modulo,
            style: const TextStyle(
              color: AppTheme.textPrimary,
              fontWeight: FontWeight.w600,
              fontSize: 14,
            ),
          ),
          const SizedBox(height: 6),
          for (final asignatura in modulo.asignaturas)
            Padding(
              padding: const EdgeInsets.only(left: 10, bottom: 8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '${asignatura.nombre} · ${asignatura.tipoDisplay}',
                    style: const TextStyle(
                      color: AppTheme.textSecondary,
                      fontSize: 12.5,
                      fontStyle: FontStyle.italic,
                    ),
                  ),
                  for (final c in asignatura.competencias)
                    _CompetenciaTile(competencia: c),
                ],
              ),
            ),
        ],
      ),
    );
  }
}

class _CompetenciaTile extends StatelessWidget {
  final CompetenciaEntity competencia;
  const _CompetenciaTile({required this.competencia});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(left: 10, bottom: 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.check_circle_outline,
                  size: 15, color: AppTheme.primary),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  '${competencia.codigo} · ${competencia.nombre}',
                  style: const TextStyle(
                    color: AppTheme.textPrimary,
                    fontSize: 13,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ),
            ],
          ),
          if (competencia.raps.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(left: 21, top: 4),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: competencia.raps
                    .map((r) => Padding(
                          padding: const EdgeInsets.only(bottom: 2),
                          child: Text(
                            '• $r',
                            style: const TextStyle(
                              color: AppTheme.textSecondary,
                              fontSize: 12,
                            ),
                          ),
                        ))
                    .toList(),
              ),
            ),
        ],
      ),
    );
  }
}
