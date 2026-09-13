import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../../../core/theme/theme.dart';
import '../../../../core/widgets/widgets.dart';
import '../../data/datasources/analitica_remote_datasource.dart';
import '../../data/repositories_impl/analitica_repository_impl.dart';
import '../../domain/entities/analitica_entities.dart';
import '../../domain/usecases/analitica_usecases.dart';
import '../../../reportes/data/repositories_impl/reporte_repository_impl.dart';
import '../../../reportes/domain/entities/reporte_generado_entity.dart';
import '../../../reportes/presentation/providers/reporte_provider.dart';
import '../../../reportes/presentation/widgets/analitica_filtros_sheet.dart';
import '../../../reportes/presentation/widgets/views/reporte_estado_view.dart';
import '../providers/analitica_provider.dart';

class AnaliticaGestionScreen extends StatelessWidget {
  const AnaliticaGestionScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) {
        final ds         = AnaliticaRemoteDataSourceImpl();
        final repo       = AnaliticaRepositoryImpl(ds);
        final dashboard  = GetDashboardUseCase(repo);
        final snapshots  = GetSnapshotsUseCase(repo);
        final analisisIA = GetAnalisisIAUseCase(repo);
        final analisisFiltrado = GetAnalisisFiltradoUseCase(repo);
        return AnaliticaProvider(
          getDashboard:  dashboard,
          getSnapshots:  snapshots,
          getAnalisisIA: analisisIA,
          getAnalisisFiltrado: analisisFiltrado,
        );
      },
      child: const _AnaliticaGestionView(),
    );
  }
}

class _AnaliticaGestionView extends StatefulWidget {
  const _AnaliticaGestionView();

  @override
  State<_AnaliticaGestionView> createState() => _AnaliticaGestionViewState();
}

class _AnaliticaGestionViewState extends State<_AnaliticaGestionView>
    with SingleTickerProviderStateMixin {
  late final TabController _tabController;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _exportarConIA(BuildContext context) async {
    final seleccion = await mostrarAnaliticaFiltrosSheet(context);
    if (seleccion == null || !context.mounted) return;

    final reporteProvider = ReporteProvider(repository: ReporteRepositoryImpl());
    final reporte = await reporteProvider.solicitar(
      tipo: ReporteTipo.analitica,
      filtros: seleccion.toFiltros(),
    );

    if (!context.mounted) return;

    if (reporte == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            reporteProvider.errorSolicitud ?? 'No se pudo solicitar el reporte.',
          ),
          backgroundColor: Colors.redAccent.shade700,
        ),
      );
      reporteProvider.dispose();
      return;
    }

    Navigator.of(context)
        .push(MaterialPageRoute(
          builder: (_) => ChangeNotifierProvider.value(
            value: reporteProvider,
            child: Scaffold(
              appBar: AppBar(title: const Text('Reporte de Analítica')),
              body: ReporteEstadoView(reporteId: reporte.id),
            ),
          ),
        ))
        .then((_) => reporteProvider.dispose());
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: const CyberHomeBackButton(),
        title: const Text(
          'ANALÍTICA',
          style: TextStyle(letterSpacing: 2.0, fontWeight: FontWeight.w700),
        ),
        actions: [
          IconButton(
            onPressed: () => _exportarConIA(context),
            icon: const Icon(Icons.auto_awesome_rounded),
            tooltip: 'Exportar reporte con IA (PDF/Excel)',
          ),
        ],
        bottom: TabBar(
          controller: _tabController,
          labelColor: AppTheme.primary,
          unselectedLabelColor: AppTheme.textSecondary,
          indicatorColor: AppTheme.primary,
          indicatorWeight: 2.5,
          labelPadding: const EdgeInsets.only(bottom: 6),
          tabs: const [
            Tab(text: 'Resumen',   icon: Icon(Icons.analytics_outlined, size: 20)),
            Tab(text: 'Historial', icon: Icon(Icons.history_rounded,    size: 20)),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabController,
        children: const [
          _DashboardView(),
          _SnapshotListView(),
        ],
      ),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Tab 1 — Resumen
// ─────────────────────────────────────────────────────────────────────────────

class _DashboardView extends StatefulWidget {
  const _DashboardView();

  @override
  State<_DashboardView> createState() => _DashboardViewState();
}

class _DashboardViewState extends State<_DashboardView>
    with AutomaticKeepAliveClientMixin {
  @override
  bool get wantKeepAlive => true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final provider = context.read<AnaliticaProvider>();
      provider.cargarDashboard();
      // MODIFICACIÓN (Módulo 6 - Analítica): se necesita el historial para
      // graficar evolución/crecimiento en el resumen, no solo en la
      // pestaña Historial.
      provider.cargarSnapshots(limite: 14);
    });
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final provider = context.watch<AnaliticaProvider>();

    if (provider.dashboardLoading) {
      return const CyberLoadingView();
    }
    if (provider.dashboardError != null) {
      return CyberErrorView(
        message: provider.dashboardError!,
        onRetry: () => context.read<AnaliticaProvider>().cargarDashboard(),
      );
    }
    if (provider.sinSnapshot) {
      return const CyberEmptyView(
        icon:     Icons.analytics_outlined,
        title:    'Sin datos',
        subtitle: 'No hay snapshots generados aún.\n'
                  'Ejecuta la tarea Celery para generar el primero.',
      );
    }
    if (provider.dashboard == null) return const SizedBox.shrink();

    return RefreshIndicator(
      onRefresh: () async {
        await context.read<AnaliticaProvider>().cargarDashboard();
        await context.read<AnaliticaProvider>().cargarSnapshots(limite: 14);
      },
      color: AppTheme.primary,
      child: _DashboardContent(data: provider.dashboard!, historial: provider.snapshots),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Contenido del dashboard
// ─────────────────────────────────────────────────────────────────────────────

class _DashboardContent extends StatelessWidget {
  final DashboardEntity data;
  final List<AnaliticaSnapshotEntity> historial;
  const _DashboardContent({required this.data, this.historial = const []});

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        _MetricSection(
          title:   'Fichas',
          icon:    Icons.folder_copy_rounded,
          columns: 3,
          metrics: [
            _Metric('Activas',    data.fichasActivas,    AppTheme.primary),
            _Metric('Lectiva',    data.fichasLectiva,    AppTheme.accent),
            _Metric('Productiva', data.fichasProductiva, AppTheme.textSecondary),
          ],
        ),
        const SizedBox(height: 12),
        _MetricSection(
          title:   'Estudiantes',
          icon:    Icons.people_rounded,
          columns: 2,
          metrics: [
            _Metric('Activos',     data.estudiantesActivos, AppTheme.primary),
            _Metric('Deserciones', data.desercionesMes,
                data.desercionesMes > 0 ? Colors.orangeAccent : AppTheme.textSecondary,
                sub: 'este mes'),
            _Metric('Graduados',   data.graduadosMes,   AppTheme.accent, sub: 'este mes'),
            _Metric('Reasignados', data.reasignacionesMes, AppTheme.textSecondary, sub: 'este mes'),
          ],
        ),
        const SizedBox(height: 12),
        _MetricSection(
          title:   'Docentes',
          icon:    Icons.school_rounded,
          columns: 2,
          metrics: [
            _Metric('Activos', data.docentesActivos, AppTheme.primary),
            _Metric('Sobrecargados', data.docentesSobrecargados,
                data.docentesSobrecargados > 0 ? Colors.orangeAccent : AppTheme.textSecondary),
          ],
        ),
        const SizedBox(height: 12),
        _MetricSection(
          title:   'Aulas',
          icon:    Icons.meeting_room_rounded,
          columns: 3,
          metrics: [
            _Metric('Activas', data.aulasActivas, AppTheme.primary),
            _Metric('Mantenimiento', data.aulasMantenimiento,
                data.aulasMantenimiento > 0 ? Colors.orangeAccent : AppTheme.textSecondary),
            _Metric('Inactivas', data.aulasInactivas, AppTheme.textSecondary),
          ],
        ),
        const SizedBox(height: 12),
        _MetricSection(
          title:   'Planes Trimestrales',
          icon:    Icons.assignment_rounded,
          columns: 2,
          metrics: [
            _Metric('Aprobados', data.planesAprobados, AppTheme.primary),
            _Metric('Pendientes', data.planesPendientes,
                data.planesPendientes > 0 ? Colors.orangeAccent : AppTheme.textSecondary),
          ],
        ),
        const SizedBox(height: 12),
        _MetricSection(
          title:   'Alertas',
          icon:    Icons.notifications_active_rounded,
          columns: 2,
          metrics: [
            _Metric('Pendientes', data.alertasPendientes,
                data.alertasPendientes > 0 ? Colors.orangeAccent : AppTheme.primary),
            _Metric('Conflictos', data.conflictosMes,
                data.conflictosMes > 0 ? Colors.redAccent : AppTheme.primary,
                sub: 'este mes'),
          ],
        ),
        const SizedBox(height: 20),
        AnalisisIASection(),
        const SizedBox(height: 20),
        _GraficasSection(data: data, historial: historial),
        const SizedBox(height: 20),
        const _BusquedaFiltradaSection(),
        const SizedBox(height: 20),
        _AlertasCriticasSection(alertas: data.alertasCriticas),
        const SizedBox(height: 20),
        _ProgramasSection(programas: data.breakdownProgramas),
        const SizedBox(height: 32),
      ],
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Gráficas — Módulo 6: barras/comparativo, pastel, línea/área de evolución
// ─────────────────────────────────────────────────────────────────────────────

class _GraficasSection extends StatelessWidget {
  final DashboardEntity data;
  final List<AnaliticaSnapshotEntity> historial;
  const _GraficasSection({required this.data, required this.historial});

  @override
  Widget build(BuildContext context) {
    // El historial viene más-reciente-primero (mismo orden que
    // /snapshots/); se invierte para graficar en orden cronológico.
    final cronologico = historial.reversed.toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const _SectionHeader('GRÁFICAS', icon: Icons.bar_chart_rounded),
        const SizedBox(height: 10),
        CyberCard(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Comparativo institucional',
                    style: TextStyle(
                        color: AppTheme.textPrimary,
                        fontSize: 13,
                        fontWeight: FontWeight.w700)),
                const SizedBox(height: 12),
                CyberBarChart(
                  groups: [
                    BarGroup(label: 'Fichas', values: [
                      BarValue(label: 'Lectiva', value: data.fichasLectiva.toDouble(), color: AppTheme.primary),
                      BarValue(label: 'Productiva', value: data.fichasProductiva.toDouble(), color: AppTheme.accent),
                    ]),
                    BarGroup(label: 'Planes', values: [
                      BarValue(label: 'Aprobados', value: data.planesAprobados.toDouble(), color: AppTheme.primary),
                      BarValue(label: 'Pendientes', value: data.planesPendientes.toDouble(), color: AppTheme.accent),
                    ]),
                    BarGroup(label: 'Docentes', values: [
                      BarValue(label: 'Activos', value: data.docentesActivos.toDouble(), color: AppTheme.primary),
                      BarValue(label: 'Sobrecargados', value: data.docentesSobrecargados.toDouble(), color: AppTheme.accent),
                    ]),
                  ],
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),
        CyberCard(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Estado de aulas',
                    style: TextStyle(
                        color: AppTheme.textPrimary,
                        fontSize: 13,
                        fontWeight: FontWeight.w700)),
                const SizedBox(height: 12),
                CyberPieChart(
                  slices: [
                    PieSlice(label: 'Activas', value: data.aulasActivas.toDouble(), color: AppTheme.primary),
                    PieSlice(label: 'Mantenimiento', value: data.aulasMantenimiento.toDouble(), color: Colors.orangeAccent),
                    PieSlice(label: 'Inactivas', value: data.aulasInactivas.toDouble(), color: AppTheme.textSecondary),
                  ],
                ),
              ],
            ),
          ),
        ),
        if (cronologico.length >= 2) ...[
          const SizedBox(height: 12),
          CyberCard(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Evolución (últimos snapshots)',
                      style: TextStyle(
                          color: AppTheme.textPrimary,
                          fontSize: 13,
                          fontWeight: FontWeight.w700)),
                  const SizedBox(height: 12),
                  CyberLineChart(
                    xLabels: [
                      for (final s in cronologico) '${s.fecha.day}/${s.fecha.month}',
                    ],
                    series: [
                      LineSeries(
                        label: 'Estudiantes activos',
                        color: AppTheme.primary,
                        filled: true,
                        values: [for (final s in cronologico) s.estudiantesActivos.toDouble()],
                      ),
                      LineSeries(
                        label: 'Docentes sobrecargados',
                        color: Colors.orangeAccent,
                        values: [for (final s in cronologico) s.docentesSobrecargados.toDouble()],
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ],
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Análisis con IA — Módulo 6: "Grok" (Groq/Llama) generando análisis escrito
// automático a partir de tendencias reales, directo en el dashboard.
// ─────────────────────────────────────────────────────────────────────────────

class AnalisisIASection extends StatefulWidget {
  const AnalisisIASection({super.key});

  @override
  State<AnalisisIASection> createState() => _AnalisisIASectionState();
}

class _AnalisisIASectionState extends State<AnalisisIASection> {
  bool _solicitado = false;

  void _solicitar(BuildContext context) {
    setState(() => _solicitado = true);
    context.read<AnaliticaProvider>().cargarAnalisisIA();
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AnaliticaProvider>();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const _SectionHeader('ANÁLISIS CON IA', icon: Icons.psychology_alt_rounded),
        const SizedBox(height: 10),
        CyberCard(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: _buildBody(context, provider),
          ),
        ),
      ],
    );
  }

  Widget _buildBody(BuildContext context, AnaliticaProvider provider) {
    if (!_solicitado) {
      return Row(
        children: [
          const Icon(Icons.auto_awesome_rounded, color: AppTheme.accent, size: 20),
          const SizedBox(width: 10),
          const Expanded(
            child: Text(
              'Genera un análisis narrativo con IA a partir del histórico real '
              'de snapshots (tendencias, tasas de variación y posibles anomalías).',
              style: TextStyle(color: AppTheme.textSecondary, fontSize: 12),
            ),
          ),
          const SizedBox(width: 10),
          CyberButton(
            label: 'Generar',
            onPressed: () => _solicitar(context),
            fullWidth: false,
          ),
        ],
      );
    }

    if (provider.analisisIALoading) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 8),
        child: Row(
          children: [
            SizedBox(
              width: 18, height: 18,
              child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.accent),
            ),
            SizedBox(width: 12),
            Text('Analizando tendencias con IA…',
                style: TextStyle(color: AppTheme.textSecondary, fontSize: 12)),
          ],
        ),
      );
    }

    if (provider.analisisIAError != null) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(provider.analisisIAError!,
              style: const TextStyle(color: Colors.redAccent, fontSize: 12)),
          const SizedBox(height: 8),
          TextButton(
            onPressed: () => context.read<AnaliticaProvider>().cargarAnalisisIA(),
            child: const Text('Reintentar'),
          ),
        ],
      );
    }

    if (provider.analisisIASinDatos || provider.analisisIA == null) {
      return const Text(
        'No hay snapshots suficientes todavía para generar un análisis.',
        style: TextStyle(color: AppTheme.textSecondary, fontSize: 12),
      );
    }

    final analisis = provider.analisisIA!;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (analisis.mejoras.isNotEmpty) ...[
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: analisis.mejoras
                .map((m) => _AnalisisChip(
                      etiqueta: m.etiqueta,
                      valor: m.valorActual,
                      icon: Icons.trending_up_rounded,
                      color: AppTheme.primary,
                    ))
                .toList(),
          ),
          const SizedBox(height: 8),
        ],
        if (analisis.anomalias.isNotEmpty) ...[
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: analisis.anomalias
                .map((a) => _AnalisisChip(
                      etiqueta: a.etiqueta,
                      valor: a.valorActual,
                      icon: Icons.warning_amber_rounded,
                      color: Colors.orangeAccent,
                    ))
                .toList(),
          ),
          const SizedBox(height: 12),
        ],
        SelectableText(
          analisis.analisis,
          style: const TextStyle(color: AppTheme.textPrimary, fontSize: 13, height: 1.5),
        ),
        const SizedBox(height: 10),
        Text(
          'Basado en ${analisis.snapshotsAnalizados} snapshot(s) · '
          'último: ${_fmtDate(analisis.fechaSnapshot)}',
          style: const TextStyle(color: AppTheme.textSecondary, fontSize: 10),
        ),
      ],
    );
  }
}

class _AnalisisChip extends StatelessWidget {
  final String etiqueta;
  final num valor;
  final IconData icon;
  final Color color;

  const _AnalisisChip({
    required this.etiqueta,
    required this.valor,
    required this.icon,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: color.withOpacity(0.12),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withOpacity(0.5)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 14, color: color),
          const SizedBox(width: 5),
          Text('$etiqueta: $valor', style: TextStyle(color: color, fontSize: 11)),
        ],
      ),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Búsqueda filtrada — Módulo 6: "permitir análisis por ficha/docente/ambientes"
// ─────────────────────────────────────────────────────────────────────────────

enum _TipoBusqueda { ficha, docente, aula }

class _BusquedaFiltradaSection extends StatefulWidget {
  const _BusquedaFiltradaSection();

  @override
  State<_BusquedaFiltradaSection> createState() => _BusquedaFiltradaSectionState();
}

class _BusquedaFiltradaSectionState extends State<_BusquedaFiltradaSection> {
  _TipoBusqueda _tipo = _TipoBusqueda.ficha;
  final _idCtrl = TextEditingController();

  @override
  void dispose() {
    _idCtrl.dispose();
    super.dispose();
  }

  void _buscar() {
    final id = int.tryParse(_idCtrl.text.trim());
    if (id == null) return;
    final provider = context.read<AnaliticaProvider>();
    switch (_tipo) {
      case _TipoBusqueda.ficha:
        provider.buscarAnalisisFiltrado(fichaId: id);
        break;
      case _TipoBusqueda.docente:
        provider.buscarAnalisisFiltrado(docenteId: id);
        break;
      case _TipoBusqueda.aula:
        provider.buscarAnalisisFiltrado(aulaId: id);
        break;
    }
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AnaliticaProvider>();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const _SectionHeader('ANÁLISIS POR FICHA / DOCENTE / AMBIENTE', icon: Icons.insights_rounded),
        const SizedBox(height: 10),
        CyberCard(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: SegmentedButton<_TipoBusqueda>(
                        segments: const [
                          ButtonSegment(value: _TipoBusqueda.ficha, label: Text('Ficha')),
                          ButtonSegment(value: _TipoBusqueda.docente, label: Text('Docente')),
                          ButtonSegment(value: _TipoBusqueda.aula, label: Text('Aula')),
                        ],
                        selected: {_tipo},
                        onSelectionChanged: (s) => setState(() => _tipo = s.first),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _idCtrl,
                        keyboardType: TextInputType.number,
                        style: const TextStyle(color: AppTheme.textPrimary),
                        decoration: const InputDecoration(
                          hintText: 'ID',
                          hintStyle: TextStyle(color: AppTheme.textSecondary),
                          isDense: true,
                        ),
                        onSubmitted: (_) => _buscar(),
                      ),
                    ),
                    const SizedBox(width: 10),
                    CyberButton(label: 'Analizar', onPressed: _buscar, fullWidth: false),
                  ],
                ),
                if (provider.analisisFiltradoLoading) ...[
                  const SizedBox(height: 14),
                  const Center(
                    child: SizedBox(
                      width: 18, height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.primary),
                    ),
                  ),
                ],
                if (provider.analisisFiltradoError != null) ...[
                  const SizedBox(height: 12),
                  Text(provider.analisisFiltradoError!,
                      style: const TextStyle(color: Colors.redAccent, fontSize: 12)),
                ],
                if (provider.analisisFiltrado != null) ...[
                  const SizedBox(height: 14),
                  const Divider(color: AppTheme.border, height: 1),
                  const SizedBox(height: 14),
                  ...provider.analisisFiltrado!.entries.map(
                    (e) => Padding(
                      padding: const EdgeInsets.symmetric(vertical: 3),
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(_etiquetaCampo(e.key),
                              style: const TextStyle(color: AppTheme.textSecondary, fontSize: 12)),
                          Text('${e.value}',
                              style: const TextStyle(
                                  color: AppTheme.textPrimary, fontSize: 12, fontWeight: FontWeight.w600)),
                        ],
                      ),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ],
    );
  }

  String _etiquetaCampo(String campo) {
    // snake_case -> Texto legible, sin mantener un mapa exhaustivo a mano
    // (los campos varían según tipo=ficha/docente/aula).
    return campo
        .split('_')
        .map((w) => w.isEmpty ? w : '${w[0].toUpperCase()}${w.substring(1)}')
        .join(' ');
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Metric section + tile
// ─────────────────────────────────────────────────────────────────────────────

class _Metric {
  final String  label;
  final int     value;
  final Color   color;
  final String? sub;
  const _Metric(this.label, this.value, this.color, {this.sub});
}

class _MetricSection extends StatelessWidget {
  final String        title;
  final IconData      icon;
  final List<_Metric> metrics;
  final int           columns;

  const _MetricSection({
    required this.title,
    required this.icon,
    required this.metrics,
    required this.columns,
  });

  @override
  Widget build(BuildContext context) {
    final rows = <List<_Metric>>[];
    for (var i = 0; i < metrics.length; i += columns) {
      rows.add(metrics.sublist(
          i, (i + columns) > metrics.length ? metrics.length : i + columns));
    }

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color:        AppTheme.surface,
        borderRadius: BorderRadius.circular(16),
        border:       Border.all(color: AppTheme.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(children: [
            Icon(icon, color: AppTheme.primary, size: 16),
            const SizedBox(width: 8),
            Text(
              title.toUpperCase(),
              style: const TextStyle(
                color:         AppTheme.textSecondary,
                fontSize:      11,
                fontWeight:    FontWeight.w700,
                letterSpacing: 1.5,
              ),
            ),
          ]),
          const SizedBox(height: 14),
          for (var r = 0; r < rows.length; r++) ...[
            if (r > 0) const SizedBox(height: 10),
            Row(
              children: [
                for (var c = 0; c < rows[r].length; c++) ...[
                  if (c > 0)
                    Container(
                      width: 1, height: 36,
                      margin: const EdgeInsets.symmetric(horizontal: 8),
                      color: AppTheme.border,
                    ),
                  Expanded(child: _MetricTile(metric: rows[r][c])),
                ],
              ],
            ),
          ],
        ],
      ),
    );
  }
}

class _MetricTile extends StatelessWidget {
  final _Metric metric;
  const _MetricTile({required this.metric});

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          '${metric.value}',
          style: TextStyle(
            color:      metric.color,
            fontSize:   28,
            fontWeight: FontWeight.w800,
            height:     1,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          metric.label,
          style: const TextStyle(
              color: AppTheme.textSecondary, fontSize: 11, fontWeight: FontWeight.w500),
          textAlign: TextAlign.center,
          maxLines:  1,
          overflow:  TextOverflow.ellipsis,
        ),
        if (metric.sub != null)
          Text(
            metric.sub!,
            style: const TextStyle(color: AppTheme.textSecondary, fontSize: 9),
            textAlign: TextAlign.center,
          ),
      ],
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Alertas críticas
// ─────────────────────────────────────────────────────────────────────────────

class _AlertasCriticasSection extends StatelessWidget {
  final List<AlertaCriticaEntity> alertas;
  const _AlertasCriticasSection({required this.alertas});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _SectionHeader(
          'Alertas Críticas de Conflicto',
          icon:      Icons.warning_amber_rounded,
          iconColor: Colors.redAccent,
        ),
        const SizedBox(height: 10),
        if (alertas.isEmpty)
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color:        AppTheme.surface,
              borderRadius: BorderRadius.circular(14),
              border:       Border.all(color: AppTheme.border),
            ),
            child: const Row(children: [
              Icon(Icons.check_circle_rounded, color: AppTheme.primary, size: 18),
              SizedBox(width: 10),
              Text('Sin conflictos de horario activos',
                  style: TextStyle(color: AppTheme.textSecondary, fontSize: 13)),
            ]),
          )
        else
          ...alertas.map((a) => Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: _AlertaCriticaTile(alerta: a),
          )),
      ],
    );
  }
}

class _AlertaCriticaTile extends StatelessWidget {
  final AlertaCriticaEntity alerta;
  const _AlertaCriticaTile({required this.alerta});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color:        AppTheme.surface,
        borderRadius: BorderRadius.circular(12),
        border:       Border.all(color: Colors.redAccent.withAlpha(100)),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Padding(
            padding: EdgeInsets.only(top: 2),
            child: Icon(Icons.warning_amber_rounded, color: Colors.redAccent, size: 18),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  alerta.descripcion,
                  style: const TextStyle(color: AppTheme.textPrimary, fontSize: 13),
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                ),
                const SizedBox(height: 4),
                Text(
                  _relativo(alerta.fechaCreacion),
                  style: const TextStyle(color: AppTheme.textSecondary, fontSize: 11),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  static String _relativo(DateTime dt) {
    final diff = DateTime.now().difference(dt);
    if (diff.inMinutes < 1)  return 'Ahora mismo';
    if (diff.inMinutes < 60) return 'Hace ${diff.inMinutes} min';
    if (diff.inHours   < 24) return 'Hace ${diff.inHours} h';
    if (diff.inDays    < 7)  return 'Hace ${diff.inDays} día${diff.inDays > 1 ? 's' : ''}';
    return _fmtDate(dt);
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Breakdown por programa
// ─────────────────────────────────────────────────────────────────────────────

class _ProgramasSection extends StatelessWidget {
  final List<SnapshotProgramaEntity> programas;
  const _ProgramasSection({required this.programas});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const _SectionHeader('Por Programa', icon: Icons.stacked_bar_chart_rounded),
        const SizedBox(height: 10),
        if (programas.length >= 2) ...[
          CyberCard(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Avance curricular por programa',
                      style: TextStyle(
                          color: AppTheme.textPrimary,
                          fontSize: 13,
                          fontWeight: FontWeight.w700)),
                  const SizedBox(height: 12),
                  CyberBarChart(
                    formatValue: (v) => '${v.toStringAsFixed(0)}%',
                    groups: [
                      for (final p in programas.take(6))
                        BarGroup(label: p.programaNombre, values: [
                          BarValue(
                            label: 'Avance',
                            value: p.avanceCurricularPct,
                            color: p.avanceCurricularPct >= 70
                                ? AppTheme.primary
                                : (p.avanceCurricularPct >= 40 ? Colors.orangeAccent : Colors.redAccent),
                          ),
                        ]),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
        ],
        if (programas.isEmpty)
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color:        AppTheme.surface,
              borderRadius: BorderRadius.circular(14),
              border:       Border.all(color: AppTheme.border),
            ),
            child: const Text('Sin programas activos en este snapshot.',
                style: TextStyle(color: AppTheme.textSecondary)),
          )
        else
          ...programas.map((p) => Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: _ProgramaCard(programa: p),
          )),
      ],
    );
  }
}

class _ProgramaCard extends StatelessWidget {
  final SnapshotProgramaEntity programa;
  const _ProgramaCard({required this.programa});

  @override
  Widget build(BuildContext context) {
    final pct = (programa.avanceHorasPct / 100).clamp(0.0, 1.0);
    final barColor = pct >= 0.8
        ? AppTheme.primary
        : pct >= 0.4
            ? AppTheme.accent
            : Colors.orangeAccent;

    return Container(
      decoration: BoxDecoration(
        color:        AppTheme.surface,
        borderRadius: BorderRadius.circular(16),
        border:       Border.all(color: AppTheme.border),
      ),
      clipBehavior: Clip.hardEdge,
      child: ExpansionTile(
        backgroundColor:          Colors.transparent,
        collapsedBackgroundColor: Colors.transparent,
        shape:                    const Border(),
        collapsedShape:           const Border(),
        tilePadding:     const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
        childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        iconColor:          AppTheme.primary,
        collapsedIconColor: AppTheme.textSecondary,
        title: Text(
          programa.programaNombre,
          style: const TextStyle(
              color: AppTheme.textPrimary, fontWeight: FontWeight.w600, fontSize: 14),
        ),
        subtitle: Text(
          '${programa.fichasActivas} fichas · ${programa.estudiantesActivos} est.',
          style: const TextStyle(color: AppTheme.textSecondary, fontSize: 12),
        ),
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text('Horas ejecutadas',
                  style: TextStyle(color: AppTheme.textSecondary, fontSize: 12)),
              Text(
                '${programa.horasEjecutadas} / ${programa.horasPlanificadas} h',
                style: const TextStyle(color: AppTheme.textSecondary, fontSize: 12),
              ),
            ],
          ),
          const SizedBox(height: 6),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value:           pct,
              backgroundColor: AppTheme.surfaceLight,
              valueColor:      AlwaysStoppedAnimation<Color>(barColor),
              minHeight:       8,
            ),
          ),
          const SizedBox(height: 4),
          Align(
            alignment: Alignment.centerRight,
            child: Text(
              '${programa.avanceHorasPct.toStringAsFixed(1)} %',
              style: TextStyle(
                  color: barColor, fontSize: 13, fontWeight: FontWeight.bold),
            ),
          ),
          const SizedBox(height: 14),
          Row(children: [
            _MiniMetric('Lectiva',     programa.fichasLectiva,    AppTheme.accent),
            _MiniMetric('Productiva',  programa.fichasProductiva, AppTheme.textSecondary),
            _MiniMetric('Deserciones', programa.desercionesMes,
                programa.desercionesMes > 0 ? Colors.orangeAccent : AppTheme.textSecondary),
            _MiniMetric('Graduados',   programa.graduadosMes,     AppTheme.primary),
          ]),
        ],
      ),
    );
  }
}

class _MiniMetric extends StatelessWidget {
  final String label;
  final int    value;
  final Color  color;
  const _MiniMetric(this.label, this.value, this.color);

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Column(children: [
        Text('$value',
            style: TextStyle(color: color, fontSize: 20, fontWeight: FontWeight.w700)),
        const SizedBox(height: 2),
        Text(label,
            style: const TextStyle(color: AppTheme.textSecondary, fontSize: 10),
            textAlign: TextAlign.center),
      ]),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Tab 2 — Historial
// ─────────────────────────────────────────────────────────────────────────────

class _SnapshotListView extends StatefulWidget {
  const _SnapshotListView();

  @override
  State<_SnapshotListView> createState() => _SnapshotListViewState();
}

class _SnapshotListViewState extends State<_SnapshotListView>
    with AutomaticKeepAliveClientMixin {
  @override
  bool get wantKeepAlive => true;

  // MODIFICACIÓN (Módulo 6 - Analítica): "permitir análisis por fechas".
  DateTime? _fechaDesde;
  DateTime? _fechaHasta;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<AnaliticaProvider>().cargarSnapshots();
    });
  }

  void _recargar() {
    context.read<AnaliticaProvider>().cargarSnapshots(
          fechaDesde: _fechaDesde,
          fechaHasta: _fechaHasta,
        );
  }

  Future<void> _elegirFecha({required bool esDesde}) async {
    final ahora = DateTime.now();
    final elegida = await showDatePicker(
      context: context,
      initialDate: (esDesde ? _fechaDesde : _fechaHasta) ?? ahora,
      firstDate: DateTime(ahora.year - 3),
      lastDate: ahora,
    );
    if (elegida == null) return;
    setState(() {
      if (esDesde) {
        _fechaDesde = elegida;
      } else {
        _fechaHasta = elegida;
      }
    });
    _recargar();
  }

  void _limpiarFechas() {
    setState(() {
      _fechaDesde = null;
      _fechaHasta = null;
    });
    _recargar();
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final provider = context.watch<AnaliticaProvider>();

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
          child: Row(
            children: [
              Expanded(
                child: _FechaChip(
                  label: 'Desde',
                  fecha: _fechaDesde,
                  onTap: () => _elegirFecha(esDesde: true),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: _FechaChip(
                  label: 'Hasta',
                  fecha: _fechaHasta,
                  onTap: () => _elegirFecha(esDesde: false),
                ),
              ),
              if (_fechaDesde != null || _fechaHasta != null) ...[
                const SizedBox(width: 4),
                IconButton(
                  icon: const Icon(Icons.close_rounded, size: 18, color: AppTheme.textSecondary),
                  onPressed: _limpiarFechas,
                  tooltip: 'Quitar filtro de fechas',
                ),
              ],
            ],
          ),
        ),
        Expanded(child: _buildLista(provider)),
      ],
    );
  }

  Widget _buildLista(AnaliticaProvider provider) {
    if (provider.snapshotsLoading) {
      return const CyberLoadingView();
    }
    if (provider.snapshotsError != null) {
      return CyberErrorView(
        message: provider.snapshotsError!,
        onRetry: _recargar,
      );
    }
    if (provider.snapshots.isEmpty) {
      return const CyberEmptyView(
        icon:     Icons.history_rounded,
        title:    'Sin historial',
        subtitle: 'No hay snapshots generados aún.',
      );
    }
    return RefreshIndicator(
      onRefresh: () async => _recargar(),
      color: AppTheme.primary,
      child: ListView.separated(
        padding:          const EdgeInsets.all(16),
        itemCount:        provider.snapshots.length,
        separatorBuilder: (_, __) => const SizedBox(height: 8),
        itemBuilder:      (_, i)  => _SnapshotCard(snapshot: provider.snapshots[i]),
      ),
    );
  }
}

class _FechaChip extends StatelessWidget {
  final String label;
  final DateTime? fecha;
  final VoidCallback onTap;
  const _FechaChip({required this.label, required this.fecha, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(10),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        decoration: BoxDecoration(
          color: AppTheme.surface,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: AppTheme.border),
        ),
        child: Row(
          children: [
            const Icon(Icons.calendar_today_rounded, size: 14, color: AppTheme.textSecondary),
            const SizedBox(width: 8),
            Text(
              fecha == null ? label : '${fecha!.day}/${fecha!.month}/${fecha!.year}',
              style: TextStyle(
                color: fecha == null ? AppTheme.textSecondary : AppTheme.textPrimary,
                fontSize: 12,
                fontWeight: fecha == null ? FontWeight.normal : FontWeight.w600,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Card de snapshot individual
// ─────────────────────────────────────────────────────────────────────────────

class _SnapshotCard extends StatelessWidget {
  final AnaliticaSnapshotEntity snapshot;
  const _SnapshotCard({required this.snapshot});

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color:        AppTheme.surface,
        borderRadius: BorderRadius.circular(16),
        border:       Border.all(color: AppTheme.border),
      ),
      clipBehavior: Clip.hardEdge,
      child: ExpansionTile(
        backgroundColor:          Colors.transparent,
        collapsedBackgroundColor: Colors.transparent,
        shape:                    const Border(),
        collapsedShape:           const Border(),
        tilePadding:     const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
        childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        iconColor:          AppTheme.primary,
        collapsedIconColor: AppTheme.textSecondary,
        title: Text(
          _fmtDate(snapshot.fecha),
          style: const TextStyle(
              color: AppTheme.textPrimary, fontWeight: FontWeight.w700, fontSize: 15),
        ),
        subtitle: Text(
          '${snapshot.fichasActivas} fichas · '
          '${snapshot.estudiantesActivos} est. · '
          '${snapshot.docentesActivos} doc.',
          style: const TextStyle(color: AppTheme.textSecondary, fontSize: 12),
        ),
        children: [
          Wrap(
            spacing:    24,
            runSpacing: 12,
            children: [
              _HistMini('Lectiva',      snapshot.fichasLectiva,         AppTheme.accent),
              _HistMini('Productiva',   snapshot.fichasProductiva,      AppTheme.textSecondary),
              _HistMini('Deserciones',  snapshot.desercionesMes,
                  snapshot.desercionesMes    > 0 ? Colors.orangeAccent : AppTheme.textSecondary),
              _HistMini('Graduados',    snapshot.graduadosMes,          AppTheme.primary),
              _HistMini('Sobrecargados', snapshot.docentesSobrecargados,
                  snapshot.docentesSobrecargados > 0 ? Colors.orangeAccent : AppTheme.textSecondary),
              _HistMini('Alertas',      snapshot.alertasPendientes,
                  snapshot.alertasPendientes > 0 ? Colors.orangeAccent : AppTheme.primary),
              _HistMini('Conflictos',   snapshot.conflictosHorarioMes,
                  snapshot.conflictosHorarioMes  > 0 ? Colors.redAccent : AppTheme.primary),
              _HistMini('Planes OK',    snapshot.planesAprobados,       AppTheme.primary),
            ],
          ),
          if (snapshot.programas.isNotEmpty) ...[
            const SizedBox(height: 14),
            Divider(color: AppTheme.border, height: 1),
            const SizedBox(height: 12),
            Text(
              'PROGRAMAS (${snapshot.programas.length})',
              style: const TextStyle(
                color:         AppTheme.textSecondary,
                fontSize:      10,
                fontWeight:    FontWeight.w700,
                letterSpacing: 1.5,
              ),
            ),
            const SizedBox(height: 10),
            ...snapshot.programas.map((p) => _ProgramaRow(programa: p)),
          ],
        ],
      ),
    );
  }
}

class _ProgramaRow extends StatelessWidget {
  final SnapshotProgramaEntity programa;
  const _ProgramaRow({required this.programa});

  @override
  Widget build(BuildContext context) {
    final pct = (programa.avanceHorasPct / 100).clamp(0.0, 1.0);
    final barColor = pct >= 0.8
        ? AppTheme.primary
        : pct >= 0.4
            ? AppTheme.accent
            : Colors.orangeAccent;

    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  programa.programaNombre,
                  style: const TextStyle(
                      color: AppTheme.textPrimary, fontSize: 13, fontWeight: FontWeight.w500),
                  overflow: TextOverflow.ellipsis,
                ),
              ),
              const SizedBox(width: 8),
              Text(
                '${programa.horasEjecutadas}h / ${programa.horasPlanificadas}h',
                style: const TextStyle(color: AppTheme.textSecondary, fontSize: 11),
              ),
              const SizedBox(width: 6),
              Text(
                '${programa.avanceHorasPct.toStringAsFixed(0)}%',
                style: TextStyle(
                    color: barColor, fontSize: 12, fontWeight: FontWeight.bold),
              ),
            ],
          ),
          const SizedBox(height: 5),
          ClipRRect(
            borderRadius: BorderRadius.circular(3),
            child: LinearProgressIndicator(
              value:           pct,
              backgroundColor: AppTheme.surfaceLight,
              valueColor:      AlwaysStoppedAnimation<Color>(barColor),
              minHeight:       5,
            ),
          ),
        ],
      ),
    );
  }
}

class _HistMini extends StatelessWidget {
  final String label;
  final int    value;
  final Color  color;
  const _HistMini(this.label, this.value, this.color);

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 80,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('$value',
              style: TextStyle(color: color, fontSize: 20, fontWeight: FontWeight.w700)),
          Text(label,
              style: const TextStyle(color: AppTheme.textSecondary, fontSize: 10)),
        ],
      ),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Shared helpers
// ─────────────────────────────────────────────────────────────────────────────

class _SectionHeader extends StatelessWidget {
  final String   title;
  final IconData icon;
  final Color?   iconColor;
  const _SectionHeader(this.title, {required this.icon, this.iconColor});

  @override
  Widget build(BuildContext context) {
    return Row(children: [
      Icon(icon, color: iconColor ?? AppTheme.primary, size: 16),
      const SizedBox(width: 8),
      Text(
        title.toUpperCase(),
        style: const TextStyle(
          color:         AppTheme.textSecondary,
          fontSize:      11,
          fontWeight:    FontWeight.w700,
          letterSpacing: 1.5,
        ),
      ),
    ]);
  }
}

String _fmtDate(DateTime d) {
  const m = ['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'];
  return '${d.day} ${m[d.month - 1]} ${d.year}';
}