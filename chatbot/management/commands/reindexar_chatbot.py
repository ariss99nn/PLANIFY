"""
Reemplazo del CELERY_BEAT_SCHEDULE['reindexar-chatbot'].

Configurar en Render como Cron Job, horario sugerido: 0 2 * * * (2am)
Comando: python manage.py reindexar_chatbot

Nota: esta tarea reconstruye embeddings (CPU-bound). Si en tu plan de
Render el Cron Job tiene poca RAM/CPU, considera correrla con menor
frecuencia (ej. cada 2-3 días) en vez de diaria.
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Reindexa los documentos del chatbot CHRONOSIA en Chroma.'

    def handle(self, *args, **options):
        from chatbot.tasks.indexer_task import reindexar_datos_sistema

        resultado = reindexar_datos_sistema()
        self.stdout.write(self.style.SUCCESS(f'Reindexación completada: {resultado}.'))
