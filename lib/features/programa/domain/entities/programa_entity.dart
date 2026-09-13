// lib/features/programa/domain/entities/programa_entity.dart
import 'version_programa_entity.dart';

enum ProgramaNivel {
  tecnico('TECNICO', 'Técnico'),
  tecnologia('TECNOLOGIA', 'Tecnología'),
  cursoCorto('CURSO_CORTO', 'Curso Corto');

  final String value;
  final String label;
  const ProgramaNivel(this.value, this.label);

  static ProgramaNivel fromValue(String value) => values.firstWhere(
        (e) => e.value == value,
        orElse: () => ProgramaNivel.tecnico,
      );
}

enum ProgramaEstado {
  activo('ACTIVO', 'Activo'),
  inactivo('INACTIVO', 'Inactivo'),
  enRevision('EN_REVISION', 'En revisión');

  final String value;
  final String label;
  const ProgramaEstado(this.value, this.label);

  static ProgramaEstado fromValue(String value) => values.firstWhere(
        (e) => e.value == value,
        orElse: () => ProgramaEstado.activo,
      );
}

enum ProgramaTipoFormacion {
  porOferta('POR_OFERTA', 'Por Oferta'),
  cadenaFormacion('CADENA_FORMACION', 'Cadena de Formación'),
  otro('OTRO', 'Otro');

  final String value;
  final String label;
  const ProgramaTipoFormacion(this.value, this.label);

  static ProgramaTipoFormacion fromValue(String value) => values.firstWhere(
        (e) => e.value == value,
        orElse: () => ProgramaTipoFormacion.porOferta,
      );
}

/// Valores de referencia aproximados por nivel, para autocompletar el
/// formulario de creación/edición de programas.
///
/// IMPORTANTE: debe reflejar `Programa.PRESETS` en el backend
/// (programa/models/programa_model.py). La validación real (la que no se
/// puede saltar) vive en el backend; esto es solo para agilizar la carga
/// y evitar que el usuario tenga que recordar las cifras de memoria.
class ProgramaPreset {
  /// Trimestres lectivos sugeridos (trimestres_totales).
  final int trimestresTotales;
  final int? horasLectivas;
  final int? horasPracticas;
  final int? horasLectivasMin;
  final int? horasLectivasMax;
  final int? duracionMesesAprox;
  final bool permiteCadenaFormacion;
  final String descripcion;
  // MODIFICACIÓN (Módulo 7): trimestres de etapa productiva de
  // referencia SENA por nivel. Debe reflejar
  // `Programa.PRESETS[nivel]['trimestres_productivos']` en el backend.
  // Se usa solo como texto de ayuda en el formulario; el valor real
  // efectivo (override o preset) siempre lo calcula el backend.
  final int trimestresProductivos;
  // MODIFICACIÓN (más automatización, cifras oficiales SENA): duración
  // sugerida para precargar 'Horas lectivas' en Curso Corto. Antes el
  // formulario usaba el punto medio del rango (60 h); la fuente oficial
  // indica que la duración más común es 40 h. Null en los niveles donde
  // no aplica (Técnico/Tecnología no tienen una única cifra "popular").
  final int? horasLectivasSugerida;

  const ProgramaPreset({
    required this.trimestresTotales,
    this.horasLectivas,
    this.horasPracticas,
    this.horasLectivasMin,
    this.horasLectivasMax,
    this.duracionMesesAprox,
    required this.permiteCadenaFormacion,
    required this.descripcion,
    required this.trimestresProductivos,
    this.horasLectivasSugerida,
  });

  static const Map<ProgramaNivel, ProgramaPreset> byNivel = {
    ProgramaNivel.tecnologia: ProgramaPreset(
      trimestresTotales: 7,
      horasLectivas: 3120,
      horasPracticas: 864,
      duracionMesesAprox: 27,
      permiteCadenaFormacion: true,
      descripcion:
          '≈ 9 trimestres (7 lectivos + 2 productivos) · ≈ 27 meses en total.',
      trimestresProductivos: 2,
    ),
    ProgramaNivel.tecnico: ProgramaPreset(
      trimestresTotales: 2,
      // MODIFICACIÓN: antes sin sugerencia de horas (hueco). Cifras
      // oficiales SENA: Etapa Lectiva ≈ 1.320 h totales, repartidas
      // teoría/práctica con la misma proporción de referencia usada en
      // Tecnología (3120:864 ≈ 78:22).
      horasLectivas: 1040,
      horasPracticas: 280,
      duracionMesesAprox: 12,
      permiteCadenaFormacion: false,
      descripcion: 'Etapa Lectiva ≈ 1.320 h + Etapa Productiva ≈ 6 meses '
          '(≈ 880-1.320 h) · ≈ 12-15 meses y ≈ 2.208-2.640 h en total.',
      trimestresProductivos: 2,
    ),
    ProgramaNivel.cursoCorto: ProgramaPreset(
      trimestresTotales: 1,
      horasLectivasMin: 40,
      horasLectivasMax: 80,
      horasPracticas: 0,
      permiteCadenaFormacion: false,
      descripcion: 'Entre 40 y 80 horas lectivas · sin etapa productiva '
          '· la duración más común es 40 h.',
      trimestresProductivos: 0,
      horasLectivasSugerida: 40,
    ),
  };
}

/// Resumen de programa (coincide con ProgramaListSerializer).
class ProgramaResumenEntity {
  final int id;
  final String nombre;
  final ProgramaNivel nivel;
  final String nivelDisplay;
  final ProgramaEstado estado;
  final String estadoDisplay;
  final ProgramaTipoFormacion tipoFormacion;
  final String tipoFormacionDisplay;
  final int horasLectivas;
  final int horasPracticas;
  final int totalHoras;
  final int totalVersiones;
  // MODIFICACIÓN (Módulo 7): total de trimestres de la formación completa
  // (lectiva + productiva), p.ej. 9 para Tecnólogo (7 lectivos + 2
  // productivos). Coincide con ProgramaListSerializer.
  final int trimestresFormacionTotales;
  // MODIFICACIÓN (más automatización): duración total estimada
  // (lectiva + productiva) en meses, calculada en vivo por el backend a
  // partir de los trimestres reales del programa (no es un preset
  // estático). Ver Programa.duracion_estimada_meses.
  final int duracionEstimadaMeses;

  const ProgramaResumenEntity({
    required this.id,
    required this.nombre,
    required this.nivel,
    required this.nivelDisplay,
    required this.estado,
    required this.estadoDisplay,
    required this.tipoFormacion,
    required this.tipoFormacionDisplay,
    required this.horasLectivas,
    required this.horasPracticas,
    required this.totalHoras,
    required this.totalVersiones,
    required this.trimestresFormacionTotales,
    required this.duracionEstimadaMeses,
  });

  /// Reconstruye una fila de lista a partir del detalle completo, útil
  /// tras crear/actualizar para mantener la lista local sincronizada sin
  /// tener que pegarle de nuevo al endpoint de lista.
  factory ProgramaResumenEntity.fromDetail(ProgramaEntity p) {
    return ProgramaResumenEntity(
      id: p.id,
      nombre: p.nombre,
      nivel: p.nivel,
      nivelDisplay: p.nivelDisplay,
      estado: p.estado,
      estadoDisplay: p.estadoDisplay,
      tipoFormacion: p.tipoFormacion,
      tipoFormacionDisplay: p.tipoFormacionDisplay,
      horasLectivas: p.horasLectivas,
      horasPracticas: p.horasPracticas,
      totalHoras: p.totalHoras,
      totalVersiones: p.versiones.length,
      trimestresFormacionTotales: p.trimestresFormacionTotales,
      duracionEstimadaMeses: p.duracionEstimadaMeses,
    );
  }
}

/// Detalle de programa (coincide con ProgramaDetailSerializer).
class ProgramaEntity {
  final int id;
  final String nombre;
  final String descripcion;
  final ProgramaNivel nivel;
  final String nivelDisplay;
  final int horasLectivas;
  final int horasPracticas;
  final int totalHoras;
  final ProgramaEstado estado;
  final String estadoDisplay;
  final int trimestresTotales;
  final ProgramaTipoFormacion tipoFormacion;
  final String tipoFormacionDisplay;
  final int? trimestresCadena;
  // MODIFICACIÓN (Módulo 7): override explícito de trimestres de etapa
  // productiva a nivel de programa (null = usa el preset SENA del nivel,
  // ver `trimestresProductivosEfectivos`). Coincide con
  // `Programa.trimestres_productivos` en el backend.
  final int? trimestresProductivos;
  // Valor efectivo (override si existe, si no el preset SENA por nivel) y
  // el total de trimestres de la formación completa (lectiva +
  // productiva), p.ej. 9 para Tecnólogo (7 lectivos + 2 productivos).
  // Ambos son de solo lectura: los calcula el backend
  // (`ProgramaDetailSerializer`).
  final int trimestresProductivosEfectivos;
  final int trimestresFormacionTotales;
  // MODIFICACIÓN (más automatización): duración total estimada
  // (lectiva + productiva) calculada en vivo por el backend a partir de
  // los trimestres reales del programa. Ver
  // Programa.duracion_estimada_semanas / duracion_estimada_meses.
  final int duracionEstimadaSemanas;
  final int duracionEstimadaMeses;
  final List<VersionResumenEntity> versiones;
  final DateTime createdAt;
  final DateTime updatedAt;

  const ProgramaEntity({
    required this.id,
    required this.nombre,
    required this.descripcion,
    required this.nivel,
    required this.nivelDisplay,
    required this.horasLectivas,
    required this.horasPracticas,
    required this.totalHoras,
    required this.estado,
    required this.estadoDisplay,
    required this.trimestresTotales,
    required this.tipoFormacion,
    required this.tipoFormacionDisplay,
    required this.trimestresCadena,
    required this.trimestresProductivos,
    required this.trimestresProductivosEfectivos,
    required this.trimestresFormacionTotales,
    required this.duracionEstimadaSemanas,
    required this.duracionEstimadaMeses,
    required this.versiones,
    required this.createdAt,
    required this.updatedAt,
  });

  /// Refleja Programa.clean(): solo aplica/requiere trimestres_cadena
  /// cuando el tipo de formación es cadena de formación.
  bool get esCadenaFormacion =>
      tipoFormacion == ProgramaTipoFormacion.cadenaFormacion;
}
