#!/bin/sh
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py create_super_admin
# Reindexación del chatbot: la maneja el Cron Job `cron-reindexar-chatbot`
# (python manage.py reindexar_chatbot). Quitada de aquí porque cargar el
# modelo de embeddings en cada deploy sumaba tiempo y memoria al arranque
# del servicio web sin necesidad — ver RENDER_DEPLOY.md sección 3.
gunicorn core.wsgi:application --bind 0.0.0.0:8000 --workers 3