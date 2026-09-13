// lib/features/competencias/domain/entities/asignatura_entity.dart
import '../../../docentes/domain/entities/habilitacion_entity.dart';
import 'competencia_entity.dart';

// MODIFICACIÓN (Módulo 8 - Competencias, refactor Clean Architecture):
// antes de esto, el "tipo" de asignatura vivía como String suelto
// ('TEORICA' | 'PRACTICA' | 'TEORICO_PRACTICA') repetido en cada pantalla.
// Se formaliza como enum, igual que en `programa`/`docentes`. La etiqueta de
// TEORICO_PRACTICA se muestra como "Mixta" (el término que usa el
// requerimiento del módulo), aunque el value que viaja al backend sigue
// siendo 'TEORICO_PRACTICA' (coincide con Asignatura.Tipo en el backend).
enum AsignaturaTipo {
  teorica('TEORICA', 'Teórica'),
  practica('PRACTICA', 'Práctica'),
  mixta('TEORICO_PRACTICA', 'Mixta');

  final String value;
  final String label;
  const AsignaturaTipo(this.value, this.label);

  static AsignaturaTipo fromValue(String value) => values.firstWhere(
        (e) => e.value == value,
        orElse: () => AsignaturaTipo.mixta,
      );
}

enum AsignaturaEstado {
  activa('ACTIVA', 'Activa'),
  inactiva('INACTIVA', 'Inactiva');

  final String value;
  final String label;
  const AsignaturaEstado(this.value, this.label);

  static AsignaturaEstado fromValue(String value) => values.firstWhere(
        (e) => e.value == value,
        orElse: () => AsignaturaEstado.activa,
      );
}

/// Entidad de dominio para Asignatura (coincide con
/// AsignaturaListSerializer / AsignaturaDetailSerializer del backend).
///
/// Una sola clase cubre listado y detalle (igual convención que
/// `HabilitacionEntity` en `docentes`): los campos exclusivos de detalle
/// (competencias, docentesAsignados, descripcion, etc.) quedan vacíos/con
/// default en las filas de listado, donde el backend no los envía.
class AsignaturaEntity {
  final int id;
  final int? moduloId;
  final String nombre;
  final String descripcion;
  final int orden;
  final String moduloNombre;
  final AsignaturaTipo tipo;
  final String tipoDisplay;
  final AsignaturaEstado estado;
  final String estadoDisplay;
  final int horasLectivas;
  final int horasPracticas;
  final int totalHoras;
  final int totalCompetencias;

  // MODIFICACIÓN: antes `List<Map<String, dynamic>>` sin tipar (el detalle
  // de asignatura accedía a los campos con `c['codigo']`, `c['nombre']`,
  // sin seguridad de tipos). Ahora usa las entidades reales de dominio:
  // `CompetenciaEntity` para las competencias asociadas y
  // `HabilitacionEntity` (reutilizada de `docentes`, mismo patrón que
  // `programa/ModuloDetailView`) para los docentes habilitados.
  final List<CompetenciaEntity> competencias;
  final List<HabilitacionEntity> docentesAsignados;

  final DateTime? createdAt;
  final DateTime? updatedAt;

  const AsignaturaEntity({
    required this.id,
    this.moduloId,
    required this.nombre,
    this.descripcion = '',
    required this.orden,
    required this.moduloNombre,
    required this.tipo,
    required this.tipoDisplay,
    required this.estado,
    required this.estadoDisplay,
    required this.horasLectivas,
    required this.horasPracticas,
    required this.totalHoras,
    required this.totalCompetencias,
    this.competencias = const [],
    this.docentesAsignados = const [],
    this.createdAt,
    this.updatedAt,
  });

  bool get isActiva => estado == AsignaturaEstado.activa;
}
