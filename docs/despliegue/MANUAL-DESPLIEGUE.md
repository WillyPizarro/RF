# Manual de despliegue — Movil Buscador en un VPS (DESPLIEGUE-01)

Este manual explica cómo dejar la API de Movil Buscador corriendo en un VPS, con la base y Auth en
Supabase, y cómo generar el APK para los probadores.

- **Qué se despliega:** datos sintéticos. Ninguna foto real va al servidor, salvo una foto de una persona del equipo con consentimiento firmado, bajo el procedimiento del §6.5. Las llaves y las fotos quedan fuera del repositorio.
- **Arquitectura (ADR-0009):**
  - **VPS:** `api` (Java 21), `simuladores`, `motor`, `proxy` (**NGINX**) y `certbot`, con Docker Compose. Solo el `proxy` publica puertos de la aplicación, el 80 y el 443 (ADR-0018).
  - **Supabase en la nube:** Postgres y Auth.
  - **APK para los probadores:** el de release de Flutter, compilado y firmado en **esta PC** (la llave de firma no sale de aquí) y descargado desde `https://<DOMINIO>/descargas/movil-buscador.apk` con un usuario y una clave (§6.1).

Documentos relacionados:

- `DOMINIO.md`: comprar el dominio y crear el registro DNS.
- `LLAVE-SSH.md`: las llaves SSH.
- `GUIA-PROBADORES.md`: la guía que se reparte a los probadores.

---

## 1. Requisitos del VPS

- **Tamaño:** 2 vCPU, 4 GB de RAM y 40 GB de disco o más.
- **Región:** esta instalación usa Vultr Miami. Santiago solo ofrecía Windows al preparar el VPS. Supabase está en São Paulo.
- **Sistema:** **Ubuntu 24.04 LTS**.
- **Acceso:** solo con la llave SSH dedicada (`LLAVE-SSH.md`), **sin clave**.

## 2. Preparar el VPS (una sola vez)

Entre con el usuario que dio el proveedor (normalmente `root`) y la llave de despliegue:

```
ssh -i $HOME\.ssh\movil_vps root@<IP-del-VPS>
```

En el VPS, como `root`:

1. **Actualizar e instalar lo básico:**

   ```
   apt update && apt -y upgrade
   apt -y install git curl ufw openssl
   ```

2. **Instalar Docker** (motor oficial, con el plugin de compose):

   ```
   curl -fsSL https://get.docker.com | sh
   docker compose version
   ```

3. **Crear el usuario de despliegue** y darle la misma llave:

   ```
   adduser --disabled-password --gecos "" deploy
   usermod -aG docker deploy
   mkdir -p /home/deploy/.ssh
   cp ~/.ssh/authorized_keys /home/deploy/.ssh/
   chown -R deploy:deploy /home/deploy/.ssh && chmod 700 /home/deploy/.ssh && chmod 600 /home/deploy/.ssh/authorized_keys
   ```

4. **SSH solo con llave y sin acceso remoto de `root`.** Cree
   `/etc/ssh/sshd_config.d/00-movil.conf` para que sus opciones tengan prioridad sobre
   el archivo de la imagen de nube.

   ```
   PasswordAuthentication no
   KbdInteractiveAuthentication no
   PermitRootLogin no
   ```

   Compruebe con `sshd -t` y `sshd -T` que la configuración es válida y que
   `passwordauthentication`, `kbdinteractiveauthentication` y `permitrootlogin` quedan en `no`.
   Aplique con `systemctl reload ssh`. Mantenga abierta la sesión de `root` y compruebe el acceso
   desde otra terminal de la PC con `ssh -i $HOME\.ssh\movil_vps deploy@<IP-del-VPS>`.

5. **Firewall: solo 22, 80 y 443.**

   ```
   ufw default deny incoming
   ufw default allow outgoing
   ufw allow 22/tcp
   ufw allow 80/tcp
   ufw allow 443/tcp
   ufw enable
   ```

   Docker publica solo los puertos del `proxy` (80 y 443): `api` (8000), `simuladores` (8001) y la base no se publican. Si el proveedor tiene firewall propio, configure las mismas tres reglas allí.

6. **Carpeta del proyecto**, como `root`:

   ```
   install -d -o deploy -g deploy /opt/movil-buscador
   ```

7. **Carpeta de la descarga del APK**, como `root`. El `proxy` la monta en solo lectura.

   ```
   install -d -o deploy -g deploy /opt/movil-buscador-descargas
   ```

8. **Swap de 2 GB**, como `root`. Revise primero `swapon --show`. Si aún no hay swap ni existe
   `/swapfile`, cree el archivo y agregue la entrada en `/etc/fstab` una sola vez.

   ```bash
   fallocate -l 2G /swapfile
   chmod 600 /swapfile
   mkswap /swapfile
   swapon /swapfile
   printf '/swapfile none swap sw 0 0\n' >> /etc/fstab
   swapon --show
   ```

9. **Límite de logs de Docker**, como `root`. Incorpore estas opciones a
   `/etc/docker/daemon.json` y conserve las demás opciones que ya tenga el archivo.

   ```json
   {
     "log-driver": "json-file",
     "log-opts": { "max-size": "10m", "max-file": "3" }
   }
   ```

   Valide con `dockerd --validate --config-file /etc/docker/daemon.json` y aplique con
   `systemctl restart docker` antes de crear los contenedores.

10. **Clonar como `deploy`** desde la segunda sesión SSH.

    ```bash
    git clone https://github.com/<cuenta>/<repositorio>.git /opt/movil-buscador
    ```

    El repositorio es público. Reserve la *deploy key* de [LLAVE-SSH.md](LLAVE-SSH.md)
    §3 para un repositorio privado.

## 3. Dominio (DNS)

Esta instalación usa la IP del VPS con guiones seguida de `.sslip.io`. Si usa un dominio propio,
siga `DOMINIO.md`. El nombre debe resolver a la IP del VPS antes de pedir el certificado de
Let's Encrypt. La validación entra por el puerto 80.

## 4. Supabase

1. **Crear el proyecto.** En `supabase.com`, cree un proyecto nuevo.
   - **Región:** South America (São Paulo).
   - **Clave de la base:** use solo letras y números. Guárdela en su gestor de claves. Es la del rol `postgres`.
   - **Plan:** el gratuito alcanza para preparar; antes del demo pase a **Pro**, porque el gratuito se pausa tras unos días sin uso y entonces la API responde `503`.
2. **Conexión a la base: Session pooler.** Entre a **Connect › Session pooler**.
   - **Por qué este:** admite IPv4, usa el puerto 5432 y ofrece el modo sesión para Flyway. La conexión directa puede ser solo IPv6.
   - **Qué anotar:** el host (`aws-…pooler.supabase.com`) y la referencia del proyecto (`<ref>`).
3. **Auth.**
   - **Registro abierto:** en **Authentication › Sign In / Providers**, desactive **Allow new users to sign up**. Los usuarios los crea la carga.
   - **Acceso:** mantenga activo el ingreso por correo y clave.
   - **Confirmación de correo:** deje **Confirm email** como esté. La carga crea los usuarios ya confirmados.
4. **Claves (Project Settings › API Keys).**
   - **Publishable key** (o `anon`): va en `AUTH_APIKEY`. Es pública.
   - **Secret key** (`sb_secret_…`) o, en proyectos con claves heredadas, `service_role`: es la **credencial de administración**. Solo la usa la carga de usuarios (`AUTH_ADMIN_CLAVE`). **Nunca** va a la API en marcha ni a la app.
5. **Data API.** Desactívela en el panel antes de migrar. Postgres y Auth se usan por sus propias conexiones.
6. **SQL Editor.** Antes de migrar, ejecute la consulta A.

   ```sql
   select 'relacion' as tipo, relname::text as nombre from pg_class where relnamespace = 'public'::regnamespace
   union all select 'funcion', proname::text from pg_proc where pronamespace = 'public'::regnamespace
   union all select 'tipo', typname::text from pg_type where typnamespace = 'public'::regnamespace
   union all select 'disparador de evento', evtname || ' -> ' || evtfoid::regproc::text from pg_event_trigger;
   ```

   El proyecto debe tener `public` vacío para la primera migración. Los disparadores propios
   de Supabase pueden aparecer. Si encuentra objetos preexistentes en `public` o un disparador
   que llame a una función de `public`, deténgase y consulte antes de borrar. Ejecute el **SQL B**
   solo si aparecen exactamente el disparador `ensure_rls` y la función `public.rls_auto_enable()`,
   con el OK del humano.

   ```sql
   drop event trigger if exists ensure_rls;
   drop function if exists public.rls_auto_enable();
   ```

   Ejecute el **SQL C** antes de migrar, también si la consulta A no encontró objetos de la aplicación.

   ```sql
   alter default privileges for role postgres in schema public revoke all on tables from anon, authenticated;
   alter default privileges for role postgres in schema public revoke all on sequences from anon, authenticated;
   ```

7. **Después de migrar**, ejecute la consulta D. Debe devolver **cero filas**.

   ```sql
   select c.relname, c.relrowsecurity from pg_class c
   where c.relnamespace = 'public'::regnamespace and c.relkind = 'r'
     and (c.relrowsecurity or has_table_privilege('anon', c.oid, 'select,insert,update,delete')
          or has_table_privilege('authenticated', c.oid, 'select,insert,update,delete'));
   ```

## 5. El `.env` del VPS

Como `deploy`, cree `/opt/movil-buscador/infra/.env` con permisos `600`. Git ignora ese archivo.
Desde el repositorio, `bash scripts/vps/configurar.sh` pide el dominio, los datos de Supabase
y genera los secretos del VPS. Para crearlo a mano, ejecute:

```
umask 077
nano /opt/movil-buscador/infra/.env
chmod 600 /opt/movil-buscador/infra/.env
```

Variables (solo los **nombres**; los valores los pone el humano):

| Variable | Qué va |
|---|---|
| `DOMINIO` | Nombre del VPS. Para `sslip.io`, use la IP con guiones seguida de `.sslip.io`. |
| `DATABASE_URL` | `postgresql+asyncpg://api_app.<ref>:<API_APP_CLAVE>@<host-pooler>:5432/postgres?sslmode=require` |
| `API_APP_CLAVE` | Clave hexadecimal fijada una vez. Debe coincidir con la de `DATABASE_URL`. El pooler puede tardar en aceptar un cambio. |
| `MIGRACION_DATABASE_URL` | `postgresql+asyncpg://postgres.<ref>:<clave-de-la-base>@<host-pooler>:5432/postgres?sslmode=require` |
| `AUTH_URL` | `https://<ref>.supabase.co/auth/v1` |
| `AUTH_APIKEY` | la publishable key (o `anon`) |
| `JWT_SECRETO` | Secreto hexadecimal nuevo. |
| `CLAVE_USUARIOS_PRUEBA` | Clave hexadecimal nueva para los usuarios sintéticos del VPS. |
| `SIM_FOTOS_LLAVE` | Con rostro, obligatoria y fija. Cifra la galería sintética. |
| `CAPTURA_LLAVE` | Con rostro, obligatoria y fija. Cifra las capturas temporales. Puede quedar vacía en una instalación sin rostro. |
| `MOTOR_TIMEOUT_S`, `MOTOR_UMBRAL_ALTO`, `MOTOR_UMBRAL_BAJO`, `MOTOR_UMBRAL_VERSION` | Para rostro, use la configuración de `infra/.env.example`. |
| `CAPTURA_MAX_BYTES`, `CAPTURA_RETENCION_S`, `CAPTURA_PURGA_CADA_S` | Para rostro, use la configuración de `infra/.env.example`. |
| `SESION_INACTIVIDAD_S`, `TOKEN_ACCESO_VIGENCIA_S`, `BLOQUEO_INTENTOS`, `BLOQUEO_DURACION_S`, `FUENTE_TIMEOUT_S`, `PLACA_FORMATO_REGEX`, `PLACA_FORMATO_DESCRIPCION` | como en `infra/.env.example` |
| `CERTBOT_EMAIL` | La línea `CERTBOT_EMAIL=` debe estar siempre presente. Si está vacía, Certbot se registra sin correo. |
| `DESCARGA_APK_USUARIO` | el usuario de la descarga del APK, **uno solo para todos los probadores** |
| `DESCARGA_APK_CLAVE` | la clave de la descarga (larga, al azar). Se reparte por **otro canal**, nunca junto con el enlace |
| `DESCARGA_APK_DIR` | `/opt/movil-buscador-descargas` (la carpeta del paso 2.7) |

- **Puertos del proxy:** **no** ponga `PROXY_PUERTO_HTTP` ni `PROXY_PUERTO_HTTPS`. El proxy tiene que publicar 80 y 443.
- **Variables locales:** tampoco van `POSTGRES_*`, `AUTH_DB_CLAVE`, `AUTH_JWT_SECRETO` ni `SIM_FOTOS_ORIGEN`.
- **Credencial de administración:** `AUTH_ADMIN_CLAVE` se introduce por teclado al cargar usuarios, sin mostrarse. Nunca va al `.env`.
- **Claves hexadecimales:** para configurarlas a mano, ejecute `openssl rand -hex 24` por separado para cada valor y guárdelo dentro del VPS.
- **Llaves de rostro:** `bash scripts/vps/llaves-rostro.sh infra/.env` crea las que falten o estén vacías, con 32 bytes en base64 cada una. Conserve ambas después de cargar la galería. Cambiar `SIM_FOTOS_LLAVE` impide descifrar las fotos del volumen y cambiar `CAPTURA_LLAVE` impide abrir capturas pendientes.

## 6. Desplegar (y volver a desplegar)

Desde **esta PC**, en la carpeta del repositorio, con la llave cargada (`LLAVE-SSH.md`):

```
$env:MOVIL_VPS = "deploy@<IP-del-VPS>"
$env:MOVIL_VPS_LLAVE = "$HOME\.ssh\movil_vps"
.\scripts\desplegar.ps1 main -CargarUsuarios     # la primera vez
.\scripts\desplegar.ps1 main                     # las siguientes
```

El script entra por SSH y, en el VPS, hace esto:

1. `git fetch` y deja la carpeta en esa rama o commit, desde `origin`.
2. Construye las imágenes.
3. Aplica las migraciones con Flyway mediante `herramientas migrar` (rol dueño). Crea las tablas, el rol `api_app` con su clave y el trigger de solo inserción. No toca el esquema `auth` de Supabase.
4. Con `-CargarUsuarios`: crea o actualiza `agente1`, `agente2`, `revisor1`, `supervisor1` e `inactivo1`, y **pide la credencial de administración** por teclado (no se muestra ni se guarda).
5. `up -d --build` de `api`, `simuladores`, `motor`, `proxy` y `certbot`.
6. **La primera vez**, pide el certificado de Let's Encrypt con `certbot` (§6.2) y recarga NGINX.
7. Espera hasta que `https://<DOMINIO>/v1/salud` responda `200` (5 minutos como máximo).

No copia ningún secreto: usa el `.env` del VPS. Se puede correr dos veces seguidas, porque las
migraciones y la carga de usuarios son idempotentes.

**A mano en el VPS**, como `deploy`, en `/opt/movil-buscador`. Traiga la referencia
acordada con `git fetch origin` y `git checkout <referencia>`. Para desplegar `main`,
use `origin/main` como referencia.

Ejecute siempre `herramientas migrar` **antes de levantar `api`**. Si queda una migración
pendiente, la API del VPS no empieza a servir con el rol `api_app`.

```bash
C="bash scripts/vps/c.sh"
$C --profile herramientas build herramientas
$C --profile herramientas run --rm -T herramientas migrar </dev/null
```

Ejecute la consulta D del §4. Si devuelve filas, pare y revise los permisos. Puede ejecutar
consultas como dueño desde el VPS con `bash scripts/vps/sql.sh < <archivo.sql>`.
En la primera instalación, o si necesita actualizar los usuarios, ejecute
`bash scripts/vps/usuarios.sh` y pegue la credencial de administración de Auth cuando se
la pida. Use `--mostrar-claves` solo desde una terminal privada si necesita recuperar
las credenciales de los probadores.

```bash
$C up -d --build
$C ps
```

Si es la primera emisión, ejecute los pasos de §6.2. Luego compruebe la salud por HTTPS
según §7. Si falla un paso, guarde el mensaje y pare. Conserve tablas y volúmenes.

**Nunca** use `infra/docker-compose.fotos.yml` en el VPS. Antes de desplegar sobre una
galería existente, confirme que los dos compose dejan `SIM_FOTOS_DIR` vacío (§6.5).

### 6.1 APK para los probadores (descarga protegida)

**La llave de firma** vive solo en esta PC, fuera del repositorio
(`C:\Users\<usuario>\.movil-buscador-firma\`, con una copia ignorada por git en
`apps/movil/android/key.properties`; informe del DEV de la migración, §4). Sin ella, el APK de
release sale sin firmar y `publicar-apk.ps1` se detiene.

**Publicar** (compila, comprueba y copia al VPS):

```
$env:MOVIL_VPS = "deploy@<IP-del-VPS>"
$env:MOVIL_DOMINIO = "<DOMINIO>"
.\scripts\publicar-apk.ps1
```

El script:

1. corre `flutter build apk --release --dart-define=API_URL=https://<DOMINIO>`;
2. comprueba con `aapt dump badging` que el APK **no** sea depurable y que sea `pe.prototipo.movilbuscador`;
3. lo copia por SSH a `DESCARGA_APK_DIR/movil-buscador.apk` en el VPS (primero a un temporal y después lo renombra, así no corta una descarga en curso) y comprueba allá el mismo SHA-256;
4. muestra el **SHA-256**, para compararlo con el archivo que descargan los probadores.

No copia la llave de firma ni la credencial. Con `-SinCompilar` publica el último APK compilado.

**Repartir:** el enlace `https://<DOMINIO>/descargas/movil-buscador.apk` y `GUIA-PROBADORES.md` por un
canal; el **usuario y la clave de la descarga** por otro; la clave de los usuarios de la app, por un
canal privado aparte.

**Qué contiene el APK:** es de release, así que **no es depurable** y no confía en certificados del
usuario. Llega a la API con el certificado de Let's Encrypt, sin instalar nada en el teléfono.

**Si la credencial de la descarga se filtra:** cambie `DESCARGA_APK_CLAVE` en el `.env` del VPS,
vuelva a desplegar (`.\scripts\desplegar.ps1 main`: el `proxy` se recrea y regenera el `htpasswd`) y
reparta la clave nueva a todos los probadores. La anterior deja de servir en ese momento.

**Quitar la ruta** (al terminar la validación y, a más tardar, en el acta de eliminación): en el VPS,
`rm -f /opt/movil-buscador-descargas/movil-buscador.apk` (la ruta pasa a responder `404`); después
borre `DESCARGA_APK_USUARIO` y `DESCARGA_APK_CLAVE` del `.env` del VPS y vuelva a desplegar (sin
ellas, la ruta responde siempre `401`).

### 6.2 Certificado: NGINX y certbot

- **Emisión:** la primera vez, `desplegar.ps1` corre `certbot certonly --webroot` (modo *webroot*
  por el puerto 80; `certbot` no publica puertos). Mientras no hay certificado, NGINX arranca con
  uno provisional autofirmado de 30 días para poder responder el desafío.
- **Emisión a mano:** con `$C` definido en §6 y el nombre de `infra/.env` en `<DOMINIO>`,
  ejecute lo siguiente. Si configuró `CERTBOT_EMAIL`, sustituya
  `--register-unsafely-without-email` por `--email <correo>`.

  ```bash
  $C run --rm --entrypoint certbot certbot certonly --webroot -w /var/www/certbot \
    -d <DOMINIO> --agree-tos --non-interactive --register-unsafely-without-email
  $C exec -T proxy /usr/local/bin/movil-certificado-activo.sh --recargar
  ```
- **Renovación:** el servicio `certbot` corre `certbot renew` cada 12 horas (no hace nada si faltan
  más de 30 días para el vencimiento), y el `proxy` vuelve a cargar el certificado cada 6 horas.
  Prueba en seco: `$C run --rm --entrypoint certbot certbot renew --dry-run`.
- **Si falla:** revise que el nombre resuelva al VPS (`DOMINIO.md`), que el puerto 80 esté
  abierto (`ufw status`) y que el proxy de Cloudflare esté apagado; mire `$C logs certbot` y
  `$C logs proxy`. Haga un solo intento con `sslip.io`. Si Let's Encrypt responde `rateLimited`,
  pase al plan B.
- **Dónde vive:** en el volumen `letsencrypt` del VPS, **nunca** en el repositorio.

**Plan B con la IP del VPS.** Ponga la IP en `DOMINIO` en `infra/.env`, vuelva a levantar
el proxy y solicite un certificado de corta duración. El compose fija Certbot 5.10.

```bash
$C up -d proxy
$C run --rm --entrypoint certbot certbot certonly --webroot -w /var/www/certbot \
  --ip-address <IP> --preferred-profile shortlived \
  --register-unsafely-without-email --agree-tos --non-interactive
$C exec -T proxy /usr/local/bin/movil-certificado-activo.sh --recargar
```

El certificado dura unos seis días. Compruebe la renovación cada 12 horas y la recarga
de NGINX cada 6 horas. Compile el APK con `API_URL=https://<IP>` y compruebe
`https://<IP>/v1/salud`. Este plan sigue pendiente de verificación en el proyecto.

### 6.3 Proxy local y CA local (desarrollo)

En la PC, el mismo `proxy` NGINX genera al primer arranque una **CA local** propia (volumen
`proxy-certs`, fuera del repositorio) y el certificado de `localhost` firmado por ella. Para el
teléfono de pruebas, `.\infra\exportar-ca-local.ps1` copia la CA a
`C:\Willy\Trabajo\MININTER\ca-local-nginx\` y muestra su SHA-256.

Esa CA se instala como **CA de usuario** en el teléfono; solo la confía el APK de **depuración**
(`<debug-overrides>`), nunca el de release. La ruta de descarga en local sirve
`DESCARGA_APK_DIR/movil-buscador.apk` (por defecto `..\..\movil-buscador-descargas`, fuera del
repositorio), con la credencial del `infra/.env` local.

### 6.4 Preparar la ubicación de los teléfonos (O4)

Antes del demo, el responsable prepara cada teléfono de prueba. En **Ajustes › Ubicación**,
deje **encendida** la ubicación del teléfono. En **Servicios de ubicación**, apague estas tres
opciones:

- **Precisión de la ubicación de Google**.
- **Búsqueda de Wi-Fi**.
- **Búsqueda de Bluetooth**.

En producción, aplique estos ajustes mediante la gestión de dispositivos móviles (MDM).
La comprobación de O4 en el S23 mostró que `network` quedó deshabilitado, `fused` siguió
habilitado y la ubicación del teléfono quedó encendida (`location_mode=3`). Esa comprobación
midió el estado de los proveedores. El tráfico de ubicación queda pendiente de verificación.
[Informe DEV de HU-09, §6](../../informes/DEV-HU-09.md#6-m-37-proveedores-de-ubicación-del-s23-antes-y-después-de-o4-dumpsys-location-filtrado)

### 6.5 Cargar y comprobar la galería sintética

Para la carga base, use las caras sintéticas SFHQ aprobadas de `SIM-P-0001` a `SIM-P-0018`.
Prepare el lote completo en un directorio temporal privado fuera del
repositorio y nombre los archivos con el formato `<persona_id>__<n>.jpg` o
`<persona_id>__<n>.png`. Compruebe que estén las 18 personas antes de cargar. El cargador
cifra los archivos en el volumen y borra del volumen las entradas ausentes del origen.
Mantenga el origen solo durante la carga inicial.

Como `deploy`, con las dos llaves fijas del §5, las imágenes construidas y `$C` definido
como en §6, confirme primero que la configuración habitual muestra `SIM_FOTOS_DIR: ""`
bajo `simuladores`. Consulte solo esa salida para evitar mostrar las demás variables de Compose.

```bash
$C config --format json | python3 -c 'import json, sys; print(repr(json.load(sys.stdin)["services"]["simuladores"]["environment"]["SIM_FOTOS_DIR"]))'
```

Ejecute la carga inicial en el volumen de `simuladores`. Sustituya `/ruta/privada/galeria-sintetica`
por la ruta absoluta de la carpeta preparada. El montaje de origen es temporal y de solo lectura.

```bash
$C stop motor simuladores
$C run --rm --no-deps -T -e SIM_FOTOS_DIR=/fotos-origen \
  -v /ruta/privada/galeria-sintetica:/fotos-origen:ro simuladores python -c \
  'from app.datos import obtener_datos; from app.fotos import almacen_fotos, fotos_por_persona; print(len(fotos_por_persona(almacen_fotos.sincronizar(set(obtener_datos().personas)))))'
$C up -d simuladores motor
```

La carga debe informar 18 personas. Si devuelve otra cantidad o falla, revise el lote y
las llaves antes de habilitar las consultas de rostro. Retire la copia temporal del VPS
tras comprobar la carga.

Antes y después de cada despliegue, consulte la galería y la salud del motor en la red interna.

```bash
$C exec -T simuladores python -c 'from urllib.request import urlopen; print(urlopen("http://127.0.0.1:8001/galeria").read().decode())'
$C exec -T motor python -c 'from urllib.request import urlopen; print(urlopen("http://127.0.0.1:8002/salud").read().decode())'
```

Compare la lista de personas y fotos y la versión de galería. El motor debe indicar
`listo` con 18 personas y con la misma `version_galeria` después de desplegar. Conserve
el volumen de fotos y la llave. Si el motor queda en `sin_galeria`, revise la configuración
antes de repetir el despliegue. Una consulta facial válida sin galería responde
`503 MOTOR_NO_DISPONIBLE`.

**Única excepción de foto real.** El responsable del despliegue (PM) puede cargar una sola
foto de una persona del equipo como `SIM-P-0020__1.jpg`, una vez cumplidas estas condiciones.

1. D7 y T3 bis están en verde y revisados por el LEAD.
2. El consentimiento firmado cubre la galería y la comparación en Miami (Estados Unidos),
   las capturas candidatas cifradas hasta 24 h en São Paulo (Brasil) y que el revisor
   y quienes participen en la demo puedan ver la foto.
3. Se usa una foto nueva entregada en la carpeta local de consentidas, fuera del repositorio.
   La foto se mantiene fuera del chat y del correo.
4. La foto se procesa localmente con el recorte de la app, con un solo rostro y sin EXIF.
5. El PM desactiva las copias automáticas y los *snapshots* mientras la foto esté cargada.
   Cualquier copia que llegue a contener la foto se incluye en el borrado.

Para cargarla, el PM anota primero la lista de personas y fotos y la versión inicial.
Antes de cargar, comprueba los nombres de archivo de la carpeta temporal. Debe contener
**exactamente 19 fotos**, una por cada persona de `SIM-P-0001` a `SIM-P-0018` y
`SIM-P-0020__1.jpg`. `SIM-P-0019` corresponde a otra persona real sin autorización
para esta carga y debe quedar fuera. Use el comando de carga de esta sección con la misma
`SIM_FOTOS_LLAVE`. **El origen es un espejo. Una carpeta con solo `SIM-P-0020__1.jpg`
borra las 18 fotos sintéticas del volumen.** Compruebe en `/galeria` la lista exacta de
personas y fotos y confirme que la versión cambió.
Luego deja `SIM_FOTOS_DIR` vacío, borra la carpeta temporal del VPS y recrea
`simuladores` y `motor` con `$C up -d --force-recreate simuladores motor`. Comprueba
que siguen los mismos nombres de personas y fotos y la misma versión. En el flujo de prueba, la consulta
da candidato, el revisor decide y la consulta de la captura devuelve `410` tras la decisión.
Los umbrales del motor siguen sin calibrar.

Al terminar la validación, a más tardar al borrar el VPS, el PM ejecuta el borrado.
Si la persona retira su consentimiento, lo hace ese mismo día.

1. Resuelva o deje vencer las revisiones de `SIM-P-0020`. Compruebe cero capturas pendientes
   para esa persona en la base.
2. Con el origen vacío, borre solo `SIM-P-0020__1.jpg.enc` del volumen `fotos-galeria`
   y reinicie el motor para eliminar la copia en memoria.

   ```bash
   $C exec -T simuladores rm -- /datos/fotos/SIM-P-0020__1.jpg.enc
   $C restart motor
   ```

3. Compruebe las 18 personas y la misma versión de galería anotada antes de cargar la foto.
   Revise también la salud del motor reiniciado. La bitácora conserva solo la referencia
   `SIM-P-0020` hasta eliminar el ambiente.
4. Borre los *snapshots*, respaldos y copias que incluyan la foto en el VPS, la PC y el
   teléfono. Vacíe también la papelera correspondiente.
5. Registre en el acta FR-10 la fecha y hora, quién hizo el borrado, qué borró, el método
   y cómo comprobó el resultado.

## 7. Comprobar

Desde la PC:

```
curl.exe https://<DOMINIO>/v1/salud              # 200, con "bd":"ok" y "simuladores":"ok"
curl.exe -o NUL -w "%{http_code}" https://<DOMINIO>/openapi.json   # 404
```

En el VPS (como `deploy`):

```
$C ps                                             # api, simuladores, motor, proxy y certbot
$C exec api printenv | cut -d= -f1                # sin AUTH_ADMIN_CLAVE, AUTH_JWT_SECRETO, MIGRACION_DATABASE_URL ni CLAVE_USUARIOS_PRUEBA
```

La comprobación completa (`api_app` en `pg_stat_activity`, trigger, logs sin la clave) es del
TESTER (`informes/TESTER-DESPLIEGUE-01.md`).

## 8. Logs

En el VPS:

```
$C logs --tail 100 api          # API (JSON, con id_traza; nunca claves ni tokens)
$C logs --tail 100 proxy        # NGINX (acceso sin Authorization ni cuerpos; errores en nivel info)
$C logs --tail 100 certbot      # renovaciones del certificado
$C logs -f api                  # en vivo (Ctrl+C para salir)
```

Si `/v1/salud` responde `503`:

- con `"bd":"error"`: revise `DATABASE_URL` y que el proyecto de Supabase no esté **pausado** (plan gratuito);
- con `"simuladores":"error"`: revise `$C logs simuladores`.

## 9. Borrado al cierre del proyecto (acta de eliminación, ADR-0008)

1. **VPS:** elimínelo desde el panel del proveedor, **con sus discos, volúmenes y snapshots o respaldos**.
2. **Supabase:** en **Project Settings › General › Delete project**. Se borran la base, Auth y sus respaldos.
3. **Builds de la etapa Expo:** en `expo.dev`, borre los builds de la etapa anterior (por ejemplo `a3380e39`) o, como mínimo, desactive sus enlaces internos. Si ya no se usa, borre el proyecto.
4. **Descarga del APK:** borre `movil-buscador.apk` y la credencial `DESCARGA_APK_*`, si no se borraron antes (§6.1).
5. **Llave de firma y CA local:** borre la llave de firma del APK de esta PC (`.movil-buscador-firma` y `apps/movil/android/key.properties`) y la CA local del proxy (`docker volume rm movil-buscador_proxy-certs` y `C:\Willy\Trabajo\MININTER\ca-local-nginx\`), y pida que se quite la CA de usuario del teléfono de pruebas.
6. **DNS:** borre el registro `A` del subdominio (`DOMINIO.md`, paso 5).
7. **Llaves SSH:** borre la llave de despliegue de la PC y revoque la deploy key de GitHub si se creó para un repositorio privado (`LLAVE-SSH.md`, paso 4).
8. **Probadores:** pídales que desinstalen la app (`GUIA-PROBADORES.md`, sección 10).
9. **Registro:** anote la fecha de cada paso en el acta de eliminación.
