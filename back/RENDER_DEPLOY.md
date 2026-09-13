# Guía de despliegue en Render — reemplazo de Celery + fixes aplicados

## 1. Qué cambió y por qué

Render no incluye worker persistente + Redis gratis, que es lo que Celery
necesita para funcionar. En vez de eso, este cambio reemplaza:

- **Celery Beat** (tareas programadas) → **Render Cron Jobs** nativos.
- **Celery `.delay()`** (despacho async por evento: generar un reporte,
  enviar una notificación) → **una cola respaldada en Postgres** (tus
  modelos `ReporteGenerado.estado` y `Notificacion.estado` ya estaban
  diseñados para esto) + un Cron Job que la vacía cada 2 minutos.

**No se eliminó ningún `@shared_task` ni se tocó su lógica interna.**
Las funciones de negocio siguen siendo las mismas; solo cambia CÓMO se
invocan (directo, sin `.delay()`, sin necesitar broker).

## 2. Comandos nuevos (`python manage.py <comando>`)

| Comando | App | Reemplaza |
|---|---|---|
| `generar_snapshot` | analitica | `snapshot-diario` |
| `limpiar_reportes` | reportes | `limpiar-reportes` (¡no existía, se implementó!) |
| `generar_novedades_planificacion` | planificacion | `novedades-planificacion` |
| `detectar_sobrecarga` | docentes | `novedades-sobrecarga-docentes` |
| `detectar_conflictos_aulas` | aulas | `novedades-aulas-conflicto` |
| `reindexar_chatbot` | chatbot | `reindexar-chatbot` |
| `procesar_pendientes` | notificaciones | despacho async (reportes + notificaciones) |

Pruébalos localmente antes de desplegar:
```bash
python manage.py generar_snapshot
python manage.py procesar_pendientes
```

## 3. Configurar los Cron Jobs en Render

Opción A — Blueprint: usa `render.yaml` (en la raíz del backend) con
"New > Blueprint" en el dashboard de Render.

Opción B — Manual: crea 7 servicios tipo **Cron Job** desde el dashboard,
uno por comando de la tabla anterior, con el mismo `schedule` (ver
comentarios en `render.yaml`) y usando el mismo repo/branch que tu Web
Service. Cada uno necesita las mismas variables de entorno que el Web
Service (DB, GROQ_API_KEY, email, etc.) — usa un Env Group compartido
para no repetirlas 7 veces.

**Sobre `cron-procesar-pendientes` (cada 2 minutos):** es el único que no
es diario, y correr cada 2 min tiene un costo acumulado mayor que los
demás (que corren 1 vez al día). Si el presupuesto es ajustado, súbelo a
cada 5-10 minutos — la latencia extra en reportes/notificaciones es
imperceptible para el usuario.

## 4. Variables de entorno nuevas/relevantes

- `DEFAULT_FROM_EMAIL`, `EMAIL_HOST*` — ya deberían existir para que
  `users/services/email_service.py` funcione; ahora también las usa el
  nuevo motor de notificaciones (`notificaciones/tasks/notificaciones_tasks.py`).
- `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER` —
  **opcionales**. Si no las defines, las notificaciones por canal SMS
  quedarán marcadas `FALLIDA` con un mensaje explícito en vez de fallar
  en silencio o quedarse en `PENDIENTE` para siempre. El canal EMAIL
  funciona sin esto.
- Si activas SMS, agrega `twilio` a `requirements.txt`.

## 5. Migraciones a correr

```bash
python manage.py makemigrations --check --dry-run   # verificación de seguridad
python manage.py migrate
```

Solo hay una migración nueva: `auditoria.0001_initial` (tabla `AuditLog`).
Ningún modelo existente fue modificado — es 100% aditivo, no hay riesgo
de romper datos existentes.

## 6. Checklist de verificación post-deploy

- [ ] `GET /api/analitica/` — el dashboard ya no debe mostrar
      `avance_curricular_pct` en 0 para programas con planes con items
      completados.
- [ ] `GET /api/sync/?since=<fecha antigua>` vs `?since=<ahora>` —
      deben devolver distinta cantidad de `bloques_horario` (antes
      siempre devolvía todo, sin importar `since`).
- [ ] Crear una `Alerta` con `formato_alerta=EMAIL` → después de que
      corra `procesar_pendientes`, la `Notificacion` asociada debe pasar
      de `PENDIENTE` a `ENVIADA` (o `FALLIDA` con detalle, si el SMTP no
      está bien configurado).
- [ ] `GET /api/auditoria/` (con usuario COORDINADOR/ADMINISTRATIVO) debe
      listar operaciones de escritura recientes.
- [ ] Pedir un reporte desde el frontend → debe pasar de `PENDIENTE` a
      `LISTO` dentro de los ~2 minutos del cron, sin que la request original
      se quede esperando.

## 7. Lo que sigue (no incluido en esta pasada, a propósito)

Para no arriesgar la estabilidad de lo ya desplegado, esta entrega se
enfocó en: bugs cerrados + reemplazo de Celery + motor de notificaciones
real + auditoría consultable. Quedan pendientes del roadmap original,
cada uno como una pasada independiente:

1. Motor de reglas configurable para "Novedades" (generalizar
   `detectar_aulas_con_conflicto` / `detectar_docentes_sobrecargados`).
2. Validador de disponibilidad en tiempo real + sugerencias de horario
   (pasar de reactivo a preventivo en `bhorario`).
3. Chatbot con function-calling (CHRONOSIA ejecutando acciones, no solo
   respondiendo).
4. Suscripciones a reportes programados por email.
5. Score de riesgo de deserción por estudiante.
6. Sync offline real en Flutter (cola local + reconciliación) sobre la
   base del `SyncView` ya corregido.
7. Cliente Dart generado desde el schema OpenAPI (`drf-spectacular`) en
   vez de `api_service.dart` escrito a mano.

Dime con cuál seguimos y lo implemento igual de a fondo.
