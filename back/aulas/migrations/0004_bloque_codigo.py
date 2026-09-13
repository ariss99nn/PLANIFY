from django.db import migrations, models


def derivar_codigo(nombre, usados):
    tokens = nombre.strip().split()
    candidato = (tokens[-1] if tokens else nombre).upper()[:5] or 'B'
    base = candidato
    sufijo = 1
    while candidato in usados:
        sufijo += 1
        candidato = f'{base[:4]}{sufijo}'[:5]
    return candidato


def backfill_codigo(apps, schema_editor):
    Bloque = apps.get_model('aulas', 'Bloque')
    usados = set()
    for bloque in Bloque.objects.all().order_by('id'):
        codigo = derivar_codigo(bloque.nombre, usados)
        usados.add(codigo)
        bloque.codigo = codigo
        bloque.save(update_fields=['codigo'])


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('aulas', '0003_alter_bloque_estado'),
    ]

    operations = [
        migrations.AddField(
            model_name='bloque',
            name='codigo',
            field=models.CharField(default='', max_length=5, blank=True),
            preserve_default=False,
        ),
        migrations.RunPython(backfill_codigo, noop),
        migrations.AlterField(
            model_name='bloque',
            name='codigo',
            field=models.CharField(
                max_length=5,
                unique=True,
                help_text='Código corto del bloque (ej. A, B, C), usado como prefijo '
                           'para generar el código de sus aulas (ej. C-1, C-2).',
            ),
        ),
    ]
