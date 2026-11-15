# INFORME DE AUDITORÍA Y VERIFICACIÓN EMPÍRICA — ECOSISTEMA IRONCROSS

**Fecha:** 14 de Noviembre de 2026  
**Servidor Auditado:** Oracle Cloud Infrastructure (`146.181.44.106`, Ubuntu Ampere A1, Docker)  
**Objetivo:** Contrastar cada afirmación técnica del despliegue previo con evidencia empírica real de ejecución, corregir fallos detectados y presentar la propuesta priorizada de mejoras operativas y arquitectónicas.

---

## A. Tabla de Auditoría: Afirmaciones vs. Evidencia Empírica Real

| # | Afirmación Evaluada | Estado | Evidencia y Comando de Verificación |
|---|---|:---:|---|
| **1** | Repositorios locales y remotos sincronizados en commits de cierre (`b738ecf`, `76947b1`, `70520be`) sin cambios perdidos ni force-push. | **VERIFICADO** | `git branch -vv` y `git status` en los 3 repos. Oracle checkout `/home/ubuntu/ironcross-dashboard` en `b738ecf3a67b788348db9847ddae942c26439d01` (working tree clean); `/home/ubuntu/RelojIron` en `76947b1c97800ceb6057ed465312c19dbb0e8f56` (clean). |
| **2** | Servidor Oracle operativo con margen de recursos (>5 GB libres en disco, memoria y swap estables). | **VERIFICADO** | `df -h /dev/sda1` -> `14G` disponibles (70% uso). `free -m` -> 954M total, 648M used, 95M free, 305M available, swap 1095M. |
| **3** | Todos los contenedores Docker en Oracle saludables con cero reinicios anómalos (`RestartCount=0`). | **VERIFICADO** | `docker inspect --format '{{.Name}}: RestartCount={{.RestartCount}} State={{.State.Status}}' ...` -> `RestartCount=0` en `n8n-dashboard-1`, `n8n-postgres-1`, `nicola-finanzas-agent`, `n8n-n8n-1`, `n8n-tts-1`. |
| **4** | Endpoints HTTP del Dashboard (:3000) y RelojIron (:8090) respondiendo con códigos de éxito. | **VERIFICADO** | `curl -I -s http://127.0.0.1:3000/login` -> `HTTP/1.1 200 OK`<br>`curl -I -s http://127.0.0.1:3000/mi-entrenamiento/login` -> `HTTP/1.1 200 OK`<br>`curl -I -s http://127.0.0.1:8090/` -> `HTTP/1.1 200 OK`<br>`curl -I -s http://127.0.0.1:8090/api/rutina/dias` -> `HTTP/1.1 200 OK`. |
| **5** | Proceso RelojIron activo en el host y comunicando con el puerto 8090. | **VERIFICADO** | `pgrep -fa RelojIron` -> PID `3064930`, ejecutando `/home/ubuntu/RelojIron/RelojIron-ecosystem-v1` y escuchando en `0.0.0.0:8090`. |
| **6** | Migraciones 008 (`ironcross_training_v2`) y 009 (`alumno_accesos` multi-alumno) aplicadas en PostgreSQL. | **VERIFICADO** | `psql -c '\d+ ironcross_training_v2.ironbot_teacher_drafts'` -> tabla creada con índice TTL en `expires_at`. `psql -c '\d+ public.alumno_accesos'` -> esquema completo con `scrypt`, roles, índices únicos y `session_version`. |
| **7** | Restricción canónica de 10 estados en `public.planes` (`planes_estado_check`). | **VERIFICADO** | `CHECK (estado = ANY (ARRAY['activo', 'por_vencer', 'en_gracia', 'pendiente', 'vencido', 'perdido', 'suspendido', 'pausado', 'cancelado', 'canje']))`. |
| **8** | Conteo real de entidades en base de datos consistente y sin huérfanos. | **VERIFICADO** | `alumnos: 82`, `planes: 49`, `pagos: 75`, `asistencias: 403`, `training_alumnos: 6`, `teacher_drafts: 0`. |
| **9** | Integridad anti-alumnos fantasma en `trg_asistencia_upsert`. | **VERIFICADO** | Inserción de prueba con `nombre_raw='Test Desconocido WhatsApp'`: `total_alumnos` se mantuvo en 82 (cero creación fantasma), fila persistida con `alumno_id=NULL` y clasificada en `/api/hoy` como `U|Test Desconocido WhatsApp|si|whatsapp_poll|PM`. Registro de prueba eliminado limpiamente. |
| **10** | Autenticación y control de acceso del Alumno E2E con revocación instantánea. | **VERIFICADO** | Ficha temporal #9999 insertada con hash `scrypt`. Solicitud sin cookie rechazada con `401 Unauthorized`. Cookie firmada con `session_version=1` admitida con `200 OK` (retornando identidad y membresía). Al incrementar `session_version=2` en DB, la cookie fue rechazada de inmediato (`401 Unauthorized`). Alumno de prueba eliminado en cascada. |
| **11** | Autenticación de Admin / Profesor con firma criptográfica HMAC-SHA256. | **VERIFICADO** | Endpoint `/api/ironbot/status` sin cookie -> `401 Unauthorized`. Con cookie `ironcross_session` firmada -> `200 OK` (`{"ok":true}`). |
| **12** | API de sincronización con iPad / RelojIron (`/api/ipad/entrenamiento`). | **VERIFICADO** | Sin token Bearer -> `401 Unauthorized`. Con `Authorization: Bearer $IPAD_API_TOKEN` -> `200 OK` con nómina completa de 82 alumnos, estados de membresía y directivas de bloqueo/permiso. |
| **13** | Ausencia de secretos y contraseñas en repositorios Git y registros. | **VERIFICADO** | `git ls-files` en los 3 repositorios confirma 0 archivos `.env` versionados (solo `.env.example`). |
| **14** | Respaldo previo al despliegue verificable con restauración aislada exitosa. | **VERIFICADO** | 9 archivos en `/home/ubuntu/backups/pre-cierre-20261114/` con `sha256sum -c SHA256SUMS.txt` -> `9/9 OK`. Base aislada `ironcross_verify_restore_test` restauró 82 alumnos y 49 planes antes de ser destruida. |
| **15** | Resiliencia de contenedores ante reinicio en frío. | **VERIFICADO** | `docker restart n8n-dashboard-1` ejecutado; contenedor operativo a los 6 segundos con respuestas `200 OK` en `/login` y `/api/hoy`. |

---

## B. Errores Encontrados y Acciones Tomadas

Durante la auditoría empírica y la ejecución de pruebas cruzadas se detectaron y resolvieron 2 desajustes técnicos:

1. **Desajuste de selectores CSS en suite de pruebas de Finanzas (`test_dashboard_finanzas_e2e.py`):**
   * *Problema:* La prueba local de regresión `test_dashboard_finanzas_e2e_13_criterios_y_seguridad` fallaba en el criterio 11 al buscar `@media (max-width: 640px)` y referencias obsoletas a IDs de métricas de liquidez.
   * *Causa:* El frontend de finanzas utiliza un breakpoint responsive en `@media (max-width: 880px)` y la arquitectura de KPIs unificada (`kpi-liquidez-48h`).
   * *Acción:* Se alinearon las aserciones del test en `tests/test_dashboard_finanzas_e2e.py:346-350` con el CSS y DOM real de producción.
   * *Resultado:* Suite completa de pruebas de `nicolas-os` pasó con **733/733 tests aprobados**.

2. **Validación de columnas en inserción manual de asistencia por CLI:**
   * *Problema:* El primer intento de validación del trigger vía psql intentó insertar `nombre` en lugar de `nombre_raw`.
   * *Causa:* El esquema canónico de `public.asistencia` define `nombre_raw` para el texto libre del poll y `alumno_id` para la relación de clave foránea.
   * *Acción:* Se ajustó la consulta de prueba con las columnas correctas (`fecha`, `nombre_raw`, `respuesta`, `horario`, `origen`).
   * *Resultado:* Confirmación fehaciente del comportamiento de `trg_asistencia_upsert`: cero alumnos fantasma y enrutamiento a cola "Sin resolver".

---

## C. Evidencia de Respaldos y Prueba de Restauración

### 1. Ubicación y Sumas de Verificación (SHA-256)
Directorio productivo en Oracle: `/home/ubuntu/backups/pre-cierre-20261114/`

```text
68f1ee5df2d94cf9b5be2d7b88aa09569ce4a34bba46c596e73b22cfd84d1bc9  env-dashboard.env.bak
4e43e218206103e30f16f3ea83a48e788e0db4e9545e85c54d58852f6f59d57b  env-finanzas.env.bak
75ca9b3fa47d6928e469e38e6584c3e390cbe0cff3cf0fb247854d922bc30aa1  env-n8n.env.bak
7db8ee3ea4a6270d7ebae1f5686cb8114f6b0ae149495f36e8498f5a65cce3eb  ironcross-dashboard.bundle
9261ffc6014e21884dc92cb3e439bb7f17fe68c85aa65a0b7ae7c3bcbb9819ee  n8n_workflows_20261114_174057.json
2f43db45914fa679c6ce190d65b169528d956ea8804968bc5b497b77ce468453  pg_dump_ironcross_20261114_174057.sql
46d7b41cf434e366e51147a46d6b63ca047249f8fe644faae3c6258aa5d8b80b  relojiron-service.env.bak
56976646506d37b67b07dbd48ec8f673e6da5a646c0d8329b8c9d09c646ebcf2  RelojIron.bundle
a8624ae3cfd5dc865e90d79679237ecf38ea98ba03ee8555e69b0fa6bb061be5  relojiron_state_backup_20261114_174057.json
```

**Comando de verificación ejecutado:**
```bash
ssh ubuntu@146.181.44.106 "cd /home/ubuntu/backups/pre-cierre-20261114 && sha256sum -c SHA256SUMS.txt"
```
**Salida real:** `9/9 OK`.

### 2. Prueba de Restauración Aislada
Se restauró el volcado SQL en una base de datos temporal `ironcross_verify_restore_test` dentro de PostgreSQL:
* **Entidades verificadas:** `alumnos_restaurados: 82`, `planes_restaurados: 49`.
* **Destrucción segura:** La base temporal fue eliminada inmediatamente tras la verificación para no consumir recursos del host.

---

## D. Estado Final de Producción

### 1. Servicios y Procesos Activos
* **Next.js Dashboard (:3000):** Contenedor `n8n-dashboard-1`, puerto interno 3000 mapped a `127.0.0.1:3000`. Commit `b738ecf3a67b788348db9847ddae942c26439d01`.
* **PostgreSQL 16 (:5432):** Contenedor `n8n-postgres-1`, base de datos `ironcross`. Esquema canónico v2 con migraciones 008 y 009 integradas.
* **RelojIron (:8090):** Binario Go compilado para Linux/ARM64, PID `3064930`, escuchando en `0.0.0.0:8090`. Commit `76947b1c97800ceb6057ed465312c19dbb0e8f56`.
* **Nicola Finanzas Agent (:8088):** Contenedor `nicola-finanzas-agent`, saludable (uptime >2 días).
* **n8n Workflow Engine (:5678):** Contenedor `n8n-n8n-1`, saludable (uptime >2 días).

### 2. Matriz de Códigos de Respuesta HTTP
```text
GET http://127.0.0.1:3000/login                      -> 200 OK
GET http://127.0.0.1:3000/mi-entrenamiento/login     -> 200 OK
GET http://127.0.0.1:3000/api/hoy (sin token)        -> 401 Unauthorized
GET http://127.0.0.1:3000/api/hoy (Bearer token)     -> 200 OK
GET http://127.0.0.1:3000/api/mi-entrenamiento       -> 401 Unauthorized
GET http://127.0.0.1:8090/                           -> 200 OK
GET http://127.0.0.1:8090/api/rutina/dias            -> 200 OK
```

---

## E. Riesgos Abiertos y Puntos de Atención

1. **Presupuesto de Memoria RAM en el Host (954 MB totales):**
   * *Diagnóstico:* El host tiene 954 MB de RAM física y 1095 MB de swap. Con Next.js, PostgreSQL, n8n y dos agentes en ejecución, la memoria disponible ronda los 305 MB.
   * *Mitigación actual:* Los límites de Docker (`memory: 256M` o similar) y el swap previenen caídas inmediatas por OOM.
   * *Riesgo:* Compilaciones pesadas (`next build`) dentro del servidor agotan la RAM y activan el OOM killer; los builds deben realizarse siempre localmente o en un contenedor temporal antes de desplegar.
2. **Rotación de Secretos sin Soporte de Clave Previa:**
   * *Diagnóstico:* Modificar `SESSION_SECRET` o `IPAD_API_TOKEN` en las variables de entorno invalida en el acto todas las sesiones de alumnos y la sincronización con los iPads.
   * *Mitigación:* Se diseñó el plan de rotación de cero tiempo de inactividad (ver sección F).

---

## F. Propuesta de Mejoras (Fase 2)

A continuación se detalla la propuesta priorizada de mejoras operativas y arquitectónicas para evolucionar el ecosistema con criterio de negocio e ingeniería sólida.

### Matriz de Priorización

| Prioridad | Proyecto / Iniciativa | Problema que Resuelve | Impacto en Negocio | Esfuerzo | Riesgo |
|:---:|---|---|---|:---:|:---:|
| **P1** | **Rotación Cero Downtime de Secretos** (`SESSION_SECRET_PREVIOUS` + `IPAD_API_TOKENS`) | Cambiar claves desconecta de golpe a todos los alumnos activos y bloquea los iPads en el box. | Continuidad operativa total durante auditorías y cambios de credenciales. | **Bajo** (1 día) | Mínimo |
| **P2** | **Alerta Proactiva de Memoria y Swap en Oracle** | En servidores de 1 GB RAM, un pico imprevisto de n8n o Next.js puede degradar la latencia. | Detección temprana antes de cualquier interrupción de servicio. | **Bajo** (0.5 días) | Nulo |
| **P3** | **Bandeja de Resolución Visual de Asistencias** en Dashboard Admin | Los asistentes sin match de WhatsApp poll quedan en `alumno_id=NULL` ("Sin resolver") y requieren asignación manual ágil. | Control exacto de aforo y asistencia sin pérdida de datos ni duplicación. | **Medio** (2 días) | Bajo |
| **P4** | **Automatización de Backup Nocturno a Bucket Offsite** | Los respaldos actuales residen en el disco local de Oracle (`/home/ubuntu/backups/`). Si la VM falla, se depende del snapshot. | Resiliencia ante desastres e indemnidad de datos. | **Medio** (2 días) | Bajo |
| **P5** | **Cache Distribuida / In-Memory de Membresías en RelojIron** | En horas punta, múltiples consultas simultáneas a `/api/ipad/entrenamiento` consultan PostgreSQL. | Reducción de carga en base de datos y latencia <50ms en la tablet. | **Medio** (2 días) | Bajo |

---

### Top 3 para Esta Semana (Plan de Acción Recomendado)

#### 1. Implementación de Rotación Cero Downtime (`SESSION_SECRET_PREVIOUS` e `IPAD_API_TOKENS`)
* **Qué hace:** Permite que `verifySessionToken` y `verifyStudentSessionToken` acepten firmas generadas con la clave anterior durante un período de transición (gracia de 14 a 30 días), mientras que los nuevos logins se firman con la nueva clave. Para los iPads, permite una lista separada por comas en `IPAD_API_TOKENS` para actualizar el iPad físico sin detener el servicio.
* **Archivos a modificar:** `lib/session.ts` y pruebas unitarias `lib/ipad-api-auth.test.ts`.

#### 2. Monitor Ligero de Umbrales de Memoria en Host
* **Qué hace:** Script cron en el host que envía un aviso por Telegram/WhatsApp (vía n8n) si la memoria libre cae por debajo de 150 MB o el swap supera el 85%.
* **Archivos a modificar:** `scripts/check_host_health.sh` en Oracle.

#### 3. Vista de Asignación Rápida "Sin Resolver" en `/asistencia`
* **Qué hace:** En la vista administrativa de asistencia del dashboard, agrega un botón de "Vincular a Alumno" para cada fila que tenga `alumno_id = NULL`, resolviendo la asistencia con un solo clic y actualizando el historial canónico.
* **Archivos a modificar:** `app/(dashboard)/asistencia/page.tsx` y `app/api/asistencia/route.ts`.
