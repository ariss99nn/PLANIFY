// lib/features/ficha/domain/entities/mi_ficha_entity.dart

import 'ficha_entity.dart';

/// Una competencia (principal o transversal) con sus RAPs, en texto
/// legible — pensada para mostrarse directamente en UI o pasarse al chat.
class CompetenciaEntity {
  final String codigo;
  final String nombre;
  final String descripcion;
  final List<String> raps;

  const CompetenciaEntity({
    required this.codigo,
    required this.nombre,
    required this.descripcion,
    required this.raps,
  });
}

/// Competencia transversal: aplica a toda la formación, no a una
/// asignatura puntual. Puede marcar inducción (solo relevante en
/// trimestre 1).
class CompetenciaTransversalEntity extends CompetenciaEntity {
  final bool esInduccion;

  const CompetenciaTransversalEntity({
    required super.codigo,
    required super.nombre,
    required super.descripcion,
    required super.raps,
    required this.esInduccion,
  });
}

/// Asignatura del módulo actual con sus competencias principales.
class AsignaturaCompetenciasEntity {
  final String nombre;
  final String tipoDisplay;
  final List<CompetenciaEntity> competencias;

  const AsignaturaCompetenciasEntity({
    required this.nombre,
    required this.tipoDisplay,
    required this.competencias,
  });
}

/// Módulo del trimestre en curso con sus asignaturas.
class ModuloCompetenciasEntity {
  final String modulo;
  final List<AsignaturaCompetenciasEntity> asignaturas;

  const ModuloCompetenciasEntity({
    required this.modulo,
    required this.asignaturas,
  });
}

/// Vista de autoservicio de un estudiante sobre su propia ficha:
/// envuelve [FichaEntity] (misma info legible que ya usa gestión) y añade
/// las competencias del trimestre actual y las transversales vigentes.
class MiFichaEntity {
  final FichaEntity ficha;
  final List<ModuloCompetenciasEntity> competenciasTrimestre;
  final List<CompetenciaTransversalEntity> competenciasTransversales;

  const MiFichaEntity({
    required this.ficha,
    required this.competenciasTrimestre,
    required this.competenciasTransversales,
  });

  bool get tieneCompetencias =>
      competenciasTrimestre.isNotEmpty || competenciasTransversales.isNotEmpty;
}
