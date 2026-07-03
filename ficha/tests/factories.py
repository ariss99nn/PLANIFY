# ficha/tests/factories.py
"""
Factories del módulo ficha.
Archivo creado desde cero — no existía en el proyecto.

Puntos críticos:
- jefe_grupo es FK a Docente, NO a User.
- cadena_formacion=False por defecto (safe para la mayoría de tests).
- trimestre debe ser <= programa.trimestres_totales (default=6), usar 1.
- estado es CharField: 'ACTIVA', 'INACTIVA', 'CERRADA'.
- FichaEstudiante.es_cadena debe coincidir con ficha.cadena_formacion.
"""
from datetime import date

from ficha.models.ficha_model import Ficha
from ficha.models.ficha_estudiante_model import FichaEstudiante
from programa.tests.factories import make_version


def make_ficha(
    version=None,
    codigo=None,
    jornada=Ficha.Jornada.MANANA,
    numero_estudiantes=28,
    etapa=Ficha.Etapa.LECTIVA,
    horas_semanales=40,
    trimestre=1,
    estado=Ficha.Estado.ACTIVA,
    cadena_formacion=False,
    jefe_grupo=None,
    fecha_inicio=None,
    **kwargs,
):
    """
    Crea una Ficha con valores mínimos válidos.

    jefe_grupo debe ser un objeto Docente, no un User.
    Para tests que no necesitan jefe_grupo, se deja en None (campo nullable).
    """
    if version is None:
        version = make_version()

    counter = Ficha.objects.count()
    codigo_final = codigo or f'FICHA-{counter:05d}'
    while Ficha.objects.filter(codigo_ficha=codigo_final).exists():
        counter += 1
        codigo_final = f'FICHA-{counter:05d}'

    return Ficha.objects.create(
        codigo_ficha=codigo_final,
        version=version,
        jornada=jornada,
        numero_estudiantes_estimado=numero_estudiantes,
        etapa=etapa,
        horas_semanales_objetivo=horas_semanales,
        trimestre=trimestre,
        estado=estado,
        cadena_formacion=cadena_formacion,
        jefe_grupo=jefe_grupo,
        fecha_inicio=fecha_inicio or date(2024, 1, 15),
        **kwargs,
    )


def make_ficha_estudiante(
    ficha=None,
    estudiante=None,
    activo=True,
    es_cadena=False,
    **kwargs,
):
    """
    Crea un FichaEstudiante.

    es_cadena DEBE coincidir con ficha.cadena_formacion — el modelo
    lo valida en clean(). Por defecto ambos son False (safe).

    Si activo=False hay que pasar también fecha_retiro y motivo_retiro.
    """
    if ficha is None:
        ficha = make_ficha(cadena_formacion=es_cadena)
    if estudiante is None:
        from users.tests.factories import make_estudiante
        counter = FichaEstudiante.objects.count()
        estudiante = make_estudiante(email=f'est_fe_{counter}@test.com')

    return FichaEstudiante.objects.create(
        ficha=ficha,
        estudiante=estudiante,
        activo=activo,
        es_cadena=es_cadena,
        **kwargs,
    )


def make_reasignacion(
    estudiante=None,
    ficha_origen=None,
    ficha_destino=None,
    realizado_por=None,
    motivo='Reasignación de prueba',
):
    """
    Crea una Reasignacion directamente (no via API).
    Necesita que el estudiante esté activo en ficha_origen.
    """
    from ficha.models.ficha_reasignacion_model import Reasignacion
    if estudiante is None:
        from users.tests.factories import make_estudiante
        estudiante = make_estudiante(email='reas_est@test.com')
    if ficha_origen is None:
        ficha_origen = make_ficha()
    if ficha_destino is None:
        ficha_destino = make_ficha()

    return Reasignacion.objects.create(
        estudiante=estudiante,
        ficha_origen=ficha_origen,
        ficha_destino=ficha_destino,
        realizado_por=realizado_por,
        motivo=motivo,
    )