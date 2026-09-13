#!/bin/bash
cd /home/ronin99/Documentos/Planify_Sena/back
source .venv/bin/activate
DJANGO_SETTINGS_MODULE=core.settings python manage.py runserver 0.0.0.0:8000