"""
Comando de un solo uso: vacía TODA la base de datos (flush) y siembra un
set de datos de demostración sustancial (~500 registros por módulo) para
probar cómo se comporta la aplicación con datos "reales" a volumen.

Alcance explícito (decidido junto al usuario antes de ejecutar esto):
  - Se siembran: Bloques, Aulas, Equipamientos, Programas (+ Versiones,
    Módulos, Asignaturas, Competencias, Resultados de Aprendizaje),
    Docentes, Fichas, Usuarios.
  - NO se siembra Planificación (PlanTrimestral/ItemPlan): no existe una
    señal automática que la genere: solo el servicio de balanceo manual
    (planificacion.services.distribucion_service), normalmente disparado
    desde la UI. Se deja vacía a propósito para que el usuario pruebe ese
    flujo real desde cero.
  - El admin final es el que crea `create_super_admin` (SUPERUSER_EMAIL /
    SUPERUSER_PASSWORD del .env), no un usuario ad-hoc de esta sesión.

Datos reales incorporados (no inventados):
  - 93 nombres de Programa reales (Tecnólogos/Técnicos/Cursos cortos).
  - 20 competencias reales con sus Resultados de Aprendizaje textuales
    (13 transversales + 7 principales de Análisis y Desarrollo de
    Software), extraídas verbatim de la tabla que pasó el usuario.
  - La columna "Juicio de Evaluación" (APROBADO/POR EVALUAR) de esa tabla
    NO se siembra: el modelo ResultadoAprendizaje no tiene ningún campo
    de estado/evaluación en el esquema actual (hueco de modelado ya
    detectado; requeriría una decisión de diseño aparte).

El resto de asignaturas/competencias/RAPs necesarios para llegar a un
volumen sustancial se generan con texto plantilla plausible en español
(estilo SENA), ya que no existe un dataset real para los ~85 programas
que no son de software.

Uso:
    python manage.py reset_and_seed_demo --yes
"""
import random
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from aulas.models.bloque_model import Bloque
from aulas.models.aula_model import Aula
from aulas.models.equipamiento_model import Equipamiento
from programa.models.programa_model import Programa
from programa.models.version_programa_model import VersionPrograma
from programa.models.modulo_model import Modulo
from competencia.models.asignatura_model import Asignatura
from competencia.models.competencia_model import Competencia
from competencia.models.resultado_aprendizaje_model import ResultadoAprendizaje
from docentes.models.docente_model import Docente
from ficha.models.ficha_model import Ficha
from ficha.models.ficha_estudiante_model import FichaEstudiante
from users.services.role_service import sync_user_group

User = get_user_model()

rng = random.Random(20260707)


# ─────────────────────────────────────────────────────────────────────────────
# Datos reales provistos por el usuario
# ─────────────────────────────────────────────────────────────────────────────

PROGRAMAS_TECNOLOGO = [
    "Análisis y Desarrollo de Software", "Gestión Administrativa",
    "Gestión del Talento Humano", "Gestión Agroempresarial",
    "Gestión de Empresas Agropecuarias", "Producción Ganadera",
    "Producción Agrícola", "Biotecnología Vegetal", "Biotecnología Industrial",
    "Control de Bioprocesos Industriales", "Producción de Especies Menores",
    "Gestión Ambiental", "Gestión de Recursos Naturales",
    "Producción Agroecológica", "Formulación de Proyectos",
    "Coordinación de Procesos Logísticos",
    "Gestión Contable y de Información Financiera", "Gestión de Mercados",
    "Gestión Documental", "Producción Multimedia",
    "Desarrollo Multimedia y Web", "Animación Digital",
]

PROGRAMAS_TECNICO = [
    "Conservación de la Biodiversidad y los Ecosistemas", "Cultivos Agrícolas",
    "Producción Agrícola", "Producción Pecuaria", "Producción Ganadera",
    "Agroindustria Alimentaria", "Agroindustria Láctea",
    "Procesamiento de Carnes", "Procesamiento de Frutas y Hortalizas",
    "Manejo Ambiental", "Sistemas Agroforestales", "Viveros Forestales",
    "Jardinería", "Cocina", "Panificación", "Pastelería",
    "Gestión Administrativa", "Asistencia Administrativa", "Recursos Humanos",
    "Contabilización de Operaciones Comerciales y Financieras", "Comercio",
    "Operaciones Logísticas", "Programación de Software",
    "Integración de Contenidos Digitales",
    "Marketing Digital para el Sistema Moda",
    "Elaboración de Productos Cárnicos", "Elaboración de Productos Lácteos",
    "Producción de Abonos Orgánicos",
]

PROGRAMAS_CURSO_CORTO = [
    "Agricultura de Precisión", "Agricultura Orgánica",
    "Buenas Prácticas Agrícolas (BPA)", "Buenas Prácticas Ganaderas (BPG)",
    "Inseminación Artificial Bovina", "Producción de Abonos Orgánicos",
    "Compostaje", "Lombricultura", "Manejo Integrado de Plagas",
    "Fertilización de Cultivos", "Hidroponía", "Cultivo de Hortalizas",
    "Producción de Aromáticas", "Producción de Hongos Comestibles",
    "Apicultura", "Piscicultura", "Manipulación de Alimentos",
    "BPM para la Industria Alimentaria", "Elaboración de Quesos",
    "Elaboración de Yogur", "Cárnicos Artesanales", "Excel Básico",
    "Excel Intermedio", "Excel Avanzado", "Herramientas Ofimáticas",
    "Contabilidad Básica", "Emprendimiento", "Servicio al Cliente",
    "Atención al Ciudadano", "Seguridad y Salud en el Trabajo",
    "Primeros Auxilios", "Gestión Ambiental", "Economía Circular",
    "Agricultura Sostenible", "Emprendimiento Rural", "Mercadeo Digital",
    "Inglés (diferentes niveles)", "Programación Básica", "Python",
    "Bases de Datos", "Desarrollo Web",
    "Inteligencia Artificial (cursos cortos)", "Ciberseguridad Básica",
]

# competencia -> [(codigo_rap_texto_original, descripcion), ...]
COMPETENCIAS_TRANSVERSALES = {
    "Aplicación de conocimientos de las ciencias naturales de acuerdo con situaciones del contexto productivo y social.": [
        "Identificar los principios y leyes de la física en la solución de problemas de acuerdo al contexto productivo.",
        "Solucionar problemas asociados con el sector productivo con base en los principios y leyes de la física.",
        "Verificar las transformaciones físicas de la materia utilizando herramientas tecnológicas.",
        "Proponer acciones de mejora en los procesos productivos de acuerdo con los principios y leyes de la física.",
    ],
    "Aplicar prácticas de protección ambiental, seguridad y salud en el trabajo de acuerdo con las políticas organizacionales y la normatividad vigente.": [
        "Analizar las estrategias para la prevención y control de los impactos ambientales y de los accidentes y enfermedades laborales (ATEL) de acuerdo con las políticas organizacionales y el entorno social.",
        "Implementar estrategias para el control de los impactos ambientales y de los accidentes y enfermedades de acuerdo con los planes y programas establecidos por la organización.",
        "Realizar seguimiento y acompañamiento al desarrollo de los planes y programas ambientales y SST, según el área de desempeño.",
        "Proponer acciones de mejora para el manejo ambiental y el control de la SST, de acuerdo con estrategias de trabajo, colaborativo, cooperativo y coordinado en el contexto productivo y social.",
    ],
    "Desarrollar procesos de comunicación eficaces y efectivos, teniendo en cuenta situaciones de orden social, personal y productivo.": [
        "Analizar los componentes de la comunicación según sus características, intencionalidad y contexto.",
        "Argumentar en forma oral y escrita atendiendo las exigencias y particularidades de las diversas situaciones comunicativas mediante los distintos sistemas de representación.",
        "Relacionar los procesos comunicativos teniendo en cuenta criterios de lógica y racionalidad.",
        "Establecer procesos de enriquecimiento lexical y acciones de mejoramiento en el desarrollo de procesos comunicativos según requerimientos del contexto.",
    ],
    "Ejercer derechos fundamentales del trabajo en el marco de la constitución política y los convenios internacionales.": [
        "Reconocer el trabajo como factor de movilidad social y transformación vital con referencia a la fenomenología y a los derechos fundamentales en el trabajo.",
        "Valorar la importancia de la ciudadanía laboral con base en el estudio de los derechos humanos y fundamentales en el trabajo.",
        "Practicar los derechos fundamentales en el trabajo de acuerdo con la Constitución Política y los Convenios Internacionales.",
        "Participar en acciones solidarias teniendo en cuenta el ejercicio de los derechos humanos, de los pueblos y de la naturaleza.",
    ],
    "Enrique Low Murtra - Interactuar en el contexto productivo y social de acuerdo con principios éticos para la construcción de una cultura de paz.": [
        "Promover mi dignidad y la del otro a partir de los principios y valores éticos como aporte en la instauración de una cultura de paz.",
        "Establecer relaciones de crecimiento personal y comunitario a partir del bien común como aporte para el desarrollo social.",
        "Promover el uso racional de los recursos naturales a partir de criterios de sostenibilidad y sustentabilidad ética y normativa vigente.",
        "Contribuir con el fortalecimiento de la cultura de paz a partir de la dignidad humana y las estrategias para la transformación de conflictos.",
    ],
    "Generar hábitos saludables de vida mediante la aplicación de programas de actividad física en los contextos productivos y sociales.": [
        "Desarrollar habilidades psicomotrices en el contexto productivo y social.",
        "Practicar hábitos saludables mediante la aplicación de fundamentos de nutrición e higiene.",
        "Ejecutar actividades de acondicionamiento físico orientadas hacia el mejoramiento de la condición física en los contextos productivo y social.",
        "Implementar un plan de ergonomía y pausas activas según las características de la función productiva.",
    ],
    "Gestionar procesos propios de la cultura emprendedora y empresarial de acuerdo con el perfil personal y los requerimientos de los contextos productivo y social.": [
        "Integrar elementos de la cultura emprendedora teniendo en cuenta el perfil personal y el contexto de desarrollo social.",
        "Caracterizar la idea de negocio teniendo en cuenta las oportunidades y necesidades del sector productivo y social.",
        "Estructurar el plan de negocio de acuerdo con las características empresariales y tendencias de mercado.",
        "Valorar la propuesta de negocio conforme con su estructura y necesidades del sector productivo y social.",
    ],
    "Interactuar en lengua inglesa de forma oral y escrita dentro de contextos sociales y laborales según los criterios establecidos por el marco común europeo de referencia para las lenguas.": [
        "Comprender información sobre situaciones cotidianas y laborales actuales y futuras a través de interacciones sociales de forma oral y escrita.",
        "Intercambiar opiniones sobre situaciones cotidianas y laborales actuales, pasadas y futuras en contextos sociales orales y escritos.",
        "Discutir sobre posibles soluciones a problemas dentro de un rango variado de contextos sociales y laborales.",
        "Implementar acciones de mejora relacionadas con el uso de expresiones, estructuras y desempeño según los resultados de aprendizaje formulados para el programa.",
        "Presentar un proceso para la realización de una actividad en su quehacer laboral de acuerdo con los procedimientos establecidos desde su programa de formación.",
        "Explicar las funciones de su ocupación laboral usando expresiones de acuerdo al nivel requerido por el programa de formación.",
    ],
    "Orientar investigación formativa según referentes técnicos.": [
        "Analizar el contexto productivo según sus características y necesidades.",
        "Estructurar el proyecto de acuerdo a criterios de la investigación.",
        "Argumentar aspectos teóricos del proyecto según referentes nacionales e internacionales.",
        "Proponer soluciones a las necesidades del contexto según resultados de la investigación.",
    ],
    "Razonar cuantitativamente frente a situaciones susceptibles de ser abordadas de manera matemática en contextos laborales, sociales y personales.": [
        "Identificar modelos matemáticos de acuerdo con los requerimientos del problema planteado en contextos sociales y productivo.",
        "Plantear problemas matemáticos a partir de situaciones generadas en el contexto social y productivo.",
        "Resolver problemas matemáticos a partir de situaciones generadas en el contexto social y productivo.",
        "Proponer acciones de mejora frente a los resultados de los procedimientos matemáticos de acuerdo con el problema planteado.",
    ],
    "Resultado de Aprendizaje de la Inducción.": [
        "Identificar la dinámica organizacional del SENA y el rol de la formación profesional integral de acuerdo con su proyecto de vida y el desarrollo profesional.",
    ],
    "Resultados de aprendizaje etapa práctica.": [
        "Aplicar en la resolución de problemas reales del sector productivo, los conocimientos, habilidades y destrezas pertinentes a las competencias del programa de formación asumiendo estrategias y metodologías de autogestión.",
    ],
    "Utilizar herramientas informáticas de acuerdo con las necesidades de manejo de información.": [
        "Alistar herramientas de tecnologías de la información y la comunicación (TIC), de acuerdo con las necesidades de procesamiento de información y comunicación.",
        "Aplicar funcionalidades de herramientas y servicios TIC, de acuerdo con manuales de uso, procedimientos establecidos y buenas prácticas.",
        "Evaluar los resultados, de acuerdo con los requerimientos.",
        "Optimizar los resultados, de acuerdo con la verificación.",
    ],
}

# competencia (nombre de asignatura ADSI) -> RAPs reales
COMPETENCIAS_ADSI = {
    "Controlar la calidad del servicio de software de acuerdo con los estándares técnicos": [
        "Incorporar actividades de aseguramiento de la calidad del software de acuerdo con estándares de la industria.",
        "Verificar la calidad del software de acuerdo con las prácticas asociadas en los procesos de desarrollo.",
        "Realizar actividades de mejora de la calidad del software a partir de los resultados de la verificación.",
    ],
    "Desarrollar la solución de software de acuerdo con el diseño y metodologías de desarrollo": [
        "Planear actividades de construcción del software de acuerdo con el diseño establecido.",
        "Construir la base de datos para el software a partir del modelo de datos.",
        "Crear componentes front-end del software de acuerdo con el diseño.",
        "Codificar el software de acuerdo con el diseño establecido.",
        "Realizar pruebas al software para verificar su funcionalidad.",
    ],
    "Diseñar la solución de software de acuerdo con procedimientos y requisitos técnicos": [
        "Elaborar los artefactos de diseño del software siguiendo las prácticas de la metodología seleccionada.",
        "Estructurar el modelo de datos del software de acuerdo con las especificaciones del análisis.",
        "Determinar las características técnicas de la interfaz gráfica del software adoptando estándares.",
        "Verificar los entregables de la fase de diseño del software de acuerdo con lo establecido en el informe de análisis.",
    ],
    "Establecer requisitos de la solución de software de acuerdo con estándares y procedimiento técnico": [
        "Caracterizar los procesos de la organización de acuerdo con el software a construir.",
        "Recolectar información del software a construir de acuerdo con las necesidades del cliente.",
        "Establecer los requisitos del software de acuerdo con la información recolectada.",
        "Validar el informe de requisitos de acuerdo con las necesidades del cliente.",
    ],
    "Estructurar propuesta técnica de servicio de tecnología de la información según requisitos técnicos y normativa": [
        "Definir especificaciones técnicas del software de acuerdo con las características del software a construir.",
        "Elaborar propuesta técnica del software de acuerdo con las especificaciones técnicas definidas.",
        "Validar las condiciones de la propuesta técnica del software de acuerdo con los intereses de las partes.",
    ],
    "Evaluar requisitos de la solución de software de acuerdo con metodologías de análisis y estándares": [
        "Planear actividades de análisis de acuerdo con la metodología seleccionada.",
        "Modelar las funciones del software de acuerdo con el informe de requisitos.",
        "Desarrollar procesos lógicos a través de la implementación de algoritmos.",
        "Verificar los modelos realizados en la fase de análisis de acuerdo con lo establecido en el informe de requisitos.",
    ],
    "Implementar la solución de software de acuerdo con los requisitos de operación y modelos de referencia": [
        "Planear actividades de implantación del software de acuerdo con las condiciones del sistema.",
        "Desplegar el software de acuerdo con la arquitectura y las políticas establecidas.",
        "Documentar el proceso de implantación de software siguiendo estándares de calidad.",
        "Implantar el software de acuerdo con los niveles de servicio establecidos con el cliente.",
    ],
}

VERBOS_RAP = [
    "Identificar", "Aplicar", "Analizar", "Ejecutar", "Verificar",
    "Elaborar", "Evaluar", "Implementar", "Diseñar", "Gestionar",
    "Clasificar", "Organizar", "Documentar", "Controlar", "Optimizar",
]

ESPECIALIDADES_DOCENTE = [
    "Desarrollo de Software", "Bases de Datos", "Redes y Telecomunicaciones",
    "Contabilidad y Finanzas", "Producción Agropecuaria", "Gestión Ambiental",
    "Cocina y Gastronomía", "Logística y Operaciones", "Talento Humano",
    "Inglés", "Matemáticas", "Ética y Ciudadanía", "Emprendimiento",
    "Agroindustria", "Sistemas de Información", "Diseño Multimedia",
    "Seguridad y Salud en el Trabajo", "Mercadeo", "Comercio Internacional",
    "Biotecnología",
]

BLOQUE_TEMAS = [
    "Bloque de Sistemas", "Bloque de Agroindustria",
    "Bloque de Cocina y Gastronomía", "Bloque Administrativo",
    "Bloque de Idiomas", "Bloque de Laboratorios", "Bloque de Bienestar",
    "Bloque Ambiental", "Bloque Pecuario", "Bloque Agrícola",
]

TIPOS_EQUIPAMIENTO = [
    "Video Beam", "Computador de Escritorio", "Portátil", "Tablero Acrílico",
    "Aire Acondicionado", "Impresora", "Router", "Switch de Red",
    "Cámara de Seguridad", "Extintor", "Silla Ergonómica", "Mesa de Trabajo",
    "Microscopio", "Balanza de Precisión", "Kit de Herramientas",
    "Horno Industrial", "Estufa Industrial", "Nevera Industrial",
    "Proyector Multimedia", "Parlante", "Micrófono", "Tablero Inteligente",
    "Escritorio", "Archivador", "Ventilador Industrial", "Regulador de Voltaje",
    "Cafetera Industrial", "Kit de Primeros Auxilios", "Sensor Ambiental",
    "Estación de Carga",
]

NOMBRES = [
    "Juan", "Camila", "Andrés", "Valentina", "Santiago", "Mariana", "Carlos",
    "Laura", "Diego", "Daniela", "Sebastián", "Paula", "Julián", "Natalia",
    "Felipe", "Alejandra", "Nicolás", "Carolina", "David", "Juliana",
    "Miguel", "Sofía", "Jorge", "Isabella", "Mateo", "Gabriela", "Samuel",
    "Valeria", "Óscar", "Manuela", "Ricardo", "Luisa", "Fernando", "Catalina",
    "Emilio", "Antonia", "Tomás", "Renata", "Simón", "Ximena",
]
APELLIDOS = [
    "García", "Rodríguez", "Martínez", "López", "Gómez", "Pérez", "Sánchez",
    "Ramírez", "Torres", "Flores", "Rivera", "Gonzalez", "Díaz", "Vargas",
    "Castro", "Ortiz", "Rojas", "Moreno", "Muñoz", "Suárez", "Herrera",
    "Jiménez", "Álvarez", "Romero", "Mendoza", "Silva", "Cárdenas",
    "Guerrero", "Medina", "Aguilar",
]
CIUDADES = [
    "Bogotá", "Medellín", "Cali", "Barranquilla", "Bucaramanga", "Pereira",
    "Popayán", "Neiva", "Ibagué", "Villavicencio", "Cartagena", "Manizales",
]

DEMO_PASSWORD = "Demo1234!"


def _slug(nombre, apellido, n):
    base = slugify(f"{nombre}.{apellido}").replace("-", ".")
    return f"{base}{n}"


def _telefono():
    return f"3{rng.randint(0, 9)}{rng.randint(0, 9)}{rng.randint(1000000, 9999999)}"


def _direccion():
    return (
        f"Calle {rng.randint(1, 150)} # {rng.randint(1, 99)}-{rng.randint(1, 99)}, "
        f"{rng.choice(CIUDADES)}"
    )


def _fecha_pasada(dias_min, dias_max):
    return date.today() - timedelta(days=rng.randint(dias_min, dias_max))


class Command(BaseCommand):
    help = "Vacía la base de datos y siembra ~500 registros por módulo (demo)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--yes", action="store_true",
            help="Confirma la ejecución (obligatorio, es destructivo).",
        )

    def handle(self, *args, **options):
        if not options["yes"]:
            self.stderr.write(self.style.ERROR(
                "Este comando BORRA TODA LA BASE DE DATOS. "
                "Vuelve a ejecutar con --yes para confirmar."
            ))
            return

        self.stdout.write(self.style.WARNING("1/9 Vaciando base de datos (flush)..."))
        call_command("flush", interactive=False)

        self.stdout.write(self.style.WARNING("2/9 Recreando superusuario por defecto..."))
        call_command("create_super_admin")

        with transaction.atomic():
            self.stdout.write(self.style.WARNING("3/9 Sembrando Bloques..."))
            bloques = self._crear_bloques()

            self.stdout.write(self.style.WARNING("4/9 Sembrando Aulas..."))
            aulas = self._crear_aulas(bloques)

            self.stdout.write(self.style.WARNING("5/9 Sembrando Equipamiento..."))
            self._crear_equipamiento(aulas)

            self.stdout.write(self.style.WARNING("6/9 Sembrando Programas/Versiones/Módulos/Asignaturas/Competencias/RAP..."))
            versiones, asignaturas_por_programa = self._crear_programas()

            self.stdout.write(self.style.WARNING("7/9 Sembrando Docentes..."))
            docentes = self._crear_docentes()

            self.stdout.write(self.style.WARNING("8/9 Sembrando Fichas..."))
            fichas = self._crear_fichas(versiones, docentes)

            self.stdout.write(self.style.WARNING("9/9 Sembrando Usuarios (mayoría estudiantes) y matriculando en fichas..."))
            self._crear_usuarios_y_matriculas(fichas)

        self._reporte_final()

    # ── 1. Bloques ───────────────────────────────────────────────────────────
    def _crear_bloques(self):
        bloques = []
        objetivo = 50
        i = 0
        while len(bloques) < objetivo:
            tema = BLOQUE_TEMAS[i % len(BLOQUE_TEMAS)]
            numero = i // len(BLOQUE_TEMAS) + 1
            nombre = tema if numero == 1 else f"{tema} {numero}"
            codigo = Bloque.generar_codigo(nombre)
            b = Bloque(
                nombre=nombre,
                codigo=codigo,
                pisos=rng.randint(2, 6),
                capacidad_maxima=rng.randint(80, 400),
                estado=rng.choices(
                    [Bloque.Estado.ACTIVO, Bloque.Estado.MANTENIMIENTO],
                    weights=[9, 1],
                )[0],
                descripcion=f"{nombre}, sede principal.",
            )
            b.save()
            bloques.append(b)
            i += 1
        return bloques

    # ── 2. Aulas ─────────────────────────────────────────────────────────────
    def _crear_aulas(self, bloques):
        aulas = []
        objetivo = 500
        contadores = {b.pk: 0 for b in bloques}
        i = 0
        while len(aulas) < objetivo:
            bloque = bloques[i % len(bloques)]
            contadores[bloque.pk] += 1
            codigo_aula = f"{bloque.codigo}-{contadores[bloque.pk]}"
            a = Aula(
                codigo_aula=codigo_aula,
                capacidad=rng.randint(15, 40),
                tipo_aula=rng.choice([c[0] for c in Aula.TipoAula.choices]),
                estado=rng.choices(
                    [Aula.Estado.ACTIVA, Aula.Estado.MANTENIMIENTO],
                    weights=[9, 1],
                )[0],
                bloque=bloque,
                piso=rng.randint(1, bloque.pisos),
                descripcion="",
            )
            a.save()
            aulas.append(a)
            i += 1
        return aulas

    # ── 3. Equipamiento ──────────────────────────────────────────────────────
    def _crear_equipamiento(self, aulas):
        equipos = []
        objetivo = 500
        for n in range(1, objetivo + 1):
            tipo = TIPOS_EQUIPAMIENTO[n % len(TIPOS_EQUIPAMIENTO)]
            e = Equipamiento(
                nombre=f"{tipo} #{n:04d}",
                descripcion=f"{tipo} de inventario institucional.",
                cantidad=rng.randint(1, 10),
                numero_serie=f"SN-{n:06d}",
                fecha_adquisicion=_fecha_pasada(30, 365 * 5),
                estado=rng.choices(
                    [Equipamiento.Estado.FUNCIONAL, Equipamiento.Estado.DANADO,
                     Equipamiento.Estado.MANTENIMIENTO],
                    weights=[8, 1, 1],
                )[0],
            )
            e.save()
            equipos.append(e)

        # Asigna 2-6 equipos aleatorios a cada aula (relación M2M).
        for aula in aulas:
            seleccion = rng.sample(equipos, k=rng.randint(2, 6))
            aula.equipamiento.set(seleccion)

    # ── 4. Programas + jerarquía completa de currículo ──────────────────────
    def _crear_programas(self):
        counters = {"comp": 0, "rap": 0, "asig_global": 0}

        def sig_codigo_comp():
            counters["comp"] += 1
            return f"COMP-{counters['comp']:04d}"

        def sig_codigo_rap():
            counters["rap"] += 1
            return f"RAP-{counters['rap']:05d}"

        # -- Competencias transversales (una sola vez, compartidas por el centro) --
        for idx, (nombre, raps) in enumerate(COMPETENCIAS_TRANSVERSALES.items()):
            es_induccion = nombre.startswith("Resultado de Aprendizaje de la Inducción")
            comp = Competencia(
                asignatura=None,
                tipo=Competencia.TipoCompetencia.TRANSVERSAL,
                es_induccion=es_induccion,
                induccion_activa=True,
                codigo=sig_codigo_comp(),
                nombre=nombre[:200],
                descripcion=nombre,
                horas_trimestre_transversal=rng.randint(8, 40),
            )
            comp.save()
            for rap_texto in raps:
                ResultadoAprendizaje(
                    competencia=comp,
                    codigo=sig_codigo_rap(),
                    descripcion=rap_texto,
                    criterios_evaluacion="",
                ).save()

        def crear_competencia_principal(asignatura, nombre, raps):
            comp = Competencia(
                asignatura=asignatura,
                tipo=Competencia.TipoCompetencia.PRINCIPAL,
                codigo=sig_codigo_comp(),
                nombre=nombre[:200],
                descripcion=nombre,
            )
            comp.save()
            for rap_texto in raps:
                ResultadoAprendizaje(
                    competencia=comp,
                    codigo=sig_codigo_rap(),
                    descripcion=rap_texto,
                    criterios_evaluacion="",
                ).save()
            return comp

        def crear_asignatura_sintetica(modulo, orden, nombre_base):
            asig = Asignatura(
                modulo=modulo,
                nombre=nombre_base[:150],
                descripcion="",
                tipo=Asignatura.Tipo.TEORICO_PRACTICA,
                horas_lectivas=rng.randint(20, 80),
                horas_practicas=rng.randint(10, 40),
                orden=orden,
            )
            asig.save()
            counters["asig_global"] += 1
            verbo = VERBOS_RAP[counters["asig_global"] % len(VERBOS_RAP)]
            raps = [
                f"{verbo} los procesos de {nombre_base.lower()} de acuerdo con "
                f"los estándares técnicos y las buenas prácticas del sector.",
                f"Verificar los resultados de {nombre_base.lower()} de acuerdo "
                f"con los criterios de calidad establecidos.",
            ]
            if rng.random() < 0.5:
                raps.append(
                    f"Proponer acciones de mejora sobre {nombre_base.lower()} "
                    f"según el contexto productivo."
                )
            crear_competencia_principal(asig, f"{verbo} {nombre_base.lower()}", raps)
            return asig

        def preset_horas(nivel):
            return Programa.PRESETS[nivel]

        def crear_programa(nombre, nivel, n_modulos, n_asignaturas_por_modulo):
            preset = preset_horas(nivel)
            if nivel == Programa.Nivel.CURSO_CORTO:
                horas_lectivas = preset["horas_lectivas_sugerida"]
                horas_practicas = 0
            else:
                horas_lectivas = preset["horas_lectivas"]
                horas_practicas = preset["horas_practicas"]

            programa = Programa(
                nombre=nombre,
                descripcion=f"Programa de formación {nombre}.",
                nivel=nivel,
                horas_lectivas=horas_lectivas,
                horas_practicas=horas_practicas,
                estado=Programa.Estado.ACTIVO,
                trimestres_totales=preset["trimestres_totales"],
                tipo_formacion=Programa.TipoFormacion.POR_OFERTA,
                trimestres_productivos=preset.get("trimestres_productivos"),
            )
            programa.save()

            version = VersionPrograma(
                programa=programa,
                numero=1,
                descripcion="Versión inicial.",
                vigente=True,
                fecha_inicio=_fecha_pasada(365, 365 * 3),
            )
            version.save()

            for m in range(1, n_modulos + 1):
                modulo = Modulo(
                    version=version,
                    nombre=f"Módulo {m}: Fundamentación en {nombre}",
                    descripcion="",
                    orden=m,
                    horas_lectivas=rng.randint(60, 200),
                    horas_practicas=rng.randint(20, 100),
                    estado=Modulo.Estado.ACTIVO,
                )
                modulo.save()
                for a in range(1, n_asignaturas_por_modulo + 1):
                    crear_asignatura_sintetica(
                        modulo, a, f"{nombre} - Componente {m}.{a}"
                    )

            return programa, version

        versiones = []

        for nombre in PROGRAMAS_TECNOLOGO:
            programa, version = crear_programa(
                nombre, Programa.Nivel.TECNOLOGIA,
                n_modulos=6, n_asignaturas_por_modulo=2,
            )
            versiones.append(version)

            if nombre == "Análisis y Desarrollo de Software":
                # Módulo dedicado con las asignaturas/competencias reales de ADSI.
                modulo_adsi = Modulo(
                    version=version,
                    nombre="Módulo 7: Desarrollo de Software (competencias core)",
                    descripcion="",
                    orden=7,
                    horas_lectivas=180,
                    horas_practicas=90,
                    estado=Modulo.Estado.ACTIVO,
                )
                modulo_adsi.save()
                for orden, (nombre_comp, raps) in enumerate(COMPETENCIAS_ADSI.items(), start=1):
                    asig = Asignatura(
                        modulo=modulo_adsi,
                        nombre=nombre_comp[:150],
                        descripcion="",
                        tipo=Asignatura.Tipo.TEORICO_PRACTICA,
                        horas_lectivas=rng.randint(40, 100),
                        horas_practicas=rng.randint(20, 60),
                        orden=orden,
                    )
                    asig.save()
                    crear_competencia_principal(asig, nombre_comp, raps)

        for nombre in PROGRAMAS_TECNICO:
            programa, version = crear_programa(
                nombre, Programa.Nivel.TECNICO,
                n_modulos=3, n_asignaturas_por_modulo=2,
            )
            versiones.append(version)

        for nombre in PROGRAMAS_CURSO_CORTO:
            programa, version = crear_programa(
                nombre, Programa.Nivel.CURSO_CORTO,
                n_modulos=1, n_asignaturas_por_modulo=1,
            )
            versiones.append(version)

        return versiones, None

    # ── 5. Docentes ──────────────────────────────────────────────────────────
    def _crear_docentes(self):
        docentes = []
        objetivo = 500
        for n in range(1, objetivo + 1):
            nombre = rng.choice(NOMBRES)
            apellido = rng.choice(APELLIDOS)
            email = f"{_slug(nombre, apellido, n)}@planify.edu.co"
            user = User(
                nombre=nombre,
                apellido=apellido,
                email=email,
                telefono=_telefono(),
                direccion=_direccion(),
                rol=User.Rol.DOCENTE,
                is_active=True,
                email_verificado=True,
            )
            user.set_password(DEMO_PASSWORD)
            user.save()
            sync_user_group(user)

            docente = Docente(
                user=user,
                especialidad=rng.choice(ESPECIALIDADES_DOCENTE),
                horas_max_semanales=40,
                permite_horas_extra=False,
                horas_extra_autorizadas=0,
                estado=True,
            )
            docente.save()
            docentes.append(docente)
        return docentes

    # ── 6. Fichas ────────────────────────────────────────────────────────────
    def _crear_fichas(self, versiones, docentes):
        fichas = []
        objetivo = 500
        codigos_usados = set()

        def codigo_ficha_unico():
            while True:
                c = str(rng.randint(1000000, 9999999))
                if c not in codigos_usados:
                    codigos_usados.add(c)
                    return c

        jornadas = [c[0] for c in Ficha.Jornada.choices]
        docentes_activos = [d for d in docentes if d.estado]

        for _ in range(objetivo):
            version = rng.choice(versiones)
            programa = version.programa
            trimestre = rng.randint(1, max(1, programa.trimestres_totales))
            estado = rng.choices(
                [Ficha.Estado.ACTIVA, Ficha.Estado.INACTIVA, Ficha.Estado.CERRADA],
                weights=[7, 1.5, 1.5],
            )[0]
            jefe_grupo = rng.choice(docentes_activos) if rng.random() < 0.7 else None

            ficha = Ficha(
                codigo_ficha=codigo_ficha_unico(),
                version=version,
                jornada=rng.choice(jornadas),
                numero_estudiantes_estimado=rng.randint(20, 35),
                etapa=Ficha.Etapa.LECTIVA,
                horas_semanales_objetivo=rng.randint(30, 40),
                trimestre=trimestre,
                estado=estado,
                cadena_formacion=False,
                jefe_grupo=jefe_grupo,
                fecha_inicio=_fecha_pasada(30, 365 * 2),
            )
            ficha.save()
            fichas.append(ficha)
        return fichas

    # ── 7. Usuarios (mayoría estudiantes) + matrícula en fichas activas ─────
    def _crear_usuarios_y_matriculas(self, fichas):
        objetivo = 500
        distrib = (
            [User.Rol.ESTUDIANTE] * 440
            + [User.Rol.COORDINADOR] * 30
            + [User.Rol.ADMINISTRATIVO] * 30
        )
        rng.shuffle(distrib)

        estudiantes_creados = []
        for n in range(1, objetivo + 1):
            rol = distrib[n - 1]
            nombre = rng.choice(NOMBRES)
            apellido = rng.choice(APELLIDOS)
            email = f"{_slug(nombre, apellido, n)}.u@planify.edu.co"
            user = User(
                nombre=nombre,
                apellido=apellido,
                email=email,
                telefono=_telefono(),
                direccion=_direccion(),
                rol=rol,
                is_active=True,
                email_verificado=True,
            )
            user.set_password(DEMO_PASSWORD)
            user.save()
            sync_user_group(user)
            if rol == User.Rol.ESTUDIANTE:
                estudiantes_creados.append(user)

        fichas_activas = [f for f in fichas if f.estado == Ficha.Estado.ACTIVA]
        if not fichas_activas:
            return

        for estudiante in estudiantes_creados:
            ficha = rng.choice(fichas_activas)
            FichaEstudiante(
                ficha=ficha,
                estudiante=estudiante,
                activo=True,
                es_cadena=False,
            ).save()

    # ── Reporte final ────────────────────────────────────────────────────────
    def _reporte_final(self):
        self.stdout.write(self.style.SUCCESS("\n=== Siembra completada ==="))
        conteos = [
            ("Bloques", Bloque.objects.count()),
            ("Aulas", Aula.objects.count()),
            ("Equipamiento", Equipamiento.objects.count()),
            ("Programas", Programa.objects.count()),
            ("Versiones de programa", VersionPrograma.objects.count()),
            ("Módulos", Modulo.objects.count()),
            ("Asignaturas", Asignatura.objects.count()),
            ("Competencias", Competencia.objects.count()),
            ("Resultados de aprendizaje", ResultadoAprendizaje.objects.count()),
            ("Docentes", Docente.objects.count()),
            ("Fichas", Ficha.objects.count()),
            ("Usuarios (total)", User.objects.count()),
            ("  - Estudiantes", User.objects.filter(rol=User.Rol.ESTUDIANTE).count()),
            ("  - Docentes", User.objects.filter(rol=User.Rol.DOCENTE).count()),
            ("  - Coordinadores", User.objects.filter(rol=User.Rol.COORDINADOR).count()),
            ("  - Administrativos", User.objects.filter(rol=User.Rol.ADMINISTRATIVO).count()),
            ("Estudiantes matriculados en fichas", FichaEstudiante.objects.count()),
        ]
        for etiqueta, valor in conteos:
            self.stdout.write(f"  {etiqueta}: {valor}")
