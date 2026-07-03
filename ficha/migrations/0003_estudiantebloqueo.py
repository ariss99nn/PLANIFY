# ficha/migrations/0003_estudiantebloqueo.py
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('ficha', '0002_alter_ficha_estado_alter_ficha_jefe_grupo'),
    ]

    operations = [
        migrations.CreateModel(
            name='EstudianteBloqueo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('motivo', models.CharField(choices=[('DESERCION', 'Deserción'), ('CANCELADO', 'Cancelado por rendimiento'), ('MANUAL', 'Bloqueo manual')], max_length=20)),
                ('activo', models.BooleanField(default=True, db_index=True, help_text='False = fue levantado manualmente antes de tiempo.')),
                ('fecha_inicio', models.DateField(auto_now_add=True)),
                ('fecha_fin', models.DateField(help_text='Fecha en la que el bloqueo expira por sí solo.')),
                ('fecha_desbloqueo', models.DateTimeField(blank=True, null=True)),
                ('observacion_desbloqueo', models.CharField(blank=True, max_length=255)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('estudiante', models.ForeignKey(limit_choices_to={'rol': 'ESTUDIANTE'}, on_delete=django.db.models.deletion.PROTECT, related_name='bloqueos', to=settings.AUTH_USER_MODEL)),
                ('origen', models.ForeignKey(blank=True, help_text='Retiro de ficha que originó el bloqueo, si aplica.', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='bloqueos_generados', to='ficha.fichaestudiante')),
                ('desbloqueado_por', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='desbloqueos_realizados', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Bloqueo de estudiante',
                'verbose_name_plural': 'Bloqueos de estudiante',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='estudiantebloqueo',
            index=models.Index(fields=['activo'], name='ficha_estud_activo_bfab01_idx'),
        ),
        migrations.AddIndex(
            model_name='estudiantebloqueo',
            index=models.Index(fields=['estudiante', 'activo'], name='ficha_estud_estudia_2e9d40_idx'),
        ),
    ]
