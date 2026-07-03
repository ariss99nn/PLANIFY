# Generated manually — Módulo 7 (Programas)
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('programa', '0003_delete_docentemodulo'),
    ]

    operations = [
        migrations.AddField(
            model_name='programa',
            name='trimestres_productivos',
            field=models.PositiveIntegerField(
                blank=True,
                null=True,
                help_text=(
                    'Trimestres de etapa productiva (práctica/contrato de '
                    'aprendizaje). Si se deja vacío se usa el valor de '
                    'referencia SENA del nivel (ver PRESETS).'
                ),
            ),
        ),
    ]
