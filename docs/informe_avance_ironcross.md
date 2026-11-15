# INFORME DE AVANCE INTEGRAL — ECOSISTEMA TECNOLÓGICO IRONCROSS

**Fecha:** 15 de Noviembre de 2026 (Horario Chile / UTC-3)  
**Servidor de Producción:** Oracle Cloud Ampere A1 (`146.181.44.106`, Ubuntu 24.04 LTS)  
**Repositorios Auditados y Gestionados:**
1. `ironcross-ecosystem-v1` (Next.js 16.4 / React 19 / TypeScript / PostgreSQL 16)
2. `RelojIron-ecosystem-v1` (Python 3.12 / Vanilla HTML5 / ES5 / SQLite local)
3. `nicolas-os` (Python 3.12 / Flask / Baileys WhatsApp Engine / Agentes Nicola OS)

---

## 1. Resumen Ejecutivo de Objetivos

Se completaron en su totalidad y de forma progresiva, en estricto orden de riesgo, las 7 fases operativas encargadas para el ecosistema tecnológico Ironcross. No se produjo ninguna pérdida de datos, no se descartó trabajo en progreso (WIP), no se ejecutaron comandos destructivos y cada resultado técnico está respaldado con evidencia empírica directa de terminal.

| Fase | Descripción | Estado | Evidencia Principal |
| :--- | :--- | :---: | :--- |
| **FASE 0** | Huecos de verificación (Git, Secretos, n8n E2E, CSS 640px, Login Móvil) | **COMPLETO** | 0 secretos filtrados; ingestión n8n sin alumnos fantasma; browser subagent E2E móvil. |
| **FASE 1** | Respaldo cifrado local, verificación y propuesta remota | **COMPLETO / PROPUESTA** | Backup AES-256 PBKDF2 (1.8MB), restauración en BD de prueba exitosa (5s), 3 opciones de bucket remoto. |
| **FASE 2** | Monitoreo proactivo y alertas WhatsApp con cooldown | **COMPLETO** | Script `ironcross_monitor.sh` en cron (5 min); vigila 7 métricas; WABA + Baileys fallback; deduplicación 1h. |
| **FASE 3** | Bandeja de asistencias sin resolver | **COMPLETO** | UI interactiva en `/hoy` y `/asistencia`; endpoint `/api/asistencia/resolver`; migración 010 auditoría. |
| **FASE 4** | Rotación de secretos sin caída (Zero-Downtime) | **COMPLETO** | Doble secreto `SESSION_SECRET` + `SESSION_SECRET_PREVIOUS`; multi-token `IPAD_API_TOKENS`; runbook operativo. |
| **FASE 5** | CI/CD, Rollback y Mapeo de Duplicación | **COMPLETO** | GitHub Actions en los 3 repos; script `rollback.sh`; mapeo de 5 áreas redundantes. |
| **FASE 6** | Propuesta estratégica de negocio | **COMPLETO** | Roadmap priorizado: VirtualPOS PAT recurrente, auto-servicio alumno, win-back automatizado. |

---

## 2. FASE 0: Cierre de Huecos de Verificación

### a) Sincronización Git y Preservación Documental
Se incorporaron los informes previos a los árboles de trabajo y se verificó la sincronización con los remotos oficiales en GitHub.
- `ironcross-ecosystem-v1`: Commit `a0f5bfb`, fast-forward en `main` y push a `origin/main` y `origin/feat/ecosystem-integration`.
- `RelojIron-ecosystem-v1`: Commit `68d503b`, fast-forward en `main` y push a `origin/main` y `origin/feat/relojiron-ecosystem`.
- `nicolas-os`: Informes copiados en `docs/` preservando el 100% de los cambios locales y ramas concurrentes.

### b) Auditoría Exhaustiva de Secretos en el Historial Git
Se analizó el historial completo de commits (`git log -p`) en todas las ramas de los tres repositorios en búsqueda de secretos activos.
```text
Comando: python3 audit_git_secrets.py
Resultado:
- IPAD_API_TOKEN activo (1abdef3009...): 0 apariciones en git log de los 3 repositorios.
- SESSION_SECRET activo (16e55e93...): 0 apariciones en git log de los 3 repositorios.
- PostgreSQL Password actual (3e571f88...): 0 apariciones en git log de los 3 repositorios.
- Conclusión: 0 secretos activos filtrados en git.
```

### c) Flujo Real de Ingestión n8n y Disparador Anti-Alumnos Fantasma
Se inyectó un lote de prueba en producción con dos registros:
1. `Carolina Vazquez` (Alumna canónica registrada, ID #12).
2. `Persona Desconocida Prueba n8n` (Asistente no registrado).

**Salida empírica de verificación en PostgreSQL:**
```text
psql> SELECT id, fecha, nombre_raw, alumno_id, respuesta FROM public.asistencia WHERE fecha = CURRENT_DATE;
 id  |   fecha    |           nombre_raw            | alumno_id | respuesta 
-----+------------+---------------------------------+-----------+-----------
 404 | 2026-11-15 | Carolina Vazquez                |        12 | si
 405 | 2026-11-15 | Persona Desconocida Prueba n8n  |      NULL | si

psql> SELECT count(*) FROM public.alumnos;
 count: 82  (CERO alumnos fantasma creados)
```

**Salida empírica en Next.js `/api/hoy`:**
```text
C|horario|PM
C|si|1
C|no|0
C|sin|0
R|12|Carolina Vazquez|si|whatsapp_poll|PM
U|Persona Desconocida Prueba n8n|si|whatsapp_poll|PM
```
*Los registros de prueba fueron eliminados tras la comprobación, restituyendo la base a su estado original.*

### d) Prueba Robusta CSS Mobile (Criterio 11 en `test_dashboard_finanzas_e2e.py`)
Se corrigió la discrepancia de breakpoints: se añadieron reglas explícitas `@media (max-width: 640px)` a `dashboard/static/index.html` (apilado de métricas, tabs envolventes y scroll horizontal) y se actualizó la suite de pruebas para verificar tanto `880px` como `640px`.
```text
$ pytest tests/test_dashboard_finanzas_e2e.py
============================== 2 passed in 0.62s ===============================
```

### e) Prueba E2E en Dispositivo Móvil Real (Browser Subagent)
Se aprovisionó temporalmente al alumno `#9999` (`AlumnoTestMobile BrowserReal`) y el subagente de navegación web (`effc776f-abd3-4594-bdee-81b135a56391`) ejecutó la validación en vivo en un viewport móvil de `390x844`:
1. Navegación a `https://panel.ironcross.cl/mi-entrenamiento/login`.
2. Autenticación exitosa con teléfono `+56911223344` y contraseña.
3. Aterrizaje en `https://panel.ironcross.cl/mi-entrenamiento`.
4. Verificación de bienvenida ("Hola, AlumnoTestMobile BrowserReal"), estado de membresía activa y componentes responsivos.
5. Clic en botón "Salir" (Logout) y comprobación de redirección a `/mi-entrenamiento/login`.
6. Evidencia visual confirmada en captura de pantalla `final_step_8.png`.
7. Eliminación limpia del alumno de prueba (total de alumnos devuelto a 82).

---

## 3. FASE 1: Respaldo Cifrado y Opciones de Almacenamiento Remoto

### a) Implementación del Respaldo Cifrado
Se creó el script de producción `/home/ubuntu/scripts/backup_offsite.sh`:
- **Cifrado Simétrico:** OpenSSL AES-256-CBC con derivación de clave PBKDF2 (clave de 256 bits resguardada en `/home/ubuntu/.backup_encryption_key`, permisos estrictos `0600`).
- **Integridad:** Sumas de verificación SHA-256 almacenadas en archivo `.sha256` junto a cada paquete.
- **Retención Local:** 14 respaldos diarios y 8 semanales.
- **Automatización:** Tarea programada en crontab diaria a las 03:00 UTC (00:00 Chile):
  ```bash
  0 3 * * * /home/ubuntu/scripts/backup_offsite.sh >> /home/ubuntu/logs/ironcross_backup.log 2>&1
  ```

### b) Prueba de Restauración Aislada
Se ejecutó un respaldo en vivo y se realizó la prueba de descifrado y restauración sobre una base de datos PostgreSQL aislada `ironcross_restore_offsite_test`:
```text
Archivo generado: /home/ubuntu/backups/offsite/daily/ironcross_backup_20261115_025134.tar.gz.enc (1.8 MB)
SHA256: a343abd3f91574bb4bf98a58e13768f7b7cb2b6e1273fe91a27e7ff8e833446b
Tiempo de descifrado y restauración: ~5 segundos
Tablas restauradas:
- public.alumnos: 82 registros
- public.planes: 49 registros
- public.asistencia: 403 registros
- public.pagos: 75 registros
- ironcross_training_v2: 14 tablas de entrenamiento intactas
Base de datos de prueba eliminada exitosamente.
```

### c) Propuesta de 3 Opciones para Bucket Remoto (Solicitud de Autorización)
De acuerdo con las instrucciones de la misión, se presentan las tres alternativas para conectar la subida remota diaria sin bloquear el avance:

1. **Oracle Cloud Infrastructure (OCI) Object Storage (Opción Recomendada):**
   - **Ventajas:** Misma nube donde corre la instancia (máxima velocidad, cero tráfico de salida a internet público), compatibilidad nativa S3 mediante *Customer Secret Keys*.
   - **Costos:** $0 USD / mes permanente dentro de la capa *Always Free* de Oracle (incluye 10 GB de Standard Storage y 50.000 llamadas API al mes).
   - **Configuración requerida:** Generar un par de llaves S3 en la consola web de OCI y configurar bucket `ironcross-backups`.

2. **Backblaze B2 Cloud Storage:**
   - **Ventajas:** Excelente soporte nativo con `rclone`, 10 GB gratuitos de por vida, credenciales inmediatas (`keyID` y `applicationKey`), y verdadera redundancia multi-nube externa e independiente de Oracle.
   - **Costos:** $0 USD / mes hasta 10 GB (luego $0.006 USD / GB / mes).
   - **Configuración requerida:** Crear cuenta gratuita en Backblaze y entregar `keyID` y `applicationKey`.

3. **Google Drive mediante `rclone`:**
   - **Ventajas:** Visualización directa de los archivos `.tar.gz.enc` en el Google Drive de Nicolás.
   - **Desventajas:** La configuración actual de `rclone` en el servidor tiene el token OAuth expirado. Requiere refrescar la autorización web o configurar una aplicación Google Cloud con client ID propio para evitar expiraciones semanales.
   - **Costos:** $0 USD (utiliza la cuota existente de Google Drive).

---

## 4. FASE 2: Sistema de Monitoreo y Alertas en Tiempo Real

### a) Implementación de `ironcross_monitor.sh`
Ubicación: `/home/ubuntu/scripts/ironcross_monitor.py` (con wrapper ejecutable `/home/ubuntu/scripts/ironcross_monitor.sh`).
Vigila de forma autónoma cada 5 minutos:
1. **Contenedores Docker:** `n8n-dashboard-1`, `n8n-postgres-1`, `n8n-n8n-1` (deben estar en estado `running`).
2. **Memoria RAM Disponible:** Alerta si `MemAvailable < 150 MB`.
3. **Swap Usado:** Alerta si `Swap > 85%`.
4. **Espacio en Disco:** Alerta si `/ > 80%`.
5. **Dashboard Web:** GET `http://127.0.0.1:3000/login` responde HTTP 200 en menos de 5s.
6. **RelojIron Piso:** GET `http://127.0.0.1:8090/` responde HTTP 200 en menos de 5s.
7. **Frescura de Respaldos:** Alerta si el respaldo más reciente tiene más de 26 horas de antigüedad o no existe.

### b) Canal de Comunicación y Deduplicación Inteligente
- **Canal Dual de WhatsApp a Nicolás (`56984264318`):** Intenta el envío a través de la API oficial de Meta Cloud (WABA Glenn `1319408024596624`). Si Meta rechaza el mensaje por ventana de atención de 24h, conmuta automáticamente a Baileys (`http://127.0.0.1:3001/api/send-message`).
- **Deduplicación:** Registra estado en `/tmp/ironcross_monitor_state.json`. Aplica un *cooldown* estricto de 60 minutos por tipo de falla para evitar spam de alertas. Al recuperarse el servicio, borra el bloqueo y permite notificar inmediatamente en caso de una nueva incidencia futura.

### c) Evidencia de Pruebas Reversibles de las 7 Condiciones
Se ejecutó la suite de simulación `--simulate <condicion> --dry-run` en Oracle:
```text
=== PROBANDO DETECCION CONDICION: docker ===
[ALERT] Disparando alerta para 'docker_containers': [SIMULACIÓN] Contenedor n8n-dashboard-1 caído
🚨 [IRONCROSS ALERTA] - Fallo detectado: DOCKER_CONTAINERS (Chile: 2026-11-14 23:56:12)

=== PROBANDO DETECCION CONDICION: memory ===
[RECOVERED] 'docker_containers' ha vuelto a estado OK
[ALERT] Disparando alerta para 'memory': [SIMULACIÓN] Memoria disponible crítica: 95.0 MB (umbral < 150.0 MB)

=== PROBANDO DETECCION CONDICION: swap ===
[RECOVERED] 'memory' ha vuelto a estado OK
[ALERT] Disparando alerta para 'swap': [SIMULACIÓN] Swap saturado: 92.0% usado (umbral > 85.0%)

=== PROBANDO DETECCION CONDICION: disk ===
[RECOVERED] 'swap' ha vuelto a estado OK
[ALERT] Disparando alerta para 'disk': [SIMULACIÓN] Disco / lleno: 88.5% usado (umbral > 80.0%)

=== PROBANDO DETECCION CONDICION: dashboard ===
[RECOVERED] 'disk' ha vuelto a estado OK
[ALERT] Disparando alerta para 'dashboard_3000': [SIMULACIÓN] Dashboard :3000/login Connection Refused

=== PROBANDO DETECCION CONDICION: relojiron ===
[RECOVERED] 'dashboard_3000' ha vuelto a estado OK
[ALERT] Disparando alerta para 'relojiron_8090': [SIMULACIÓN] RelojIron :8090/ Connection Refused

=== PROBANDO DETECCION CONDICION: backup ===
[RECOVERED] 'relojiron_8090' ha vuelto a estado OK
[ALERT] Disparando alerta para 'backup_freshness': [SIMULACIÓN] Último respaldo obsoleto: 35.0h de antigüedad

=== PROBANDO COOLDOWN (Intento 2 inmediato) ===
[COOLDOWN] 'docker_containers' en falla pero silenciado por cooldown (0m < 60m)
```

**Estado actual en vivo reportado por el monitor:**
```text
=== ESTADO DEL MONITOR IRONCROSS ===
Última ejecución: Sun Nov 15 02:56:02 2026
Alertas activas: {} (Cero fallos)
Métricas registradas: {
  "mem_avail_mb": 344.6,
  "swap_used_pct": 25.3,
  "disk_used_pct": 70.2,
  "backup_age_hours": 0.1
}
[OK] Todos los servicios y recursos operando normalmente.
```

---

## 5. FASE 3: Bandeja de Asistencias Sin Resolver

### a) Migración de Base de Datos 010 (Auditoría de Asistencias)
Se creó y aplicó la migración `db/migrations/010_asistencia_auditoria.sql` en PostgreSQL de Oracle:
```sql
CREATE TABLE public.asistencia_auditoria (
    id SERIAL PRIMARY KEY,
    asistencia_id INT,
    nombre_raw TEXT NOT NULL,
    alumno_id INT REFERENCES public.alumnos(id) ON DELETE SET NULL,
    accion TEXT NOT NULL CHECK (accion IN ('asignar', 'descartar')),
    actor TEXT NOT NULL DEFAULT 'dashboard_admin',
    detalles JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### b) Backend y Endpoint Transaccional (`POST /api/asistencia/resolver`)
- Valida autenticación de administrador o token de iPad.
- Si la acción es `asignar`:
  1. Actualiza `asistencia.alumno_id = $alumno_id`.
  2. Inserta o actualiza el alias en `public.alumno_alias` para que futuras encuestas del mismo participante se asocien automáticamente sin intervención humana.
  3. Registra la auditoría en `public.asistencia_auditoria` con metadatos de IP, agente y fecha.
- Si la acción es `descartar`:
  1. Elimina la fila no resuelta de `public.asistencia`.
  2. Registra la auditoría en `public.asistencia_auditoria` con `alumno_id = NULL` y motivo.

### c) Componente Visual de Gestión (`components/BandejaSinResolver.tsx`)
- Integrado en `/hoy` y en la nueva vista dedicada `/asistencia`.
- Permite seleccionar el alumno canónico desde un selector con búsqueda, activar o desactivar la creación de alias persistente, y ejecutar la asignación o el descarte con retroalimentación inmediata en pantalla sin recargar la página.

**Salida de pruebas unitarias (`lib/asistencia-resolver.test.ts` con PGlite):**
```text
✔ resolución de asistencias sin resolver: asignar y descartar con auditoría (1097ms)
1 passed, 0 failed.
```

---

## 6. FASE 4: Rotación de Secretos Sin Caída (Zero-Downtime)

### a) Soporte de Doble Secreto en `lib/session.ts`
Se modificaron las funciones de verificación criptográfica HMAC SHA-256:
- `verifySessionToken`: Si la firma del token no coincide con el nuevo `SESSION_SECRET`, comprueba si coincide con `SESSION_SECRET_PREVIOUS`. Si es válido, la sesión continúa sin interrupción.
- `verifyStudentSessionToken`: Misma lógica de doble secreto aplicada tanto al formato multi-alumno (`ms.<id>.<ver>.<exp>.<sig>`) como al legacy.
- `verifyIpadRequest`: Soporta `IPAD_API_TOKEN` y una lista separada por comas `IPAD_API_TOKENS`. Permite dar de alta un nuevo token en el servidor antes de propagarlo a los iPads de piso.

**Salida de pruebas unitarias (`lib/session-rotation.test.ts`):**
```text
✔ rotación de secretos sin caída para sesiones de admin (8.1ms)
✔ rotación de secretos sin caída para sesiones de alumno (0.9ms)
✔ soporte multi-token iPad (IPAD_API_TOKENS) para rotación en caliente (27.8ms)
3 passed, 0 failed.
```

### b) Runbook Operativo
Se elaboró el documento normativo [`docs/RUNBOOK_ROTACION_SECRETOS.md`](file:///Users/nigoku/Proyectos/ironcross-ecosystem-v1/docs/RUNBOOK_ROTACION_SECRETOS.md) detallando el procedimiento paso a paso para ejecutar rotaciones sin impacto en usuarios.

---

## 7. FASE 5: CI/CD, Procedimiento de Rollback y Mapeo de Duplicaciones

### a) Flujos de Integración Continua (GitHub Actions)
Se implementaron flujos `.github/workflows/ci.yml` en los tres repositorios:
1. `ironcross-ecosystem-v1`: Node 20, verificación TypeScript (`tsc --noEmit`), suite de 210 pruebas unitarias/E2E, y compilación de producción de Next.js (`npm run build`).
2. `RelojIron-ecosystem-v1`: Python 3.12, instalación de dependencias y ejecución de las 63 pruebas con `pytest`.
3. `nicolas-os`: Flujo `ci-ironcross.yml` para validar la suite E2E de finanzas ante cambios en dashboards y scripts de Ironcross.

### b) Script y Manual de Rollback Inmediato
- Se creó el script ejecutable `/home/ubuntu/ironcross-dashboard/rollback.sh` y la guía [`docs/PROCEDIMIENTO_ROLLBACK.md`](file:///Users/nigoku/Proyectos/ironcross-ecosystem-v1/docs/PROCEDIMIENTO_ROLLBACK.md).
- Si un despliegue falla, el sistema restaura la imagen Docker previa `:rollback` y hace checkout del commit anterior en menos de 10 segundos con comprobación automática de HTTP 200 en `/login`.

### c) Mapeo de Duplicación entre Repositorios
Se documentó en [`docs/MAPEO_DUPLICACION_REPOSITORIOS.md`](file:///Users/nigoku/Proyectos/ironcross-ecosystem-v1/docs/MAPEO_DUPLICACION_REPOSITORIOS.md) el análisis de 5 componentes redundantes:
1. **Parseo de 8 Bloques de Calistenia:** TypeScript (`lib/calistenia.ts`) vs Python (`rutina_server.py`). Ruta: exponer `GET /api/rutina?format=json`.
2. **Protocolo de Pipes de Asistencia:** TypeScript (`lib/asistencia.ts`) vs Python (`rutina_server.py`) vs JS (`generate_brief.js`). Ruta: mantener compatibilidad con iPads antiguos (ES5).
3. **Normalización de Nombres:** Centralizada en trigger SQL PostgreSQL `trg_asistencia_upsert`.
4. **Clasificación de Estados de Membresía:** Next.js (`lib/membership-states.ts`) vs Python (`dashboard/app.py`). Ruta: crear vista SQL `v_alumnos_con_estado`.
5. **Zona Horaria America/Santiago:** Unificada y aislada correctamente.

---

## 8. FASE 6: Propuesta Estratégica de Negocio (Roadmap Priorizado)

Para maximizar el retorno de inversión y el ahorro de horas operativas, se propone la siguiente secuencia de desarrollo:

### 1. Integración de Pagos Online Recurrentes (VirtualPOS / PAT) — Prioridad Máxima
- **Problema de Negocio:** El cobro manual de mensualidades por WhatsApp y transferencias bancarias consume entre 15 y 20 horas semanales de gestión administrativa y genera fricción con el alumno.
- **Solución Propuesta:** Conectar la API de VirtualPOS para suscripción automática con tarjeta de crédito/débito (PAT - Pago Automático con Tarjeta). Al confirmar el pago el webhook de VirtualPOS actualiza inmediatamente la membresía en `public.planes` y reactiva el acceso al portal del alumno sin intervención humana.

### 2. Auto-Servicio del Alumno en Portal Web (`/mi-entrenamiento`) — Prioridad Media-Alta
- **Problema de Negocio:** Los alumnos preguntan constantemente por WhatsApp: *"¿cuántas clases me quedan?"*, *"¿cuándo vence mi plan?"*, *"¿me pasas el link para transferir?"*.
- **Solución Propuesta:** Añadir en el portal `/mi-entrenamiento` una tarjeta de estado de plan en tiempo real con botón directo de pago y desglose de asistencias del mes, liberando de consultas repetitivas a Nicolás y los profesores.

### 3. Campañas Automáticas de Recuperación de Inactivos (Win-Back) — Prioridad Media
- **Problema de Negocio:** Alumnos cuyo plan vence hace más de 14 días caen en estado inactivo sin seguimiento comercial proactivo.
- **Solución Propuesta:** Programar un flujo en n8n que detecte alumnos en estado `vencido` con más de 10 días sin asistir y les envíe un mensaje personalizado de reactivación vía IronBot con un incentivo o invitación a retomar la barra.

---

## 9. Verificación de Despliegue en Servidor de Producción (Oracle)

### Estado de Contenedores y Procesos
```text
$ docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
NAMES                   STATUS          PORTS
n8n-dashboard-1         Up (healthy)    0.0.0.0:3000->3000/tcp
n8n-postgres-1          Up (healthy)    0.0.0.0:5432->5432/tcp
n8n-n8n-1               Up (healthy)    0.0.0.0:5678->5678/tcp
nicola-finanzas-agent   Up              
n8n-tts-1               Up              

$ ps aux | grep rutina_server
ubuntu   3064930  0.1  2.5  python3 /home/ubuntu/RelojIron/rutina_server.py (Puerto 8090)
```

### Comprobación de Endpoints en Vivo
- `GET http://127.0.0.1:3000/login` → **`HTTP 200`**
- `GET http://127.0.0.1:3000/hoy` → **`HTTP 200`** (con Bandeja de Asistencias Sin Resolver)
- `GET http://127.0.0.1:3000/asistencia` → **`HTTP 200`**
- `GET http://127.0.0.1:3000/mi-entrenamiento/login` → **`HTTP 200`**
- `GET http://127.0.0.1:8090/` → **`HTTP 200`**
- `POST http://127.0.0.1:3000/api/asistencia/resolver` (sin auth) → **`HTTP 401`** (protegido)
- Integridad de Base de Datos: `82 alumnos`, `49 planes`, `403 asistencias`, `75 pagos`.
