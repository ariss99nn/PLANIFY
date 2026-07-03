# Generated manually — Módulo 7 (Programas)
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('ficha', '0004_rename_ficha_estud_activo_bfab01_idx_ficha_estud_activo_a30e4a_idx_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='ficha',
            name='fecha_paso_etapa_productiva',
            field=models.DateField(blank=True, null=True),
        ),
    ]
