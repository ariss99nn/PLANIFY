// lib/features/competencias/domain/entities/competencia_entity.dart
import 'rap_entity.dart';

enum CompetenciaTipo {
  principal('PRINCIPAL', 'Principal'),
  transversal('TRANSVERSAL', 'Transversal');

  final String value;
  final String label;
  const CompetenciaTipo(this.value, this.label);

  static CompetenciaTipo fromValue(String value) => values.firstWhere(
        (e) => e.value == value,
        orElse: () => CompetenciaTipo.principal,
      );
}

/// Entidad de dominio para Competencia (coincide con
/// CompetenciaListSerializer / CompetenciaDetailSerializer del backend).
///
/// La misma clase se usa tanto para el listado/detalle de nivel superior
/// como para las competencias anidadas dentro de `AsignaturaEntity`
/// (`AsignaturaDetailSerializer.get_competencias` reutiliza
/// `CompetenciaListSerializer`), evitando duplicar una entidad "resumen".
class CompetenciaEntity {
  final int id;
  final int? asignaturaId;
  final String? asignaturaNombre;
  final String codigo;
  final String nombre;
  final String descripcion;
  final CompetenciaTipo tipo;
  final String tipoDisplay;
  final bool esInduccion;
  // MODIFICACIÓN: corrige el typo histórico `inductionActiva` ->
  // `induccionActiva` (coincide con el campo real `induccion_activa` del
  // backend). El nombre anterior no tenía impacto funcional porque solo se
  // usaba internamente, pero arrastraba el error por todas las pantallas.
  final bool induccionActiva;
  final int? horasTrimestre;
  final int totalResultados;

  // MODIFICACIÓN: antes `List<Map<String, dynamic>>` (acceso con
  // `r['codigo']`, `r['descripcion']`). Ahora `List<RapEntity>` tipada.
  final List<RapEntity> resultados;

  final DateTime? createdAt;
  final DateTime? updatedAt;

  const CompetenciaEntity({
    required this.id,
    this.asignaturaId,
    this.asignaturaNombre,
    required this.codigo,
    required this.nombre,
    this.descripcion = '',
    required this.tipo,
    required this.tipoDisplay,
    this.esInduccion = false,
    this.induccionActiva = true,
    this.horasTrimestre,
    this.totalResultados = 0,
    this.resultados = const [],
    this.createdAt,
    this.updatedAt,
  });

  bool get isPrincipal => tipo == CompetenciaTipo.principal;
  bool get isTransversal => tipo == CompetenciaTipo.transversal;
}
