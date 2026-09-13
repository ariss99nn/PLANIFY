# core/management/commands/sincronizar_secuencias.py
"""
Corrige las secuencias (SERIAL) de TODAS las tablas del proyecto para que
coincidan con el máximo id realmente presente en cada una.

Por qué hace falta: cada `seed_data.sql` inserta filas con id EXPLÍCITO vía
SQL crudo (`python manage.py dbshell < seed_data.sql`), sin pasar por el
ORM de Django. Postgres nunca avisa a la secuencia de esos ids "manuales",
así que después de sembrar, la secuencia de cada tabla sigue apuntando a 1.
El primer INSERT real hecho después por Django (crear cualquier registro
desde la API) intenta usar id=1 y choca con la fila sembrada:

    IntegrityError: duplicate key value violates unique constraint

...que el manejador de excepciones global (core/exceptions.py) traduce al
mensaje genérico "El registro entra en conflicto con datos existentes"
que ve el usuario final — sin dar ninguna pista de que el problema real es
de secuencias, no de que el usuario haya repetido un dato.

Los `seed_data.sql` de cada app ya se corrigieron para dejar sus propias
secuencias sincronizadas al final del script (así que sembrar una base
NUEVA desde cero ya queda bien). Este comando es para arreglar una base
que YA fue sembrada antes de esa corrección, sin tener que borrar datos ni
volver a correr el seed (que fallaría: los INSERT con id fijo chocarían
con las filas que ya existen).

Reutiliza `connection.ops.sequence_reset_sql`, la misma API que usa
Django internamente después de `loaddata`, así que no depende de mantener
a mano una lista de tablas — cubre automáticamente cualquier modelo de
cualquier app instalada, incluidas las que se agreguen en el futuro.

Uso: python manage.py sincronizar_secuencias
"""
from django.apps import apps
from django.core.management.base import BaseCommand
from django.core.management.color import no_style
from django.db import connection


class Command(BaseCommand):
    help = (
        'Sincroniza las secuencias (SERIAL) de todas las tablas con el '
        'máximo id realmente presente. Ejecutar una vez si la base ya se '
        'sembró con seed_data.sql antes de que estos incluyeran su propio '
        'setval, o si por cualquier otra razón un INSERT con id explícito '
        'dejó una secuencia desincronizada.'
    )

    def handle(self, *args, **options):
        style = no_style()
        total_sentencias = 0

        with connection.cursor() as cursor:
            for app_config in apps.get_app_configs():
                modelos = list(app_config.get_models())
                if not modelos:
                    continue
                sentencias = connection.ops.sequence_reset_sql(style, modelos)
                for sql in sentencias:
                    cursor.execute(sql)
                    total_sentencias += 1

        self.stdout.write(self.style.SUCCESS(
            f'Secuencias sincronizadas: {total_sentencias} tabla(s) revisada(s).'
        ))
