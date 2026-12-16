# CONTRATO — DESPLIEGUE-01 Despliegue temprano en el VPS y APK para probadores

**Tipo:** Feature (despliegue)
**Versión:** v3.16 (salta de v3.9 a v3.15 para no confundirse con las secciones v3.10 a v3.14)
**Estado:** v1 aprobada (2026-11-19, humano vía PM) · v2 aprobada (humano vía PM, 2026-11-24) · v2.1 aprobada tal cual (humano vía PM, 2026-11-25) · **v2.2 aprobada (humano vía PM, 2026-11-25)** · **v3 SIN aprobación expresa del humano (vía PM, 2026-12-15):** el humano autorizó instalar en el VPS, hizo los pasos de Supabase y aceptó que rostro quedara fuera ese día al seguir el plan. El PM le pedirá el OK expreso del documento · v3.1 a v3.8: resultados (v3.10), encargos (v3.11), M-19 (v3.12) y rostro en el VPS (v3.13) · v3.9 (2026-12-16): D1 a D8 y T1 a T3 bis en marcha, en local, por decisión del humano vía PM (ENCARGO, M-20); foto de P2 (v3.14) · **v3.15 (2026-12-16): v3.14 aprobada por el humano vía PM**, con el ensayo T6 · **v3.16 (2026-12-16): foto de P2 cargada en el VPS** (registro en v3.14)
**Origen:** encargo PM → LEAD (2026-11-19, decisión del humano): el MININTER y el equipo prueban desde **sus** celulares en el demo del **jueves 10-dic**. **v2:** encargo PM → LEAD (2026-11-24, tarea 2): NGINX en lugar de Caddy (ADR-0018) y el APK de Flutter descargable desde una ruta protegida del VPS (ADR-0018 punto 5, decisión 4 del humano), en lugar del enlace de EAS
**Alcance:** lo que esté en `main` después del merge de la migración a Flutter (CONTRATO-MIGRACION-FLUTTER: HU-08, HU-01, HU-02, HU-03, HU-07 y HU-04 en la app Flutter). Las HU siguientes se suben después con los mismos comandos (§6)
**Rama de trabajo:** `despliegue-01` (worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-despliegue`), con la fase A de la v1 ya hecha. **v2.1:** rebasada el 2026-11-25 sobre `main` `7c81105` (merge de MIGRACION-FLUTTER, PR #1) y después sobre `889a91b` (solo `docs/arch`: propuesta de verificación de red de ML Kit). La fase A quedó en `fb2eef2` (DEV), `5b2d45e` (TESTER), `3186a95` y `c98d3ec` (LEAD). La rama anterior se conserva en `backup/despliegue-01-pre-rebase-4fb531c`. `origin/despliegue-01` tiene la historia previa al rebase, así que subirla exige un push forzado de **esta** rama, con autorización del humano
**Plazo (plan decidido, evaluación del stack §5):** del 6 al 8-dic, después del veredicto de la migración. **v2.1:** la migración se mergeó el 25-nov, así que la fase B puede empezar en cuanto se apruebe esta versión. El humano contrata el VPS, el dominio y Supabase a más tardar el **miércoles 2-dic**. Desplegado, y probado por el humano desde su S23 Ultra **por descarga (no por cable)**, antes del **10-dic**

> **Qué cambia de la v1 a la v2:** el proxy (§1 y §2), el APK y su entrega (§5), los comandos de la app (§6), la guía (§7), el borrado al cierre (§8) y las pruebas del proxy. Lo de Supabase, los secretos y `api_app` (§3 y §4) no cambia, salvo los secretos nuevos. Cada cambio lleva la marca **v2**.

---

## v3 (2026-12-15): instalación mínima con la API en Java

> Esta sección manda sobre el resto del contrato donde se contradigan. De v3.1 a v3.9 está el plan, escrito en seco antes de instalar. **Lo que pasó al instalar está en v3.10.**

### v3.1 Alcance de esta instalación

> **Rostro se habilitó después, el mismo 15-dic, con OK del humano y solo con caras sintéticas: v3.13.** Lo que sigue describe la primera instalación.

| Entra | Queda fuera |
|---|---|
| Login y roles, consulta de placa, bitácora y aviso simulado al 105 por placa | **Rostro y revisión**, hasta que el humano decida sobre la galería en el servidor |
| Vultr (plan: Santiago; **quedó en Miami**, v3.10; Ubuntu 24.04, 2 vCPU, 4 GB), Supabase Free São Paulo, nombre por `sslip.io` | Dominio propio, deploy key de GitHub (el repositorio es público y se clona por `https`) |
| Solo datos sintéticos | `docker-compose.fotos.yml` y cualquier foto |

**Rostro sin galería:**
- El `motor` arranca y su `/salud` da `200` con `"estado":"sin_galeria"`.
- `/v1/salud` da `200`: solo mira la base y los simuladores.
- Una consulta de rostro válida responde `503 MOTOR_NO_DISPONIBLE`, nunca "sin coincidencia" (regla 7).
- La app **sí muestra** la opción de rostro, y la captura viaja al servidor y se procesa en memoria. A los probadores se les pide no usarla.
- `CAPTURA_LLAVE` queda vacía: la API no puede guardar capturas.

### v3.2 Qué cambia frente a la v2.2

| Tema | v3 |
|---|---|
| API | Java 21. Donde el contrato dice `python -m app.migrar` o `app.cargar_usuarios`, son `herramientas migrar` y `herramientas cargar-usuarios` |
| Migraciones | Flyway V1 a V4, en lugar de Alembic. `migrar` va **antes** de levantar `api` |
| URL de la base | Mismo formato `postgresql+asyncpg://`; la API la convierte a JDBC. Termina en `?sslmode=require` |
| Servicios en el VPS | `api`, `simuladores`, `motor`, `proxy` y `certbot` |
| Clave de los usuarios de prueba | **Nueva y obligatoria.** Nunca la local |
| Data API de Supabase | **Desactivada.** La API no la usa |

### v3.3 Bloqueos y arreglos

Ningún arreglo exige cambiar código para esta instalación.

| # | Bloqueo | Efecto | Arreglo |
|---|---|---|---|
| B1 | `Migrar.java` corre Flyway sin *baseline*. Si `public` ya tiene objetos y no hay historial de Flyway, no migra | `migracion_fallida: FlywayException` | Consulta A. Si sale algo, parar y consultar antes de borrar |
| B2 | RLS automático: un disparador de Supabase activa RLS en cada tabla nueva. `api_app` no es dueño y no hay políticas | No lee perfiles ni escribe la bitácora: falla el login | Consulta A. Si existe, SQL B antes de migrar |
| B3 | Data API activa con permisos por defecto para `anon` | Tablas accesibles con la clave pública | Desactivarla en el panel y correr SQL C, **antes** de migrar |
| B4 | `desplegar.ps1` busca `CERTBOT_EMAIL` con `grep` bajo `set -e` y `pipefail`. Reproducido en la PC: sin la línea, sale con 1 y sin mensaje | Se corta antes del certificado | Línea `CERTBOT_EMAIL=` siempre presente, aunque sea vacía |
| B5 | Sin `-CargarUsuarios`, el script entra por la entrada estándar y `docker compose run` la puede consumir. El mecanismo se reprodujo en la PC con otro comando: el resto no corre y la salida es 0 | "Despliegue terminado" sin haber levantado nada | Usar **siempre** `-CargarUsuarios`. Después, el DEV agrega `</dev/null` |
| B6 | `sslip.io` no está en la Public Suffix List: todos sus usuarios comparten el límite de Let's Encrypt | Puede no haber certificado | Intentar una vez. Si responde `rateLimited`, plan B (v3.6) |
| B7 | Una clave con `@`, `/`, `%`, `#` o `$` rompe la URL o el `.env` | No conecta | Claves hexadecimales (`openssl rand -hex 24`). La clave de la base, solo con letras y números |
| B8 | Ubuntu en la nube puede traer un archivo en `/etc/ssh/sshd_config.d/` que permite entrar con clave y gana sobre `sshd_config` | SSH acepta claves | Crear `/etc/ssh/sshd_config.d/00-movil.conf` y comprobar con `sshd -T` |
| B9 | El manual usa `sudo` con `deploy`, que no lo tiene | Fallan los pasos 2.6 y 2.7 | Crear las carpetas como `root` |

**SQL Editor de Supabase**

Consulta A (solo lee):

```sql
select 'relacion' as tipo, relname::text as nombre from pg_class where relnamespace = 'public'::regnamespace
union all select 'funcion', proname::text from pg_proc where pronamespace = 'public'::regnamespace
union all select 'tipo', typname::text from pg_type where typnamespace = 'public'::regnamespace
union all select 'disparador de evento', evtname || ' -> ' || evtfoid::regproc::text from pg_event_trigger;
```

Es normal que aparezcan disparadores de evento propios de Supabase; importan los que llaman a una función de `public`.

SQL B, **solo** si la consulta A muestra exactamente estos nombres y con OK del humano:

```sql
drop event trigger if exists ensure_rls;
drop function if exists public.rls_auto_enable();
```

SQL C, antes de migrar:

```sql
alter default privileges for role postgres in schema public revoke all on tables from anon, authenticated;
alter default privileges for role postgres in schema public revoke all on sequences from anon, authenticated;
```

Consulta D, después de migrar. Debe devolver **cero filas**:

```sql
select c.relname, c.relrowsecurity from pg_class c
where c.relnamespace = 'public'::regnamespace and c.relkind = 'r'
  and (c.relrowsecurity or has_table_privilege('anon', c.oid, 'select,insert,update,delete')
       or has_table_privilege('authenticated', c.oid, 'select,insert,update,delete'));
```

### v3.4 Variables del `.env` del VPS

Java **no agrega variables**: la memoria de la JVM está fija en el compose. Al manual §5 le faltan las de motor y captura.

| Variable | Para esta instalación |
|---|---|
| `DOMINIO` | La IP con guiones, más `.sslip.io` |
| `CERTBOT_EMAIL` | La línea tiene que existir; puede ir vacía |
| `DATABASE_URL` | Rol `api_app.<ref>`, Session pooler, puerto 5432, `?sslmode=require` |
| `MIGRACION_DATABASE_URL` | Rol `postgres.<ref>`, mismo host, puerto y final |
| `API_APP_CLAVE` | Hexadecimal. La misma que va dentro de `DATABASE_URL`. Fijarla una vez: el pooler puede tardar en aceptar un cambio |
| `AUTH_URL`, `AUTH_APIKEY` | La URL de Auth del proyecto, terminada en `/auth/v1`, y la clave publicable |
| `JWT_SECRETO`, `CLAVE_USUARIOS_PRUEBA` | Nuevas, hexadecimales |
| `DESCARGA_APK_USUARIO`, `DESCARGA_APK_CLAVE`, `DESCARGA_APK_DIR` | La carpeta es `/opt/movil-buscador-descargas` |
| `CAPTURA_LLAVE` (falta en el manual) | **Vacía** mientras rostro esté fuera |
| `MOTOR_TIMEOUT_S`, `MOTOR_UMBRAL_ALTO`, `MOTOR_UMBRAL_BAJO`, `MOTOR_UMBRAL_VERSION`, `CAPTURA_MAX_BYTES`, `CAPTURA_RETENCION_S`, `CAPTURA_PURGA_CADA_S` (faltan en el manual) | No hacen falta hoy. Antes de habilitar rostro, como en `.env.example` |
| `SIM_FOTOS_LLAVE`, sesión, bloqueo, fuentes y formato de placa | Pueden faltar: rigen los valores por defecto |

`AUTH_ADMIN_CLAVE` **no** va en el archivo: el script la pide sin mostrarla. Tampoco van `PROXY_PUERTO_*`, `POSTGRES_*`, `AUTH_DB_CLAVE` ni `AUTH_JWT_SECRETO`.

### v3.5 Orden de pasos

Los secretos los escribe el humano directamente en el VPS o en Supabase.

1. **PC:** crear la llave SSH (`LLAVE-SSH.md`, paso 1). En la PC no hay ninguna `movil_vps`.
2. **Vultr:** crear el VPS con la llave pública. Firewall: solo 22, 80 y 443.
3. **Supabase:** desactivar Data API y el registro abierto; dejar activo el acceso por correo y clave; correr la consulta A y, según el resultado, SQL B; después SQL C.
4. **VPS, como `root`:** actualizar, instalar Docker, git y ufw; crear `deploy`; B8; las carpetas `/opt/movil-buscador` y `/opt/movil-buscador-descargas` a nombre de `deploy`; 2 GB de *swap* y límite de tamaño para los logs de Docker. Comprobar que `deploy` entra **antes** de cerrar la sesión de `root`.
5. **VPS, como `deploy`:** clonar por `https` y crear `infra/.env` con permisos `600`.
6. **PC, terminal del humano:** `.\scripts\desplegar.ps1 464ee8a -CargarUsuarios`. Migra, carga usuarios, levanta, pide el certificado y espera el `200`.
7. **Supabase:** consulta D.
8. **Comprobación mínima** (v3.7).
9. **APK:** `publicar-apk.ps1`. La llave de firma solo está configurada en `Movil_Buscador-flutter`: copiar `key.properties` a la carpeta desde la que se compile (git lo ignora). El teléfono debe desinstalar antes la versión de depuración.

**Si algo falla:** parar y guardar el mensaje. No borrar volúmenes ni tablas, y no repetir el certificado en bucle.

### v3.6 Plan B del certificado: la IP

Certbot emite certificados para una IP con *webroot* desde la versión 5.4; el compose fija la 5.10. Se pone `DOMINIO=<IP>` en el `.env`, se vuelve a levantar `proxy` y se pide en el VPS, con `$C` como en el manual §6:

```
$C run --rm --entrypoint certbot certbot certonly --webroot -w /var/www/certbot \
  --ip-address <IP> --preferred-profile shortlived \
  --register-unsafely-without-email --agree-tos --non-interactive
$C exec -T proxy /usr/local/bin/movil-certificado-activo.sh --recargar
```

Dura unos 6 días, así que depende de la renovación automática (cada 12 h; NGINX recarga cada 6 h). El APK se compila con `API_URL=https://<IP>`. **NO VERIFICADO** en este proyecto.

### v3.7 Comprobación mínima

| Caso | Salida esperada |
|---|---|
| `GET https://<DOMINIO>/v1/salud`, con certificado válido | `200`, `"bd":"ok"`, `"simuladores":"ok"` |
| `GET /openapi.json` | `404` |
| Login de `agente1` con la clave nueva; con una clave equivocada; `inactivo1` | Entra; rechazado; rechazado |
| `ZZA-101`, `ZZB-201`, `ZZZ-999`, con motivo | Tiene requisitoria; sin requisitoria; placa no registrada |
| Aviso simulado desde la consulta de `ZZA-101` | Queda registrado como simulado. La API solo guarda si la ubicación estaba disponible, no las coordenadas |
| Bitácora de `supervisor1`; la misma ruta con `agente1` | Muestra lo anterior; `403` |
| `pg_stat_activity` | La API entra como `api_app` |
| `printenv` de `api`, solo nombres | Sin credenciales de administración |

La bitácora es de solo inserción: lo que se registre en estas pruebas queda hasta borrar el proyecto de Supabase.

### v3.8 NO VERIFICADO hasta instalar (lo que se cerró está en v3.10)

- `api_app.<ref>` y Flyway por el Session pooler.
- La carga de usuarios con una `sb_secret_…`. El código la manda en `apikey` y en `Authorization` con el mismo valor, que es la excepción que admite la documentación de Supabase.
- Que Supabase acepte los correos `@usuarios.movil-buscador.test`.
- Los límites de intentos de Auth: todos los logins salen de la IP del VPS.
- La memoria durante la construcción de las imágenes en 4 GB.
- Con Supabase Free, el proyecto se pausa por falta de uso. Si `api` arranca con la base pausada, `migrar` falla y el contenedor se reinicia hasta que vuelva.

### v3.9 Después de instalar (detalle en v3.11)

- **DEV:** B4 y B5 en `desplegar.ps1`; manual §2, §4 y §5 (B3, B7, B8, B9 y las variables que faltan); clonado por `https`.
- **TESTER:** las pruebas contra el VPS, con `URL_VPS`.
- **Humano:** rostro y galería en el servidor; dominio propio; Supabase Pro antes de una demo.

### v3.10 Instalación del 2026-12-15 (hechos informados por el PM)

El PM instaló `464ee8a` siguiendo la v3. **El LEAD no entró al VPS ni repitió estas comprobaciones.** La IP y el dominio no se escriben aquí, porque el repositorio es público.

| Punto | Resultado |
|---|---|
| Servidor | Vultr **Miami**: Santiago solo ofrecía Windows. La base sigue en São Paulo |
| Consulta A (B1 y B2) | Sin objetos en `public`. El SQL B no hizo falta |
| Data API (B3) | Responde `503`. SQL C corrido |
| Migraciones | V1 a V4 aplicadas por el Session pooler |
| Consulta D | Cero filas |
| Certificado (B6) | `sslip.io`, al primer intento; vence el 2027-03-15. El plan B no hizo falta |
| Usuarios | Cargados con una `sb_secret_…`; Supabase aceptó los correos `.test` |
| Salud | `200` |
| Humo, **desde dentro del VPS** contra la URL pública (`humo.py`) | Login; `inactivo1` `401`; las 3 placas; aviso `201` y, repetido, `409`; bitácora `200` y `403` |
| Visto desde fuera (desde la PC) | Salud `200` con certificado válido; `404` y `401` de las rutas; redirección a HTTPS; puertos |
| Memoria en marcha | Cerca de 1 GB |
| APK de *release* | Publicado. La descarga completa, con el SHA-256 comprobado, también se hizo desde dentro del VPS |

**Diferencia con el paso 6:** no se usó `desplegar.ps1`. El PM corrió sus pasos uno a uno, con scripts propios en la carpeta de `deploy` (`c.sh` y `sql.sh`, sin versionar). Por eso **`desplegar.ps1` sigue sin haberse ejecutado nunca**, y B4 y B5 siguen abiertos.

`c.sh` y `sql.sh` no contienen secretos: leen `infra/.env` (PM, 2026-12-15).

**Verificado después en el VPS (informado por el PM, 2026-12-15):**

| Punto | Resultado |
|---|---|
| Rol de la base | La API entra como `api_app` |
| Bitácora de solo inserción | `bitacora_sin_modificar` y `bitacora_sin_truncar` activos; `api_app` solo tiene `INSERT` y `SELECT`. Como dueño y con `ROLLBACK`, `UPDATE`, `DELETE` y `TRUNCATE`: los tres rechazados por `bitacora_solo_insercion()` |
| Entorno de `api` | Sin credenciales de administración; `JWT_SECRETO` está porque la API firma con él |
| Logs | 0 claves y 0 tokens en 662 líneas |
| Puertos en el servidor | Docker publica solo 80 y 443; además, 22 para SSH |
| Puertos desde internet (desde la PC) | 80 y 443 abiertos; 8000, 8001, 8002 y 5432 cerrados |
| SSH | Sin clave y sin `root` (cierra B8) |
| Renovación del certificado | `certbot renew --dry-run` con éxito |

**Sigue NO VERIFICADO:**

- El mismo intento como `api_app`: consta que no tiene esos permisos, no el intento (`COMANDOS-VPS.md` §4).
- La renovación real del certificado, hasta que toque.
- **Parte del flujo desde fuera del servidor.** El 15-dic, de 19:57 a 20:01, el humano hizo desde el S26 login, placa escrita y aviso simulado (informado por el PM). Faltan la bitácora del supervisor y la descarga completa del APK: T4.
- La captura de **rostro** en el APK de *release* (v3.12).
- El efecto de la distancia entre Miami y São Paulo: cada consulta a la base cruza esa red.

### v3.11 Encargos preparados (no empiezan hasta el aviso del PM)

**Nadie entra al VPS ni corre pruebas contra él sin aviso del PM.**

**DEV** (`scripts/`, `docs/despliegue/`, `infra/.env.example`, `informes/DEV-*.md`):

| # | Cambio | Se acepta cuando |
|---|---|---|
| D1 (B4) | `CERTBOT_EMAIL` y `DOMINIO` se leen sin cortar el script si falta la línea | Sin `CERTBOT_EMAIL`, sigue y registra sin correo. Sin `DOMINIO`, termina con error y muestra "Falta DOMINIO en infra/.env" |
| D2 (B5) | El script remoto no comparte la entrada estándar con `docker compose`: siempre va como archivo temporal, como ya hace `-CargarUsuarios`, o cada `run` y `exec` lleva `</dev/null`. La petición de la credencial sigue funcionando | Con un `docker` falso que consume la entrada estándar, el script llega al paso 6 con y sin `-CargarUsuarios` |
| D3 | "Despliegue terminado" solo sale si el remoto llegó al final | Si el remoto se corta antes del paso 6, el comando termina con error |
| D4 | Manual §1 y §2: región, B8, B9, clonado por `https`, *swap* y límite de logs. `LLAVE-SSH.md` §3: la deploy key pasa a opcional, solo si el repositorio es privado | Los pasos se pueden seguir como `root` y como `deploy`, sin `sudo` |
| D5 | Manual §4 y §5: consulta A, SQL B y C, consulta D, Data API, claves hexadecimales, `?sslmode=require`, `CERTBOT_EMAIL` siempre presente y las variables de motor y captura | Coincide con v3.3 y v3.4 |
| D6 | Manual §6: plan B con la IP y el despliegue paso a paso que usó el PM. Base: `c.sh`, `sql.sh`, `configurar.sh`, `usuarios.sh` y `humo.py`, que entregó el PM fuera del repositorio y el LEAD revisó (sin secretos, IP ni dominio). Si se versionan en `scripts/`: el dominio se **pide** en vez de quedar como `<DOMINIO>` literal en `configurar.sh`, `usuarios.sh` no muestra las claves salvo que se pida, y se quitan los "avisa en el chat". **`SIM_FOTOS_LLAVE` y `CAPTURA_LLAVE` (v3.13):** se generan las dos, de 32 bytes en base64, si faltan o están vacías, y **nunca se reemplazan si ya tienen valor**; no se muestran. `humo.py` es solo referencia para el TESTER (T3) | Sin IP, dominio ni claves; `bash -n` sin errores. Con un `.env` de prueba: si faltan, las crea; en una segunda corrida quedan idénticas |
| D7 (v3.13) | `infra/docker-compose.vps.yml`: `SIM_FOTOS_DIR: ""` en `simuladores`. Así cada despliegue conserva la galería sin depender de un tercer archivo, y `desplegar.ps1` no cambia por esto | Con los dos compose del repositorio, `docker compose config` muestra `SIM_FOTOS_DIR` vacío. En local no cambia nada |
| D8 (v3.13) | Manual §5 y §6: con rostro, `SIM_FOTOS_LLAVE` y `CAPTURA_LLAVE` son **obligatorias y fijas**; cómo cargar la galería sintética y cómo comprobar que sigue después de desplegar | Sin valores; aclara que ninguna foto real va al servidor |

D1 a D3 se prueban en la PC, sin el VPS.

**TESTER** (`services/api/tests/`, `pruebas/`, `informes/TESTER-*.md`):

| # | Trabajo | Nota |
|---|---|---|
| T1 | Pruebas de D1 a D3, en rojo antes del cambio del DEV | Con un `docker` falso; sin VPS |
| T2 | Corregir `pruebas/despliegue/COMANDOS-VPS.md` | §2: faltan `motor` y `certbot`. §6: `cargar-usuarios` necesita la credencial por teclado. §7: `deploy` no tiene `sudo`. §9: el servicio `certbot` tiene otro *entrypoint*; el comando es `$C run --rm --entrypoint certbot certbot renew --dry-run` |
| T3 | **Solo escribirla, sin correrla contra el VPS.** Agregar a `test_despliegue_vps.py` el aviso simulado: `201` y, repetido, `409` | Hoy tiene 21 casos y no cubre el aviso. Es el único hueco del alcance v3.1 |
| T3 bis (v3.13) | Pruebas locales de D7 y de las llaves de D6: (a) `SIM_FOTOS_DIR` vacío con los dos compose; (b) **persistencia:** cargar fotos sintéticas en un volumen propio, **recrear** el contenedor `simuladores` con `SIM_FOTOS_DIR` vacío y la misma llave, y comprobar que siguen las mismas fotos y la misma versión de galería; (c) las llaves no cambian en una segunda corrida | (a) en rojo antes de D7. Proyecto y volumen temporales: no tocar los volúmenes ni el `.env` existentes, y borrar solo lo creado por la prueba. Requiere turno de Docker. Sin VPS |
| T4 | Una corrida de `test_despliegue_vps.py`, sin `--integracion` | Variables en la sesión, puestas por el humano: `URL_VPS`, `CLAVE_USUARIOS_PRUEBA`, `DESCARGA_APK_USUARIO`, `DESCARGA_APK_CLAVE` y `APK_SHA256` |
| T5 | `COMANDOS-VPS.md`, quien el PM autorice | Cierra lo NO VERIFICADO de v3.10 |

**Cuidados de T4 y T5:**
- Cada corrida agrega registros a la bitácora, que no se pueden borrar. Una sola corrida; si sale un rojo, se avisa antes de repetir.
- **Espera el aviso del PM:** el humano y sus invitados están usando los mismos usuarios.
- Usar `--tb=short`. El arnés oculta las claves, pero **no** la dirección: la salida queda fuera del repositorio y el informe escribe `<DOMINIO>`.

**Orden (PM, 2026-12-15):** el 16-dic se envían D1 a D6 a DEV-A y T1 a T3 a TESTER, todo local. Primero T1, en rojo; después D1 a D3. Luego, revisión del LEAD. T4 y T5 esperan el aviso del PM; después, veredicto.

### v3.12 M-19: la cámara no capturaba en el APK de *release* (2026-12-15)

| Punto | Detalle |
|---|---|
| Síntoma | En el S26, con el APK publicado (`c75301a6`), el login funcionaba, pero la cámara no capturaba y la consulta no llegaba a la API |
| Causa | R8 quitó el constructor vacío de 4 clases que ML Kit crea por reflexión: `CommonComponentRegistrar`, `VisionCommonRegistrar`, `TextRegistrar` y `FaceRegistrar` |
| Por qué no se vio antes | En teléfono, ML Kit solo se había probado con APK de depuración, que no pasa por R8 |
| Arbitraje | **Se apartó el código** (configuración de R8). Faltaba además una prueba sobre el APK de *release* |
| Arreglo | DEV-A `3602967`: regla `-keep` para las clases que implementan `ComponentRegistrar`, con su constructor vacío |
| Prueba | TESTER `ebb8ee7`, `pruebas/datos/revisar_registradores_mlkit_apk.py`: rojo con `c75301a6`, verde con `ca8237dd`. El LEAD repitió los dos resultados |
| APK nuevo | `ca8237dd`: misma llave de firma, no depurable. El PM lo publica en el VPS |

**Placa: VERDE en el S23 con `ca8237dd`** (informado por el PM): lectura correcta a las 20:08:56 y consulta `con_requisitoria` en la base a las 20:09:10. **También en el S26:** el humano confirma que la cámara lee la placa con `ca8237dd` (vía PM, 2026-12-15).

**Rostro: NO VERIFICADO en *release*.** El humano omitió ese paso. El constructor de `FaceRegistrar` está en el APK, pero nadie capturó un rostro con él. Se prueba antes de habilitar rostro en el servidor, que el humano dejaba para más adelante (vía PM, 2026-12-15); lo habilitó esa misma noche (v3.13).

**Regla desde ahora:** antes de publicar un APK se corre `revisar_registradores_mlkit_apk.py` sobre ese archivo y se prueba la cámara en un teléfono con el APK de *release*.

### v3.13 Rostro en el VPS con galería sintética (2026-12-15)

**Humano vía PM:** rostro habilitado **solo** con los 18 sintéticos de SFHQ (`SIM-P-0001` a `SIM-P-0018`). Las 2 fotos reales **no** se subieron.

**Verificado por el PM con la API, desde el propio VPS:**

| Caso | Resultado |
|---|---|
| Motor | Listo, con 18 personas |
| `r2_candidato` | Candidato; el revisor ve captura y referencia y decide (`200`) |
| Captura después de decidir | `410` y 0 pendientes en la base |
| `r1_dos_rostros` | `captura_rechazada` |
| Agente en revisiones | `403` |

**Riesgo: un despliegue puede borrar la galería.**
- El compose base pone `SIM_FOTOS_DIR=/fotos-origen`. En el VPS esa carpeta no existe, y `fotos.py` borra del volumen todo lo que no esté en el origen.
- Hoy lo evita `galeria.yml`, un tercer compose que vive fuera del repositorio y que usa `c.sh`.
- **`desplegar.ps1` y los comandos del manual no lo incluyen: hasta que entre D7, no se usan contra el VPS.**
- **Llaves, confirmado por el PM (2026-12-15):** `SIM_FOTOS_LLAVE` y `CAPTURA_LLAVE` están en el `.env` del VPS, de 32 bytes, y `simuladores` usa la misma. Las puso un script aparte, no `configurar.sh`.
- **NO VERIFICADO:** que la galería siga al recrear `simuladores`. No se recreó después de cifrar; se prueba en local con D7 (T3 bis).
- Si la galería se borra, rostro responde `503`, no un negativo.
- Si `SIM_FOTOS_LLAVE` falta o cambia, las fotos guardadas no se pueden descifrar y la galería también queda vacía.

**Calidad de la captura: es lo acordado, no un defecto.** `r1_inclinado` y `r1_ojos_cerrados`, enviados directo a la API, dieron `sin_coincidencia`.

| Control | Dónde | Fuente |
|---|---|---|
| Ángulo, ojos abiertos y tamaño mínimo | **Solo en el teléfono** (ML Kit). No se envía nada | ADR-0004 §3 · CONTRATO-HU-05 §5 · TECH-DESIGN, criterio de HU-05 |
| Exactamente 1 rostro | Teléfono y servidor | ADR-0004 §3 |
| Nitidez y exposición | Servidor | ADR-0004 §3 · CONTRATO-HU-05 §1 (solo 4 códigos de rechazo) |

- **La regla 3 se cumple por la app, no por la API sola.** Quien llame a la API sin la app puede comparar una captura inclinada o con los ojos cerrados.
- Por eso la cámara de rostro en *release*, que sigue **NO VERIFICADA**, es el paso que falta: esos controles dependen de `FaceRegistrar` (M-19). Hay que ver en el teléfono "Mire de frente" y "Abra los ojos".
- **Brecha para producción:** repetir esos controles en el servidor. No entra en el MVP, porque el alcance está congelado; pasa al ARCH para el TECH-DESIGN.

### v3.14 Foto de P2 en la galería del VPS (aprobada y **cargada** el 2026-12-16)

> **Aprobada por el humano vía PM (2026-12-16)**, con el ensayo T6 (PRD `104ded0`). **Nada se carga hasta cumplir C1 a C5.** La carga la hace solo el PM.

**Ajuste de contrato.** Reemplaza lo que D8 y v3.13 dicen sobre fotos reales en el servidor:

> Ninguna foto real va al servidor, **con una sola excepción: una foto de P2**, integrante del equipo con consentimiento firmado, como `SIM-P-0020__1.jpg`. P1 (`SIM-P-0019`) y cualquier otra persona siguen fuera.

`SIM-P-0020` ya existe en la semilla, con nombre y requisitoria ficticios, y ya era el lugar de P2 (ENCARGO-HU-05, M-30). No hay que cambiar código.

**Condiciones, todas antes de cargar:**

| # | Condición | Quién |
|---|---|---|
| C1 | D7 y T3 bis en verde, con la revisión del LEAD | DEV, TESTER, LEAD |
| C2 | El consentimiento firmado de P2 cubre la nube **fuera del Perú**: la galería y la comparación en **Miami (Estados Unidos)**, y las capturas de P2 que den candidato, cifradas hasta 24 h en la base de **São Paulo (Brasil)**. También, que el revisor y quien asista a la demo vean su foto. **CUMPLIDA según el humano (vía PM, 2026-12-16):** tiene el consentimiento de P2 y, con esos tres puntos a la vista, confirma que no hace falta ampliarlo. El LEAD no vio el documento | Humano, vía PM |
| C3 | Foto nueva de P2, en la carpeta local de consentidas; nunca por chat, correo ni repositorio. **CUMPLIDA (2026-12-16)** | Humano |
| C4 | Foto procesada con el recorte de la app: un solo rostro y sin EXIF | TESTER, en local |
| C5 | Sin copias automáticas ni *snapshots* del VPS mientras la foto esté cargada; si existen, entran en el borrado | PM |

**Carga (la hace el PM):**

1. Anotar la versión de galería y las 18 personas de antes.
2. La carpeta de origen temporal lleva **las 19 fotos**. **El origen es un espejo: si solo tiene la de P2, el simulador borra las 18 sintéticas.**
3. Cargar con la misma `SIM_FOTOS_LLAVE` y comprobar 19 personas y una versión de galería nueva.
4. Volver a `SIM_FOTOS_DIR` vacío, borrar la carpeta de origen del VPS, recrear `simuladores` y comprobar las mismas 19 personas y la misma versión.
5. Probar el flujo: P2 da candidato, el revisor decide y la captura queda borrada (`410`). Los umbrales siguen **NO CALIBRADOS**: el resultado no mide precisión.

**Registro de la carga (2026-12-16, informada por el PM; el LEAD no entró al VPS):**

| Punto | Resultado |
|---|---|
| Condiciones | C1 a C5 cumplidas. C4: toma 2 de 3 (TESTER `75ded4d`, comprobada por el LEAD). Ojos abiertos: confirmado por el humano. C5: el proveedor no tiene respaldos ni *snapshots* activos, confirmado por el humano |
| Galería | De 18 a 19 personas, sin `SIM-P-0019`. Motor `listo` |
| Persistencia | La misma versión de galería después de recrear `simuladores` y `motor` |
| Copia temporal en el VPS | Borrada |
| Paso 5, el flujo con P2 en vivo | **NO VERIFICADO.** Falta la prueba del humano |

**Borrado al cierre (lo hace el PM; va al acta FR-10):**

1. Resolver o dejar vencer las revisiones de P2: cero capturas pendientes en la base.
2. Borrar `SIM-P-0020__1.jpg.enc` del volumen `fotos-galeria` y reiniciar `motor`, que guarda en memoria los datos del rostro.
3. Comprobar 18 personas y **la misma versión de galería del paso 1 de la carga**.
4. Borrar los *snapshots* y respaldos que la incluyan y las copias de la PC y del teléfono, también de la papelera.
5. Anotar fecha y hora, quién, qué, método y verificación.

**Plazo:** al terminar la validación y, a más tardar, al borrar el VPS (§8). Si P2 retira su consentimiento, se borra ese mismo día. La bitácora conserva solo el identificador `SIM-P-0020`, sin imagen, hasta borrar el ambiente.

**Ensayo T6 (TESTER, local, después de T3 bis):** repetir la carga y el borrado con una cara **sintética** en el lugar de `SIM-P-0020`. Debe pasar de 18 a 19 y volver a 18 con la versión inicial.

---

## Paquete de contexto

| Fuente | Por qué entra |
|---|---|
| ADR-0009 | VPS pequeño con docker compose, Supabase en la nube (Auth y Postgres, referencia São Paulo), secretos solo en variables del VPS. **v2:** su punto 1 (proxy) lo reemplaza el ADR-0018 y su punto 4 (EAS) el ADR-0017 |
| **ADR-0018 (v2)** (`docs/arch/adrs/0018-proxy-nginx.md`) | NGINX con la misma regla (`/v1/` → `api:8000`, 404 al resto), `certbot` en un contenedor aparte en el VPS, CA local generada por un script de `infra/`, la configuración que Caddy daba por defecto (cuerpo máximo, TLS, cabeceras, registro sin `Authorization`) y la ruta protegida del APK (punto 5) |
| **ADR-0017 (v2)** | APK firmado en la máquina del proyecto, sin EAS; la llave de firma es un secreto fuera del repositorio; el APK de la demo sin `debug-overrides` |
| **CONTRATO-MIGRACION-FLUTTER v1.5 (v2.1)** | `--dart-define=API_URL`, `applicationId` `pe.prototipo.movilbuscador`, release no depurable y llave de firma fuera del repositorio (§6). **v1.5:** la app usa `ok_http`, así que rige el `network_security_config`: el release confía **solo** en las CA del sistema (Let's Encrypt sirve) y el de depuración, además, en la CA de usuario (la CA local de NGINX) |
| ADR-0005 y CONTRATO-HU-07 v5 | La API se conecta como `api_app` (solo `INSERT` y `SELECT` en `bitacora`, más el trigger), **nunca** con `service_role` |
| ADR-0012 y CONTRATO-HU-07 v2 | Alembic con SQL explícito; migración con `MIGRACION_DATABASE_URL` (rol dueño) |
| ADR-0003 y CONTRATO-HU-01 v6 | Supabase Auth; carga de los usuarios sintéticos con `python -m app.cargar_usuarios`; la clave solo en `CLAVE_USUARIOS_PRUEBA` |
| ADR-0006 y CONTRATO-HU-08 v4 | `simuladores` solo en la red interna; datos sintéticos `ZZ` / `SIM-` |
| ADR-0008 | Al cierre se borra todo el ambiente y se firma un acta de eliminación |
| ADR-0010 | Solo en línea; Android primero; iOS no se distribuye |
| `docs/contratos/PENDIENTES.md` › Despliegue | Dos tareas **obligatorias**: `api_app` en el Supabase de la nube, y que la clave no quede en los logs del proxy del VPS |
| CONTRATO-HU-01 §5, CONTRATO-HU-04 v6 §8 | La clave no aparece en logs; el build de release no confía en certificados del usuario; la CA local del proxy para el teléfono de pruebas |
| Fase A de la v1 en `despliegue-01` | `infra/docker-compose.vps.yml`, `scripts/desplegar.ps1`, `docs/despliegue/` y las pruebas del TESTER contra el VPS, que se reutilizan |

## Interfaz observable

1. **URL pública** `https://<DOMINIO>`, servida por **NGINX** (**v2**) con un certificado de Let's Encrypt. Expone solo `/v1/*` y `/descargas/movil-buscador.apk` (**v2**).
2. **El VPS:** puertos abiertos hacia internet y contenedores en marcha.
3. **El APK de release de Flutter** (**v2**), descargable con usuario y clave desde `https://<DOMINIO>/descargas/movil-buscador.apk`.
4. **El proxy local** del compose de desarrollo (**v2**): el mismo NGINX, con la CA local.
5. **Documentos:** la guía para probadores y el manual de despliegue.
6. **Comandos de despliegue** (§6).

## Comportamiento

### 1. Servicios en el VPS

| Caso | Salida esperada | Origen |
|---|---|---|
| Servicios | En el VPS corren `api`, `simuladores`, `proxy` (**NGINX**, imagen oficial `nginx` con versión estable fijada por el DEV) y `certbot` (**v2**), con `infra/docker-compose.yml` más `infra/docker-compose.vps.yml`, que **quita** `db` y `auth`. **No** se usa `docker-compose.fotos.yml` | ADR-0009 §1 y §2, ADR-0018 §1 y §2, ADR-0008 |
| El servicio se sigue llamando `proxy` | Para que `docker compose logs proxy` y las pruebas existentes sigan valiendo | ADR-0018 §4 · **v2** |
| Puertos | Desde internet solo responden **22** (SSH, solo con llave), **80** y **443**. `8000`, `8001` y `5432` no responden. `certbot` no publica puertos | ADR-0009 §1, ADR-0006 |
| Salud | `GET https://<DOMINIO>/v1/salud` → `200` con `"bd":"ok"` y `"simuladores":"ok"` | CONTRATO-HU-08 §8, Sprint 0 |
| Solo `/v1/*` y el APK | `GET https://<DOMINIO>/openapi.json`, `GET https://<DOMINIO>/` y cualquier otra ruta fuera de `/v1/` y de `/descargas/movil-buscador.apk` → `404` | ADR-0018 §1 y §5 · **v2** |
| Mismo comportamiento | Los contratos vigentes en `main` se cumplen igual en el VPS: HU-08 v4, HU-01 v6, HU-02 v4, HU-03 v5, HU-07 v5 y HU-04 **v7** (**v2.1**) | ADR-0009 ("lo que se entrega es lo que se probó") |

### 2. NGINX: TLS, certificados y configuración (v2)

| Caso | Salida esperada | Origen |
|---|---|---|
| Certificado del VPS | Lo emite **Let's Encrypt** con `certbot` en modo *webroot* sobre el puerto 80, y se renueva solo (renovación programada y recarga de NGINX). El certificado vive en un volumen, **nunca** en el repositorio | ADR-0018 §2 |
| Android lo acepta | El APK de release llega a la API **sin instalar ningún certificado** en el teléfono | Encargo v1, CONTRATO-HU-04 v6 §8 |
| Verificación desde afuera | Un cliente con las CA del sistema (por ejemplo, `python` con `ssl.create_default_context()`) conecta a `https://<DOMINIO>/v1/salud` sin desactivar la verificación | Encargo v1 |
| HTTP → HTTPS | `http://<DOMINIO>/v1/salud` responde con una redirección (`301` o `308`) a `https://`. La única excepción es `/.well-known/acme-challenge/` (para `certbot`) | ADR-0018 §3 |
| Solo TLS 1.2 y 1.3 | Un cliente que fuerza TLS 1.0 o 1.1 no completa el saludo | ADR-0018 §3 |
| Cabeceras de seguridad | Toda respuesta por HTTPS lleva `Strict-Transport-Security` y `X-Content-Type-Options: nosniff` | ADR-0018 §3 |
| Cabeceras hacia la API | NGINX pasa `X-Forwarded-For` y `X-Forwarded-Proto`. La API sigue respondiendo igual (las pruebas de la API no cambian) | ADR-0018 §3 |
| Cuerpo máximo | `client_max_body_size 5m` (provisional, ADR-0011): un `POST` a `/v1/…` con un cuerpo de más de 5 MB recibe `413` del proxy; uno de menos llega a la API | ADR-0018 §3 |
| Registro sin secretos | El registro de acceso usa un formato sin cuerpo y sin la cabecera `Authorization`. La prueba `test_la_clave_no_queda_en_los_logs_del_proxy` sigue igual, ahora sobre NGINX | ADR-0018 §3 y §4, CONTRATO-HU-01 §5 |
| Local | En el compose de desarrollo, el mismo `proxy` NGINX con una **CA local** generada por un script de `infra/` la primera vez que se arranca, fuera del repositorio. Reemplaza a la CA interna de Caddy en los pasos del teléfono (CONTRATO-HU-04 v6 §8). Los puertos siguen en `PROXY_PUERTO_HTTP` y `PROXY_PUERTO_HTTPS` | ADR-0018 §2 |
| Caddy desaparece | `infra/Caddyfile` ya no existe y ningún compose usa la imagen `caddy` | ADR-0018 (reemplaza) |

### 3. Base de datos y Auth en Supabase (obligatorio, `PENDIENTES.md`; sin cambios)

| Caso | Salida esperada | Origen |
|---|---|---|
| Migraciones | Las migraciones de Alembic corren contra el Postgres de Supabase con `MIGRACION_DATABASE_URL` (rol dueño): dejan `bitacora`, `consulta` y los demás objetos, el rol `api_app` con solo `INSERT` y `SELECT` sobre `bitacora`, y el trigger de solo inserción. El esquema `auth` de Supabase no se toca | ADR-0012, CONTRATO-HU-07 v2 §1 |
| La API usa `api_app` | En `pg_stat_activity`, las conexiones de la API usan `usename = api_app`. **Nunca** `service_role` ni `postgres` | ADR-0005, `PENDIENTES.md` (obligatorio) |
| Solo inserción en la nube | Como `api_app` y como dueño, `UPDATE`, `DELETE` y `TRUNCATE` sobre `bitacora` fallan (mensaje del trigger: `bitacora es de solo insercion`) | CONTRATO-HU-07 §1 |
| Auth | La API usa Supabase Auth del proyecto (`AUTH_URL=https://<proyecto>.supabase.co/auth/v1`, `AUTH_APIKEY` con la clave pública) | ADR-0003, `.env.example` |
| Usuarios | `python -m app.cargar_usuarios` deja en Supabase Auth a `agente1`, `agente2`, `revisor1`, `supervisor1` e `inactivo1`, con la clave de `CLAVE_USUARIOS_PRUEBA` del VPS | CONTRATO-HU-01 §6 |
| Credencial de administración solo para la carga | La credencial de administración de Auth se pasa **solo** a `cargar_usuarios`, al correrlo. `docker compose exec api printenv` no muestra ningún secreto de administración ni de `service_role` | ADR-0005 · decisión 1 (v1) |

### 4. Secretos y datos

| Caso | Salida esperada | Origen |
|---|---|---|
| Secretos fuera del repositorio | Los secretos viven solo en el `.env` del VPS (fuera del repositorio, con permisos `600`). Son: `DATABASE_URL`, `API_APP_CLAVE`, `MIGRACION_DATABASE_URL`, `AUTH_APIKEY`, la credencial de administración de Auth, `JWT_SECRETO`, `CLAVE_USUARIOS_PRUEBA`, `SIM_FOTOS_LLAVE` y, **v2**, `DESCARGA_APK_CLAVE`. La **llave de firma del APK** vive solo en la máquina del proyecto (**v2**). `git ls-files` y `git log -p` de la rama no muestran ninguno | ADR-0009 §5, ADR-0017, ADR-0018 §5, regla 8 |
| La clave no queda en los logs del proxy del VPS | Después de un login desde el APK, `docker compose logs proxy` y los logs de `api` en el VPS no contienen la clave | `PENDIENTES.md` (obligatorio), CONTRATO-HU-01 §5 |
| Solo datos sintéticos | Simuladores con la semilla sintética (`ZZ`, `SIM-`), sin fotos de rostro hasta HU-05. Ningún dato real de ciudadanos | ADR-0008, regla 8 |
| Sin datos en el teléfono | El APK guarda solo el token en el almacenamiento seguro, como en HU-01 v6 | ADR-0013 |

### 5. APK para probadores: descarga protegida (v2; reemplaza el perfil `preview` de EAS)

| Caso | Salida esperada | Origen |
|---|---|---|
| Build | `flutter build apk --release --dart-define=API_URL=https://<DOMINIO>` en la máquina del proyecto, firmado con la llave de firma fuera del repositorio (CONTRATO-MIGRACION-FLUTTER §6) | ADR-0017, ADR-0018 §5 |
| No es de depuración | El APK no es depurable y no confía en certificados del usuario: `aapt dump badging` (o `apkanalyzer`) no muestra `application-debuggable` | ADR-0018 §5, CONTRATO-HU-04 v6 §8 |
| Ruta exacta | `location = /descargas/movil-buscador.apk` sirve **un solo archivo** desde un volumen de **solo lectura** del contenedor `proxy`, sin listar el directorio (`autoindex off`) | ADR-0018 §5 |
| Sin credencial | `GET https://<DOMINIO>/descargas/movil-buscador.apk` sin usuario y clave → `401` con `WWW-Authenticate: Basic` | ADR-0018 §5 y consecuencias |
| Credencial incorrecta | Usuario o clave equivocados → `401` | ADR-0018 §5 |
| Con credencial | Con `DESCARGA_APK_USUARIO` y `DESCARGA_APK_CLAVE` → `200` y el cuerpo es **exactamente** el APK publicado (el mismo SHA-256 que el archivo copiado al volumen) | ADR-0018 consecuencias |
| Otras rutas | `/descargas/`, `/descargas/otro.apk`, `/descargas/movil-buscador.apk/` y cualquier otra bajo `/descargas/` → `404` (también con credencial) | ADR-0018 §5 |
| Solo por HTTPS | `http://<DOMINIO>/descargas/movil-buscador.apk` redirige a `https://` antes de pedir la credencial; la clave nunca viaja por HTTP | ADR-0018 §5 |
| La clave no queda en los logs | Después de una descarga con credencial, `docker compose logs proxy` no contiene la clave ni la cabecera `Authorization` | ADR-0018 consecuencias |
| `htpasswd` | El archivo de claves se genera **en el VPS** desde `DESCARGA_APK_USUARIO` y `DESCARGA_APK_CLAVE` al arrancar o al desplegar, con **un solo usuario y una sola clave para todos los probadores** (respuesta 4 de la v2); nunca va al repositorio. La clave se reparte por un canal aparte, nunca junto con el enlace | ADR-0018 §5 · DECISIÓN PROPUESTA 5 |
| El APK no se versiona | `git ls-files` no muestra ningún `.apk` ni `.aab`, y `.gitignore` los excluye | ADR-0018 §5, regla 8 |
| Funciona sin cable | En el S23 Ultra, **después de desinstalar** la app de Expo, descargado desde la ruta con la credencial e instalado, sin USB: login con `agente1`, `ZZA-101` con motivo → "TIENE REQUISITORIA", `ZZB-201` → sin requisitoria, `ZZZ-999` → placa no registrada; 📷 lee una placa impresa; `supervisor1` → BIT-01 con esas consultas | Encargo v1 (prueba del humano), HU-04 |

### 6. Volver a desplegar con un comando

| Caso | Salida esperada | Origen |
|---|---|---|
| Servidor | `scripts/desplegar.ps1 <rama o commit>` entra al VPS por SSH, trae el código desde `origin`, reconstruye y reinicia `api`, `simuladores`, `proxy` y `certbot`, y aplica las migraciones. Al terminar, `GET /v1/salud` responde `200`. **No copia ningún secreto** | Encargo v1, decisión 4 (v1) |
| App (**v2**) | `scripts/publicar-apk.ps1` compila el APK de release (§5), lo copia al volumen del `proxy` en el VPS por SSH y muestra su SHA-256. No copia la llave de firma ni la credencial | ADR-0018 §5 ("el DEV lo copia al volumen del VPS en cada build") · DECISIÓN PROPUESTA 6 |
| Idempotente | Correr los dos comandos dos veces seguidas no rompe nada ni duplica usuarios | CONTRATO-HU-01 §6 |
| Sin EAS (**v2**, **v2.1**) | `apps/movil/eas.json` y el perfil `preview` de la fase A **no existen** en la rama. **v2.1:** la migración no lo quitó, porque el archivo solo estaba en `despliegue-01` (`fb2eef2`) y sobrevivió al rebase. Lo **borra el DEV** en este ciclo (única excepción en `apps/movil/`, ver Rutas). Tampoco queda ninguna mención de EAS en `docs/despliegue/`: `grep -rniw "eas" apps/movil docs/despliegue` vacío. **v2.2:** se verifica con `git grep -niw eas -- apps/movil docs/despliegue`, sin coincidencias salvo `apps/movil/test/repositorio_test.dart`, que comprueba que `eas.json` no existe. El DEV borra la carpeta local sin versionar `apps/movil/node_modules` (restos de Expo) | ADR-0017 · hallazgo del rebase (2026-11-25) |

### 7. Documentos

| Documento | Contenido | Origen |
|---|---|---|
| **Guía corta para probadores** (español simple, 1 o 2 páginas; **v2**) | 1. Si tiene instalada una versión anterior de "Movil Buscador", **desinstalarla** primero. 2. Abrir `https://<DOMINIO>/descargas/movil-buscador.apk` en el celular Android y escribir el usuario y la clave **de la descarga**, que le da el responsable del demo por otro canal. 3. Permitir la instalación desde esa fuente (Samsung con Android 16, y una nota genérica para otros Android). 4. Abrir "Movil Buscador". 5. Los usuarios de prueba de la app (`agente1`, `revisor1`, `supervisor1`), **sin la clave**. 6. Qué probar: las placas `ZZA-101`, `ZZB-201` y `ZZZ-999` con un motivo, la lectura con la cámara de una placa impresa de prueba y la bitácora con `supervisor1`. 7. Qué **no** esperar todavía: rostro (HU-05). 8. El aviso de telemetría de ML Kit (anexo del BA, M-2 de la v1). 9. Que todos los datos son ficticios. 10. Cómo desinstalar la app | Encargo v1, ADR-0018 §5 |
| **Pasos para el dominio** | Sin cambios (v1) | Respuesta 2 del humano (v1) |
| **Manual de despliegue** (**v2**) | Lo de la v1 más: NGINX y `certbot` (emisión, renovación, qué hacer si falla), la CA local, cómo compilar y firmar el APK, `scripts/publicar-apk.ps1`, cómo cambiar la credencial de la descarga si se filtra, y cómo quitar la ruta | ADR-0009 §3, ADR-0018 |

### 8. Borrado al cierre (acta de eliminación)

Se agrega a `PENDIENTES.md` y al acta de eliminación (ADR-0008):
- borrar el VPS, con sus discos y snapshots (incluidos los certificados de Let's Encrypt y el APK del volumen);
- borrar el proyecto de Supabase, con sus respaldos;
- **v2:** quitar la ruta `/descargas/movil-buscador.apk`, el archivo y la credencial `DESCARGA_APK_*`, al terminar la validación y a más tardar en el acta (ADR-0018 §5);
- **v2:** borrar la llave de firma del APK y la CA local del proxy (y pedir que se quite del teléfono de pruebas);
- **v2.1:** la CA de Caddy de la migración (`C:\Willy\Trabajo\MININTER\ca-local\` y la CA de usuario del S23) se quita **en este ciclo**, cuando el S23 pase a la CA de NGINX, y queda anotado en el acta;
- borrar los builds y el proyecto de EAS de la etapa Expo (por ejemplo `a3380e39`), o como mínimo sus enlaces internos;
- borrar el registro DNS del subdominio;
- pedir a los probadores que desinstalen la app.

## Nombres que no se negocian

| Tipo | Valor exacto |
|---|---|
| URL | `https://<DOMINIO>/v1/*` · `https://<DOMINIO>/descargas/movil-buscador.apk` (**v2**) |
| Servicios en el VPS | `api`, `simuladores`, `proxy` (NGINX), `certbot` (**v2**; sin `db` ni `auth`) |
| Rol de la API | `api_app` |
| Variables | Las de `infra/.env.example`, más `DESCARGA_APK_USUARIO`, `DESCARGA_APK_CLAVE` (**v2**) y `DESCARGA_APK_DIR` (**v2.1, anotación**: carpeta del anfitrión que se monta de solo lectura en el `proxy` y que contiene exactamente `movil-buscador.apk`; relativa a `infra/` o absoluta; en local, fuera del repositorio o ignorada por `.gitignore`) y la credencial de administración de Auth solo para la carga |
| Comandos | `scripts/desplegar.ps1` · `scripts/publicar-apk.ps1` (**v2**) |
| ID de la aplicación (`applicationId`) | `pe.prototipo.movilbuscador` · "Movil Buscador" |
| Usuarios | `agente1` · `agente2` · `revisor1` · `supervisor1` · `inactivo1` |
| Placas del demo | `ZZA-101` · `ZZB-201` · `ZZZ-999` |

## Qué prueba quién y dónde

| Parte | Quién | Dónde |
|---|---|---|
| NGINX en local (**v2**): `404` fuera de `/v1/` y del APK, redirección a HTTPS, TLS 1.2 y 1.3, cabeceras, `413` sobre 5 MB, la clave fuera de los logs, la ruta del APK (`401`, `200` con el SHA-256, `404` en el resto de `/descargas/`) con un **archivo de prueba** (no un APK real) en el volumen | TESTER | Compose local, en `services/api/tests/` |
| Puertos, certificado, `/v1/salud`, `404` fuera de `/v1/*` y la ruta del APK | TESTER | Desde esta PC contra `https://<DOMINIO>`. Pruebas que se omiten si no está `URL_VPS` (la fase A ya las tiene para `/v1`) |
| Flujo de API: login, consulta de las 3 placas, bitácora del supervisor, `403` por rol | TESTER | Desde esta PC contra el VPS, con `CLAVE_USUARIOS_PRUEBA` y `DESCARGA_APK_CLAVE` leídas del entorno local y nunca escritas |
| `api_app` en `pg_stat_activity`, trigger, `printenv` sin secretos de administración, la clave fuera de los logs del proxy, renovación de `certbot` en seco (`certbot renew --dry-run`) | TESTER con SSH (respuesta 5 de la v1) | En el VPS |
| APK no depurable | TESTER | Sobre el APK descargado de la ruta |
| Instalación por descarga y el paso a paso en el S23 Ultra, sin cable | **Humano** | Su teléfono |
| Regresión | TESTER | Las suites de siempre en local, ahora con NGINX en el compose, incluidas `test_hu04_sin_cache.py` por el proxy y `test_la_clave_no_queda_en_los_logs_del_proxy` |
| Teléfono de pruebas con el NGINX local (**v2.1**) | TESTER (guion) y **humano** | El TESTER pasa a la CA local de NGINX los pasos de Caddy del guion `pruebas/datos/GUION-MIGRACION-FLUTTER-dispositivo.md`: exportar la CA, la CA de usuario y ver el error de TLS en el log del proxy. En el S23, con el APK de depuración de `main`, el humano quita la CA de Caddy, instala la de NGINX y hace un login con `agente1` contra el compose local. Va en la misma sesión que la prueba por descarga |

## Rutas de cada rol

| Rol | Rutas | Origen |
|---|---|---|
| DEV | `infra/` (NGINX, `certbot`, CA local, composes), `scripts/` (`desplegar.ps1`, `publicar-apk.ps1`), `docs/despliegue/`, **v2.1:** borrar `apps/movil/eas.json` (lo único que toca en `apps/movil/`), `services/api/` (solo si la API necesitara confiar en `X-Forwarded-*`; no se espera), `.gitignore` (solo agregar: `*.apk`, `*.aab`, certificados), `README.md` raíz, `informes/DEV-*.md` | AGENTS.md (`docs/despliegue/` en la fila del DEV desde la rama `migracion-flutter`: decisión 2 de la v1 y respuesta 3 de la v2) |
| TESTER | `services/api/tests/` (pruebas del proxy y contra el VPS; **v2.1:** también las referencias a Caddy de `test_despliegue_vps.py`), `pruebas/` (**v2.1:** el guion del teléfono con NGINX), `informes/TESTER-*.md` | AGENTS.md |

La app (`apps/movil/`) no se toca en este ciclo, **salvo el borrado de `apps/movil/eas.json` (v2.1)**: el APK sale del `main` con la migración (CONTRATO-MIGRACION-FLUTTER v1.5).

## Avisos de contexto

- **Supabase y `asyncpg`, llaves de Supabase, plan gratuito, usuarios compartidos:** siguen los avisos de la v1 (Session pooler en IPv4; adaptar solo la carga si el proyecto no tiene el secreto heredado; el plan gratuito se pausa; el bloqueo y la bitácora se comparten si varios usan `agente1`).
- **La credencial de la descarga se puede reenviar** (ADR-0018, riesgo aceptado): el APK tiene datos sintéticos y sin usuario de la app no consulta nada. Como es una sola para todos (respuesta 4), si se filtra se cambia `DESCARGA_APK_CLAVE`, se vuelve a desplegar y se reparte la nueva a todos los probadores.
- **`client_max_body_size` es provisional (5 MB)** y lo fija el ADR-0011 cuando llegue HU-05. Si se olvida, HU-05 recibe un `413` que la API no ve, y la app lo tiene que mostrar como error (regla 7).
- **Módulo ACME nativo de NGINX:** descartado por el ADR-0018 (se usa `certbot`), así que su NO VERIFICADO no aplica a este contrato.
- **Desinstalar la app de Expo:** el APK de Flutter tiene otra firma y no se instala encima.
- **Riesgo del cronograma:** si la migración se atrasa más de 2 días, la demo se hace con el último APK de Expo (DESPLIEGUE-01 v1, por EAS). Lo decide el humano.

## Decisiones propuestas (no venían en la tarea)

| # | Decisión | Por qué hace falta | Estado |
|---|---|---|---|
| 1 a 4 | Las de la v1 (credencial de administración solo para la carga, `docs/despliegue/` del DEV, VPS con `DOMINIO` real y SSH con llave, despliegue por SSH desde `origin`) | — | Aprobadas por el humano (vía PM, 2026-11-19) |
| 5 | La credencial de la descarga es **una sola** (un usuario y una clave para todos los probadores), entra por `DESCARGA_APK_USUARIO` y `DESCARGA_APK_CLAVE` en el `.env` del VPS, y el `htpasswd` se genera desde ahí. La clave se reparte por otro canal y nunca se versiona | El ADR-0018 dice "desde una variable de entorno" sin nombrarla. El TESTER y el DEV necesitan el mismo nombre | Aprobada por el humano (vía PM, 2026-11-24), con un solo usuario (respuesta 4) |
| 6 | El APK se compila y se sube con `scripts/publicar-apk.ps1` | El ADR-0018 dice que el DEV lo copia en cada build; un comando fijo lo hace repetible y comprobable | Aprobada por el humano (vía PM, 2026-11-24) |
| 7 | En local, la ruta del APK sirve un archivo de prueba que pone el TESTER en el volumen; el APK real solo existe en el VPS | Las pruebas de `401`, `200` y `404` no necesitan un APK real, y así no se compila uno en cada prueba | Aprobada por el humano (vía PM, 2026-11-24) |
| 8 | El compose local también pasa a NGINX (no solo el VPS) | Lo que se prueba en local tiene que ser lo que se despliega (ADR-0009). El ADR-0018 ya prevé la CA local | Aprobada por el humano (vía PM, 2026-11-24) |

## Fuera del contrato (decide el DEV)

- La versión estable de `nginx` y de `certbot`, la configuración exacta (archivos, `include`) y cómo se programa la renovación.
- El sistema operativo del VPS, el firewall y cómo se instala Docker; cómo entra el VPS al repositorio privado (por ejemplo, una *deploy key* de solo lectura, que nunca se versiona).
- Si el script de la CA local es PowerShell o bash, y dónde deja la CA (fuera del repositorio).

## Preguntas abiertas para el humano

Respuestas de la v1 (humano vía PM, 2026-11-19): VPS y Supabase los contrata el humano a más tardar el 2-dic; dominio comprado junto con el VPS; usuarios actuales para el 10-dic y la lista de probadores antes del 8-dic (**pendiente**); SSH con una llave dedicada; decisiones 1 a 4 aprobadas.

Nuevas en la v2:

Respuestas del humano a la v2 (vía PM, 2026-11-24):

1. **Rama:** `despliegue-01` se rebasa sobre `main` **después** del merge de la migración.
2. **Decisiones 5 a 8:** aprobadas (la 5, ajustada por la respuesta 4).
3. **`docs/despliegue/` en `AGENTS.md`:** el LEAD la agrega a la fila del DEV en la rama `migracion-flutter`, junto con el cambio de rutas.
4. **Credencial de la descarga:** **un solo usuario y una sola clave** para todos los probadores. La clave se reparte por otro canal y nunca se versiona. Si se filtra, se cambia para todos.

## Changelog

| Versión | Fecha | Cambio | Motivo | Aprobado por |
|---|---|---|---|---|
| v1 | 2026-11-19 | Versión inicial | Encargo PM → LEAD (despliegue temprano para el demo del 10-dic) | Humano (vía PM), 2026-11-19 |
| v2 | 2026-11-24 | NGINX en lugar de Caddy, con `certbot`, CA local, TLS, cabeceras, cuerpo máximo y registro sin `Authorization` (§1, §2); APK de Flutter descargable desde `/descargas/movil-buscador.apk` con usuario y clave, en lugar de EAS (§5); `scripts/publicar-apk.ps1` (§6); guía con la desinstalación de la app de Expo y la credencial de la descarga (§7); borrado de la ruta, la credencial, la llave de firma y la CA (§8); pruebas del proxy | ADR-0017 y ADR-0018 aceptados (decisiones del humano del 2026-11-24, 1 y 4) | Humano (vía PM), 2026-11-24, con las respuestas 1 a 4 (una sola credencial de descarga) |
| v2.1 | 2026-11-25 | Rama rebasada sobre `main` `7c81105`, con los commits nuevos de la fase A y el aviso de que subirla exige un push forzado autorizado. Paquete: MIGRACION-FLUTTER **v1.5** (`ok_http`: el release confía solo en las CA del sistema y el de depuración, además, en la CA de usuario). §1: HU-04 **v7**. §6: `apps/movil/eas.json` sobrevivió al rebase y lo borra el DEV; sin menciones de EAS en `docs/despliegue/`. Qué prueba quién: regresión con `test_hu04_sin_cache.py` por NGINX, y el teléfono de pruebas pasa de la CA de Caddy a la de NGINX (guion del TESTER y un login del humano). Rutas: el borrado de `eas.json` para el DEV, y las referencias a Caddy de `test_despliegue_vps.py` y el guion para el TESTER. §8: la CA de Caddy se quita en este ciclo | Rebase del 2026-11-25 sobre el merge de la migración (encargo PM → LEAD, aprobado por el humano): la v2 suponía que la migración borraba `eas.json` y citaba MIGRACION v1 y HU-04 v6 | Humano (vía PM), 2026-11-25 |
| v2.1 (anotación) | 2026-11-25 | Nombres: `DESCARGA_APK_DIR` es la carpeta del anfitrión montada de solo lectura en el `proxy`, con el archivo `movil-buscador.apk` adentro. Implementa la decisión 7 (ya aprobada) y no cambia el comportamiento | PREGUNTA TESTER de la M-3: el DEV y el TESTER necesitan el mismo nombre | — (decisión 7 aprobada, 2026-11-24) |
| v2.2 | 2026-11-25 | §6, "Sin EAS": la verificación pasa a `git grep -niw eas -- apps/movil docs/despliegue`, sin coincidencias salvo `repositorio_test.dart`, que comprueba que `eas.json` no existe. El DEV borra la carpeta local `apps/movil/node_modules`, que no está versionada. La intención no cambia | ENTREGA DEV B1 (`71b5ef0`): `grep -r` encontraba `node_modules` sin versionar y la prueba que verifica la ausencia de `eas.json` | Humano (vía PM), 2026-11-25 |
| v3 (propuesta) | 2026-12-15 | Sección nueva "v3": instalación mínima con la API en Java (Vultr, Supabase Free, `sslip.io`), alcance sin rostro, bloqueos con su arreglo, variables, orden de pasos y plan B del certificado | Encargo PM → LEAD (2026-12-15): el humano eligió VPS y quiere instalar | **Pendiente** |
| v3.1 | 2026-12-15 | Resultados de la instalación (v3.10) y encargos de DEV y TESTER (v3.11) | Aviso del PM: instalado en el VPS | **Por anotar** |
| v3.2 | 2026-12-15 | Estado exacto de la aprobación, comprobaciones del PM en el VPS y orden de los encargos | Respuesta del PM | **Sin OK expreso del humano** |
| v3.3 | 2026-12-15 | Puertos desde internet y base de D6 | Aviso del PM | **Sin OK expreso del humano** |
| v3.4 | 2026-12-15 | Corrección: el humo y la descarga del APK se hicieron desde dentro del VPS; el flujo completo desde fuera queda NO VERIFICADO. Rechazo real de las tres operaciones sobre la bitácora | Aviso del PM | **Sin OK expreso del humano** |
| v3.5 | 2026-12-15 | M-19: constructores de ML Kit quitados por R8, arreglo, prueba y regla antes de publicar (v3.12) | Rojo del humano en el S26 | **Sin OK expreso del humano** |
| v3.6 | 2026-12-15 | M-19: la cámara lee la placa también en el S26; rostro en el servidor, más adelante | Humano vía PM | **Sin OK expreso del humano** |
| v3.7 | 2026-12-15 | Rostro en el VPS con galería sintética, riesgo de borrado, D7, D8 y T3 bis; la calidad por ángulo y ojos es solo del teléfono, según lo acordado (v3.13) | Aviso del PM | **Sin OK expreso del humano** |
| v3.8 | 2026-12-15 | Llaves confirmadas en el VPS; D6 las genera sin reemplazarlas; persistencia al recrear, en T3 bis | Respuesta del PM | PM, como trabajo local; **sin OK expreso del humano** |
| v3.9 | 2026-12-16 | Inicio de D1 a D8 y T1 a T3 bis en local; nombres comunes de los scripts (ENCARGO, M-20); propuesta de la foto de P2, con condiciones, carga y borrado (v3.14) | Encargo del PM, decisiones del humano del 16-dic | Inicio de los encargos: humano vía PM. **v3.14: pendiente** |
| v3.15 | 2026-12-16 | v3.14 aprobada: P2 es la única excepción; C2 cumplida según el humano; C3 pendiente; ensayo T6 encargado (ENCARGO, M-20, adenda 2) | Decisión del humano | Humano vía PM, 2026-12-16 |
| v3.16 | 2026-12-16 | Registro de la carga de la foto de P2: C1 a C5 cumplidas y 19 personas. Falta la prueba con P2 en vivo | Carga hecha por el PM | Registro, sin cambio de reglas |
