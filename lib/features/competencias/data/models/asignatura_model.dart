// lib/features/competencias/data/models/asignatura_model.dart
import '../../../docentes/data/models/habilitacion_model.dart';
import '../../domain/entities/asignatura_entity.dart';
import 'competencia_model.dart';

class AsignaturaModel extends AsignaturaEntity {
  const AsignaturaModel({
    required super.id,
    super.moduloId,
    required super.nombre,
    super.descripcion,
    required super.orden,
    required super.moduloNombre,
    required super.tipo,
    required super.tipoDisplay,
    required super.estado,
    required super.estadoDisplay,
    required super.horasLectivas,
    required super.horasPracticas,
    required super.totalHoras,
    required super.totalCompetencias,
    super.competencias,
    super.docentesAsignados,
    super.createdAt,
    super.updatedAt,
  });

  factory AsignaturaModel.fromListJson(Map<String, dynamic> j) {
    return AsignaturaModel(
      id: j['id'] as int,
      nombre: j['nombre'] as String,
      orden: j['orden'] as int,
      moduloNombre: (j['modulo_nombre'] as String?) ?? '',
      tipo: AsignaturaTipo.fromValue(j['tipo'] as String),
      tipoDisplay: (j['tipo_display'] as String?) ?? j['tipo'] as String,
      estado: AsignaturaEstado.fromValue(j['estado'] as String),
      estadoDisplay:
          (j['estado_display'] as String?) ?? j['estado'] as String,
      horasLectivas: j['horas_lectivas'] as int,
      horasPracticas: j['horas_practicas'] as int,
      totalHoras: j['total_horas'] as int,
      totalCompetencias: j['total_competencias'] as int? ?? 0,
    );
  }

  factory AsignaturaModel.fromDetailJson(Map<String, dynamic> j) {
    return AsignaturaModel(
      id: j['id'] as int,
      moduloId: j['modulo'] as int?,
      nombre: j['nombre'] as String,
      descripcion: (j['descripcion'] as String?) ?? '',
      orden: j['orden'] as int,
      moduloNombre: (j['modulo_nombre'] as String?) ?? '',
      tipo: AsignaturaTipo.fromValue(j['tipo'] as String),
      tipoDisplay: (j['tipo_display'] as String?) ?? j['tipo'] as String,
      estado: AsignaturaEstado.fromValue(j['estado'] as String),
      estadoDisplay:
          (j['estado_display'] as String?) ?? j['estado'] as String,
      horasLectivas: j['horas_lectivas'] as int,
      horasPracticas: j['horas_practicas'] as int,
      totalHoras: j['total_horas'] as int,
      totalCompetencias: 0,
      // MODIFICACIÓN (Módulo 8): antes `List<Map<String, dynamic>>` cruda.
      // `CompetenciaListSerializer` (mismo shape que el listado propio de
      // competencias) se parsea con `CompetenciaModel.fromListJson`.
      competencias: (j['competencias'] as List?)
              ?.map((e) =>
                  CompetenciaModel.fromListJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      // MODIFICACIÓN (Módulo 8): antes se leía como `d['docente']?['nombre']`,
      // un shape que NO corresponde a `HabilitacionDocenteListSerializer`
      // (que devuelve `docente_nombre` plano, no un objeto `docente`
      // anidado) — ese acceso nunca encontraba el nombre real y siempre
      // caía al fallback `'Docente'`. Se reutiliza directamente
      // `HabilitacionModel.fromJson` (mismo serializer, mismo parser que ya
      // usa el módulo `docentes`), corrigiendo el bug de paso.
      docentesAsignados: (j['docentes_asignados'] as List?)
              ?.map((e) =>
                  HabilitacionModel.fromJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      createdAt: j['created_at'] != null
          ? DateTime.tryParse(j['created_at'] as String)
          : null,
      updatedAt: j['updated_at'] != null
          ? DateTime.tryParse(j['updated_at'] as String)
          : null,
    );
  }
}
