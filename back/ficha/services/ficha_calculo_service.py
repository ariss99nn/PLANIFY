# ficha/services/ficha_calculo_service.py
"""
Servicio de cálculo automático para fichas.

Centraliza la lógica que antes se pedía manualmente en el formulario
(horas/semana y fecha de finalización estimada), derivándola de:
  - Las horas totales del programa/versión (horas de competencias/módulos).
  - El número de trimestres correspondientes (normal o cadena de formación).
  - El nivel de formación del programa (Técnico, Tecnólogo, Curso Corto),
    que define si existe o no etapa productiva y su duración.

Supuestos documentados (ajustables aquí, en un solo lugar):
  - Un trimestre (lectivo o productivo) equivale a 12 semanas.
  - Entre trimestre y trimestre se deja 1 semana de receso/vacaciones.
  - La etapa productiva (contrato de aprendizaje) dura
    `programa.trimestres_productivos_efectivos` trimestres (2 para Técnico
    y Tecnólogo, 0 para Curso Corto, según el estándar SENA en PRESETS,
    salvo que el programa la sobrescriba explícitamente).
  - Los Cursos Cortos no tienen etapa productiva.
  - Las fichas solo pueden iniciar en los cortes de matrícula del SENA:
    enero, marzo, julio y octubre.

MODIFICACIÓN (Módulo 7 - Programas): la duración de la etapa productiva
ya no es una constante fija en semanas por nivel
(`SEMANAS_PRODUCTIVA_POR_NIVEL`, ahora eliminada). Se calcula a partir de
`Programa.trimestres_productivos_efectivos` (dato versionable por
programa) multiplicado por `SEMANAS_POR_TRIMESTRE`, para que la etapa
productiva use la misma unidad (trimestres) que la etapa lectiva y sea
consistente con `Programa.trimestres_formacion_totales`.
"""
from datetime import timedelta
from django.core.exceptions import ValidationError
from programa.models.programa_model import Programa

SEMANAS_POR_TRIMESTRE = 12

# Semana de receso/vacaciones entre trimestres consecutivos.
SEMANAS_VACACIONES_ENTRE_TRIMESTRES = 1

# Meses en los que el SENA abre matrícula. Una ficha nueva solo puede
# iniciar en uno de estos meses (día libre dentro del mes).
MESES_INICIO_PERMITIDOS = (1, 3, 7, 10)
_NOMBRES_MESES_INICIO = {
    1: 'enero', 3: 'marzo', 7: 'julio', 10: 'octubre',
}

# Días hábiles de formación, en orden. Sábado se usa solo como
# desahogo cuando la jornada no alcanza a cubrir las horas/semana de
# lunes a viernes (típico en jornada Noche).
DIAS_HABILES = ['LUNES', 'MARTES', 'MIERCOLES', 'JUEVES', 'VIERNES']
DIA_SABADO = 'SABADO'

# Horas máximas "cómodas" por día antes de necesitar desahogo de sábado,
# según la jornada (una jornada Noche tiene una ventana horaria más
# corta que Mañana/Tarde, por lo que se satura primero).
HORAS_MAX_DIA_POR_JORNADA = {
    'MANANA': 6,
    'TARDE':  6,
    'NOCHE':  3,
    'MIXTA':  8,
}


def trimestres_correspondientes(programa, cadena_formacion):
    """
    Devuelve el número de trimestres que le corresponden a una ficha según
    si es de cadena de formación o no, siguiendo la misma regla usada por
    Ficha.clean() / Ficha.trimestres_restantes.

    La cadena de formación existe precisamente para esto: un programa de
    Tecnología que normalmente exige `trimestres_totales` trimestres
    lectivos permite, en su modalidad de cadena, cursarlos en
    `trimestres_cadena` (siempre menor) — es decir, la ficha se "ahorra"
    la diferencia frente a la oferta estándar.
    """
    if cadena_formacion and programa.trimestres_cadena:
        return programa.trimestres_cadena
    return programa.trimestres_totales


def puede_usar_cadena_formacion(programa):
    """
    True si el programa está habilitado para fichas de cadena de
    formación (nivel Tecnología + tipo_formacion CADENA_FORMACION +
    trimestres_cadena configurado). Se usa tanto en la validación del
    backend como para que el frontend explique, antes de fallar, por qué
    el interruptor de "Cadena de formación" está deshabilitado.
    """
    return (
        programa.nivel == Programa.Nivel.TECNOLOGIA
        and programa.tipo_formacion == Programa.TipoFormacion.CADENA_FORMACION
        and bool(programa.trimestres_cadena)
    )


def validar_fecha_inicio_periodo(fecha_inicio):
    """
    Valida que la fecha de inicio caiga en uno de los cortes de matrícula
    del SENA (enero, marzo, julio, octubre). Lanza ValidationError si no.
    Se aplica solo en creación: una ficha ya activa puede seguir
    operando aunque el calendario de cortes cambie a futuro.
    """
    if fecha_inicio.month not in MESES_INICIO_PERMITIDOS:
        meses = ', '.join(_NOMBRES_MESES_INICIO[m] for m in MESES_INICIO_PERMITIDOS)
        raise ValidationError(
            f'Las fichas solo pueden iniciar en los cortes de matrícula '
            f'del SENA: {meses}.'
        )


def _total_horas_formacion(version):
    """
    Horas totales de formación a distribuir: se prioriza la suma real de
    módulos activos de la versión (que a su vez suman las horas de sus
    asignaturas/competencias); si la versión aún no tiene módulos cargados,
    se usa el total declarado a nivel de programa como respaldo.
    """
    total_version = version.total_horas
    if total_version:
        return total_version
    return version.programa.total_horas


def calcular_horas_semanales(version, cadena_formacion):
    """
    horas/semana = horas totales de formación / (trimestres correspondientes * semanas por trimestre)

    Distribuye las horas de las competencias/módulos del programa a lo largo
    de los trimestres de la ficha, resultando en una carga semanal objetivo.
    """
    programa = version.programa
    trimestres = trimestres_correspondientes(programa, cadena_formacion)
    if not trimestres:
        return 1

    total_semanas = trimestres * SEMANAS_POR_TRIMESTRE
    total_horas = _total_horas_formacion(version)
    if not total_horas or not total_semanas:
        return 1

    horas = round(total_horas / total_semanas)
    return max(1, horas)


def calcular_fecha_paso_etapa_productiva(fecha_inicio, version, cadena_formacion):
    """
    MODIFICACIÓN (Módulo 7 - Programas): fecha estimada en la que la ficha
    termina su etapa lectiva y pasa a etapa productiva. Antes solo existía
    la fecha de finalización total (lectiva + productiva juntas); esta
    función aísla el corte, tal como lo pide el módulo ("fecha estimada de
    paso a etapa productiva" como dato independiente).

    Fecha de paso = fecha_inicio
        + (trimestres lectivos correspondientes * semanas por trimestre)
        + (1 semana de receso * (trimestres lectivos - 1))
    """
    programa = version.programa
    trimestres = trimestres_correspondientes(programa, cadena_formacion)
    semanas_lectiva = trimestres * SEMANAS_POR_TRIMESTRE
    semanas_vacaciones = max(0, trimestres - 1) * SEMANAS_VACACIONES_ENTRE_TRIMESTRES
    return fecha_inicio + timedelta(weeks=semanas_lectiva + semanas_vacaciones)


def calcular_fecha_finalizacion(fecha_inicio, version, cadena_formacion):
    """
    Fecha fin estimada = fecha estimada de paso a etapa productiva
        + (trimestres productivos del programa * semanas por trimestre).

    Los cursos cortos (trimestres_productivos_efectivos == 0) terminan en
    la misma fecha en la que "pasarían" a etapa productiva, es decir, no
    tienen etapa productiva.
    """
    programa = version.programa
    fecha_paso_productiva = calcular_fecha_paso_etapa_productiva(
        fecha_inicio, version, cadena_formacion,
    )
    semanas_productiva = programa.trimestres_productivos_efectivos * SEMANAS_POR_TRIMESTRE
    return fecha_paso_productiva + timedelta(weeks=semanas_productiva)


def distribucion_semanal(horas_semana, jornada):
    """
    Reparte `horas_semana` entre los días hábiles (lunes a viernes),
    priorizando siempre el horario propio de la jornada, y solo agrega
    sábado como desahogo cuando las horas no alcanzan a cubrirse de
    lunes a viernes dentro del límite cómodo de la jornada — el caso
    típico de jornada Noche, cuya ventana horaria diaria es más corta.

    Jornada Mixta reparte alternando bloques de mañana y tarde entre los
    días (un día puede quedar de mañana y otro de tarde), en vez de
    partir cada día por la mitad.

    Devuelve una lista de dicts: [{'dia': 'LUNES', 'horas': 4, 'franja':
    'MANANA'}, ...]. Es una sugerencia informativa para planificación;
    la generación real y sin colisiones de bloques de horario vive en el
    módulo `bhorario` (HorarioGeneratorService), que sí conoce
    disponibilidad de docentes y aulas.
    """
    if horas_semana <= 0:
        return []

    max_por_dia = HORAS_MAX_DIA_POR_JORNADA.get(jornada, 6)
    dias = list(DIAS_HABILES)

    restante = horas_semana
    resultado = []

    # 1) Reparto base equitativo de lunes a viernes, respetando el tope
    #    diario de la jornada.
    for i, dia in enumerate(dias):
        dias_restantes = len(dias) - i
        objetivo_dia = min(max_por_dia, -(-restante // dias_restantes))  # ceil
        franja = _franja_mixta(i) if jornada == 'MIXTA' else jornada
        resultado.append({'dia': dia, 'horas': objetivo_dia, 'franja': franja})
        restante -= objetivo_dia

    # 2) Si aún sobran horas tras saturar lunes-viernes (común en Noche),
    #    se agrega sábado como caso fortuito documentado.
    if restante > 0:
        resultado.append({
            'dia': DIA_SABADO,
            'horas': restante,
            'franja': jornada,
            'motivo': (
                'Horas que no alcanzaron a cubrirse de lunes a viernes '
                'dentro de la ventana horaria de la jornada.'
            ),
        })

    return [r for r in resultado if r['horas'] > 0]


def _franja_mixta(indice_dia):
    """Alterna mañana/tarde por día para jornada Mixta."""
    return 'MANANA' if indice_dia % 2 == 0 else 'TARDE'


def calendario_trimestres(fecha_inicio, programa, cadena_formacion):
    """
    Calendario informativo trimestre a trimestre desde el inicio hasta el
    fin de la etapa lectiva, incluyendo la semana de receso entre
    trimestres. El trimestre avanza cada `SEMANAS_POR_TRIMESTRE` semanas
    (+ el receso) hasta llegar al tope del programa/modalidad; ese avance
    real se aplica con `Ficha.avanzar_trimestre()`, este calendario solo
    lo anticipa para que el usuario entienda las fechas.
    """
    trimestres = trimestres_correspondientes(programa, cadena_formacion)
    cursor = fecha_inicio
    calendario = []
    for numero in range(1, trimestres + 1):
        inicio = cursor
        fin = inicio + timedelta(weeks=SEMANAS_POR_TRIMESTRE) - timedelta(days=1)
        calendario.append({
            'trimestre': numero,
            'fecha_inicio': inicio.isoformat(),
            'fecha_fin': fin.isoformat(),
        })
        cursor = fin + timedelta(days=1) + timedelta(weeks=SEMANAS_VACACIONES_ENTRE_TRIMESTRES)
    return calendario


def calendario_trimestres_productivos(fecha_inicio, version, cadena_formacion):
    """
    MODIFICACIÓN (Módulo 7 - Programas): calendario informativo de la
    etapa productiva, análogo a `calendario_trimestres` (etapa lectiva).
    Empieza justo en `calcular_fecha_paso_etapa_productiva` y no incluye
    semana de receso entre sus trimestres (el contrato de aprendizaje es
    continuo). Devuelve lista vacía si el programa no tiene etapa
    productiva (p.ej. Curso Corto).
    """
    programa = version.programa
    trimestres_productivos = programa.trimestres_productivos_efectivos
    if not trimestres_productivos:
        return []

    cursor = calcular_fecha_paso_etapa_productiva(fecha_inicio, version, cadena_formacion)
    calendario = []
    for numero in range(1, trimestres_productivos + 1):
        inicio = cursor
        fin = inicio + timedelta(weeks=SEMANAS_POR_TRIMESTRE) - timedelta(days=1)
        calendario.append({
            'trimestre_productivo': numero,
            'fecha_inicio': inicio.isoformat(),
            'fecha_fin': fin.isoformat(),
        })
        cursor = fin + timedelta(days=1)
    return calendario


# MODIFICACIÓN (Módulo 1 - Fichas): antes `codigo_ficha` se pedía como
# campo de texto libre al usuario (tanto en `FichaCreateSerializer` como
# en el formulario de Flutter), con `unique=True` en la BD como única red
# de seguridad. El módulo pide explícitamente que se genere solo,
# siguiendo el patrón numérico del SENA (ej. 366478, 366572) y sin
# duplicados. Se implementa como un secuencial numérico de 6 dígitos: se
# toma el código numérico más alto ya usado y se incrementa, con
# reintentos ante colisión (defensivo — el `unique=True` del modelo ya
# lo garantiza a nivel de BD, esto solo evita que una carrera de
# condición haga fallar la petición con un IntegrityError feo).
CODIGO_FICHA_BASE = 300000


def generar_codigo_ficha():
    """
    Genera el siguiente código de ficha disponible, siguiendo el patrón
    numérico de 6 dígitos usado por el SENA. Ignora códigos históricos que
    no sean puramente numéricos (por si alguna ficha antigua se creó con
    un código manual no estándar) para no romper el secuencial.
    """
    from ficha.models.ficha_model import Ficha

    codigos_numericos = (
        Ficha.objects
        .filter(codigo_ficha__regex=r'^\d+$')
        .values_list('codigo_ficha', flat=True)
    )
    ultimo = max((int(c) for c in codigos_numericos), default=0)
    siguiente = max(ultimo, CODIGO_FICHA_BASE - 1) + 1
    return str(siguiente)


def generar_codigo_ficha_unico(intentos=5):
    """
    Igual que `generar_codigo_ficha`, pero verificando disponibilidad real
    contra la BD y reintentando si hay colisión (condición de carrera
    entre el cálculo y el `save()` de otra petición concurrente). El
    `unique=True` del modelo sigue siendo la garantía final; esto solo
    reduce la probabilidad de que el usuario vea un error de validación
    por una colisión que, en la práctica, es evitable reintentando.
    """
    from ficha.models.ficha_model import Ficha

    for _ in range(intentos):
        codigo = generar_codigo_ficha()
        if not Ficha.objects.filter(codigo_ficha=codigo).exists():
            return codigo
    # Última red de seguridad, extremadamente improbable de alcanzar.
    raise ValidationError(
        'No se pudo generar un código de ficha único, intenta de nuevo.'
    )
