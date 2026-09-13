# reportes/services/ia_narrativa.py
"""
Generación de análisis estadístico profesional con IA para reportes.

Reutiliza el mismo proveedor LLM que ya está configurado para el chatbot
CHRONOSIA (Groq / llama-3.1-8b-instant vía langchain-groq), para no
introducir una segunda dependencia ni una segunda API key en el proyecto.

Este servicio NO hace RAG ni maneja historial de conversación: recibe un
resumen de datos YA CALCULADOS (números reales extraídos de la BD) y le
pide al modelo que los redacte como un análisis estadístico profesional,
sin inventar cifras nuevas.
"""
import logging

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """Eres un analista de datos senior especializado en gestión académica \
institucional (SENA). Tu tarea es redactar un análisis estadístico profesional en \
español, a partir de datos que ya fueron calculados y te son entregados como contexto.

REGLAS ESTRICTAS:
- NUNCA inventes cifras, porcentajes ni tendencias que no estén en los datos entregados.
- Usa EXCLUSIVAMENTE los números que se te proporcionan; si necesitas citar una cifra, \
cópiala tal cual del contexto.
- Si un dato no está disponible o es insuficiente (ej. solo hay un snapshot y no se \
puede calcular tendencia), dilo explícitamente en vez de asumir algo.
- Tono profesional, directo, orientado a la toma de decisiones institucionales.
- Estructura la respuesta en las siguientes secciones, usando esos títulos exactos \
en mayúsculas y sin markdown (el resultado se incrusta en un PDF con formato propio):

RESUMEN EJECUTIVO
ANÁLISIS POR ÁREA
TENDENCIAS IDENTIFICADAS
RECOMENDACIONES

- Cada sección debe tener 2 a 5 párrafos cortos (o viñetas simples con guion "-").
- No repitas el título del reporte ni agregues encabezados adicionales.
- No uses **negritas** ni otros símbolos markdown; texto plano."""


def _get_llm():
    from langchain_groq import ChatGroq
    from django.conf import settings
    import os

    api_key = getattr(settings, 'GROQ_API_KEY', None) or os.getenv('GROQ_API_KEY')
    if not api_key:
        raise RuntimeError(
            'GROQ_API_KEY no está configurada. Define la variable de entorno '
            'GROQ_API_KEY (o settings.GROQ_API_KEY) para generar análisis con IA.'
        )
    return ChatGroq(
        model='llama-3.1-8b-instant',
        api_key=api_key,
        temperature=0.3,  # bajo — queremos redacción fiel a los datos, no creatividad
    )


def generar_analisis_estadistico(resumen_datos: str, titulo_reporte: str = 'Analítica') -> str:
    """
    Genera un análisis estadístico profesional en español a partir de un
    resumen de datos ya calculados (string plano con las cifras reales).

    Si el LLM falla (sin API key, rate limit, error de red, etc.) NO se
    interrumpe la generación del reporte: se retorna un texto de aviso y
    el PDF/Excel se generan igual con los datos y gráficas reales.
    """
    prompt = f"""Genera el análisis estadístico para el reporte "{titulo_reporte}" \
con base en los siguientes datos reales extraídos del sistema:

══════════════════════════════
DATOS
══════════════════════════════
{resumen_datos}

Redacta el análisis siguiendo exactamente la estructura indicada en tus instrucciones."""

    try:
        llm = _get_llm()
        response = llm.invoke([
            ('system', _SYSTEM_PROMPT),
            ('human', prompt),
        ])
        texto = (response.content or '').strip()
        if not texto:
            raise ValueError('Respuesta vacía del modelo.')
        return texto
    except Exception as exc:
        logger.warning('No se pudo generar el análisis con IA: %s', exc)
        return (
            'RESUMEN EJECUTIVO\n'
            'No fue posible generar el análisis automático con IA en este momento '
            f'({exc}). A continuación se presentan los datos y gráficas calculados '
            'directamente desde la base de datos; el análisis narrativo puede '
            'regenerarse solicitando el reporte nuevamente.'
        )