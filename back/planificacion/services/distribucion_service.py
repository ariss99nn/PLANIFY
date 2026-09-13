# planificacion/services/distribucion_service.py
"""
Servicio de distribución automática de competencias en planes trimestrales.

Objetivo (Módulo 7 - Programas): "cuando existan múltiples fichas del
mismo programa, distribuir automáticamente las competencias para
equilibrar la carga académica."

Este módulo es nuevo (no existía distribución automática de competencias
en trimestres antes de esta modificación). Se apoya en los modelos ya
existentes de la app `planificacion` (PlanTrimestral, ItemPlan) y en el
currículo definido en `programa`/`competencia`, sin tocar su arquitectura.

Reglas aplicadas:
  1. La inducción SIEMPRE va en el trimestre 1 de cada ficha. Es una
     competencia transversal marcada `es_induccion=True` (y
     `induccion_activa=True`); nunca participa en el reparto balanceado
     ni puede moverse a otro trimestre.
  2. Dentro de cada ficha, el resto de competencias (principales de cada
     asignatura/módulo + transversales normales) se reparte entre los
     trimestres disponibles con una estrategia greedy de "cubeta menos
     cargada" (least-loaded bucket): en cada paso, la siguiente
     competencia se asigna al trimestre que hasta ese momento acumula
     menos horas. Esto evita que un trimestre quede sobrecargado y otro
     casi vacío.
  3. Cuando varias fichas activas comparten la misma versión de programa
     (cursan en paralelo), cada ficha recibe un desplazamiento de orden
     distinto (`rotacion`) antes de aplicar el reparto de (2). Así, dos
     fichas paralelas no terminan exigiendo la misma competencia "pesada"
     en el mismo trimestre, lo que reparte también la carga entre los
     docentes/aulas de esas fichas en vez de sincronizarlas todas igual.

Es idempotente: nunca sobrescribe un PlanTrimestral que ya existe para
(ficha, trimestre) -- típicamente porque ya fue editado a mano o está en
un estado de aprobación posterior a BORRADOR. Solo genera lo que falta.
"""
from django.db import transaction

from competencia.models.asignatura_model import Asignatura
from competencia.models.competencia_model import Competencia
from ficha.models.ficha_model import Ficha
from ficha.services.ficha_calculo_service import (
    calendario_trimestres,
    trimestres_correspondientes,
)
from planificacion.models.item_plan_model import ItemPlan
from planificacion.models.plan_trimestral_model import PlanTrimestral
from programa.models.modulo_model import Modulo


def _curriculo_version(version):
    """
    Construye el currículo de una versión de programa como dos listas de
    dicts `{'competencia': Competencia, 'horas': int}`:
      - induccion: competencias transversales de inducción activa.
      - resto: el resto (principales de módulos/asignaturas activos, en
        orden curricular, + transversales no-inducción).

    Para competencias PRINCIPALES (sin campo de horas propio), las horas
    de la asignatura se reparten equitativamente entre sus competencias
    principales asociadas, evitando exceder `asignatura.total_horas`
    cuando una asignatura tiene más de una competencia principal.
    """
    induccion, resto = [], []

    for comp in Competencia.objects.filter(
        tipo=Competencia.TipoCompetencia.TRANSVERSAL,
    ).order_by('codigo'):
        item = {'competencia': comp, 'horas': comp.horas_trimestre_transversal or 0}
        if comp.es_induccion and comp.induccion_activa:
            induccion.append(item)
        else:
            resto.append(item)

    modulos = (
        version.modulos
        .filter(estado=Modulo.Estado.ACTIVO)
        .order_by('orden')
        .prefetch_related('asignaturas__competencias')
    )
    for modulo in modulos:
        asignaturas = modulo.asignaturas.filter(
            estado=Asignatura.Estado.ACTIVA,
        ).order_by('orden')
        for asignatura in asignaturas:
            principales = list(asignatura.competencias.all().order_by('codigo'))
            if not principales:
                continue
            # MODIFICACIÓN (Módulo 8 - Competencias): el reparto equitativo
            # de horas entre competencias principales de una asignatura ya
            # no vive solo aquí — se centralizó en
            # `Competencia.horas_estimadas` (mismo modelo) para que
            # reportes/analítica/exportación usen exactamente el mismo
            # cálculo sin duplicar la fórmula.
            for comp in principales:
                resto.append({'competencia': comp, 'horas': comp.horas_estimadas})

    return induccion, resto


def _distribuir_balanceado(items, num_trimestres, rotacion=0):
    """
    Reparte `items` (lista de dicts {'competencia', 'horas'}) entre
    `num_trimestres` cubetas usando la estrategia "cubeta menos cargada":
    cada competencia se asigna al trimestre con menor suma de horas
    acumulada hasta ese momento. `rotacion` desplaza el orden de entrada
    (no el contenido) para balancear la carga entre fichas paralelas.
    """
    buckets = {i: [] for i in range(1, num_trimestres + 1)}
    if num_trimestres <= 0 or not items:
        return buckets

    n = len(items)
    rotacion = rotacion % n
    orden = items[rotacion:] + items[:rotacion]

    horas_por_bucket = [0] * num_trimestres
    for item in orden:
        idx = min(range(num_trimestres), key=lambda i: horas_por_bucket[i])
        buckets[idx + 1].append(item)
        horas_por_bucket[idx] += item['horas']

    return buckets


@transaction.atomic
def generar_plan_trimestral_ficha(ficha, rotacion=0):
    """
    Genera los PlanTrimestral + ItemPlan que falten para una ficha,
    distribuyendo el currículo de su versión entre sus trimestres.
    No pisa trimestres que ya tengan PlanTrimestral creado.
    Devuelve la lista de PlanTrimestral creados en esta llamada.
    """
    programa = ficha.version.programa
    trimestres_max = trimestres_correspondientes(programa, ficha.cadena_formacion)

    calendario = calendario_trimestres(
        ficha.fecha_inicio, programa, ficha.cadena_formacion,
    )
    fechas_por_trimestre = {c['trimestre']: c for c in calendario}

    induccion, resto = _curriculo_version(ficha.version)

    # MODIFICACIÓN: si la ficha ya tiene ItemPlan de una generación
    # parcial anterior (p.ej. solo se habían creado algunos trimestres),
    # esas competencias se excluyen del nuevo reparto para no asignarlas
    # dos veces en trimestres distintos de la misma ficha.
    competencias_ya_usadas = set(
        ItemPlan.objects.filter(plan__ficha=ficha).values_list('competencia_id', flat=True)
    )
    induccion = [i for i in induccion if i['competencia'].id not in competencias_ya_usadas]
    resto = [i for i in resto if i['competencia'].id not in competencias_ya_usadas]

    # El trimestre 1 recibe inducción aparte; el reparto balanceado del
    # resto se hace sobre TODOS los trimestres, incluido el 1 (la
    # inducción se suma encima, no le "quita" cupo a los demás).
    buckets = _distribuir_balanceado(resto, trimestres_max, rotacion=rotacion)

    trimestres_existentes = set(
        ficha.planes_trimestrales.values_list('trimestre', flat=True)
    )

    creados = []
    for numero in range(1, trimestres_max + 1):
        if numero in trimestres_existentes:
            continue

        fechas = fechas_por_trimestre.get(numero)
        plan = PlanTrimestral.objects.create(
            ficha=ficha,
            trimestre=numero,
            fecha_inicio=fechas['fecha_inicio'] if fechas else ficha.fecha_inicio,
            fecha_fin=fechas['fecha_fin'] if fechas else ficha.fecha_inicio,
        )

        orden = 1
        if numero == 1:
            # Regla fija: la inducción SIEMPRE va en el trimestre 1.
            for item in induccion:
                if not item['horas']:
                    continue
                ItemPlan.objects.create(
                    plan=plan,
                    competencia=item['competencia'],
                    horas_asignadas=item['horas'],
                    orden=orden,
                )
                orden += 1

        for item in buckets.get(numero, []):
            if not item['horas']:
                continue
            ItemPlan.objects.create(
                plan=plan,
                competencia=item['competencia'],
                horas_asignadas=item['horas'],
                orden=orden,
            )
            orden += 1

        creados.append(plan)

    return creados


@transaction.atomic
def balancear_fichas_programa(version):
    """
    Punto de entrada del requerimiento del módulo: distribuye
    automáticamente las competencias de `version` entre TODAS sus fichas
    activas, balanceando la carga académica tanto dentro de cada ficha
    (por trimestre) como entre fichas paralelas (por rotación).

    Devuelve un resumen por ficha: qué trimestres se generaron.
    """
    fichas = list(
        Ficha.objects.filter(
            version=version, estado=Ficha.Estado.ACTIVA,
        ).order_by('fecha_inicio', 'id')
    )

    _, resto = _curriculo_version(version)
    total_no_induccion = len(resto) or 1

    resumen = []
    for indice, ficha in enumerate(fichas):
        rotacion = indice % total_no_induccion
        planes = generar_plan_trimestral_ficha(ficha, rotacion=rotacion)
        resumen.append({
            'ficha_id': ficha.id,
            'ficha': ficha.codigo_ficha,
            'trimestres_generados': [p.trimestre for p in planes],
        })

    return resumen
