# Informe TESTER — DESPLIEGUE-01

**Contrato:** `docs/contratos/CONTRATO-DESPLIEGUE-01.md` **v2.1** (aprobado el 25-nov), con la anotación `1cb361a` (`DESCARGA_APK_DIR`).
**Encargo:** `docs/contratos/ENCARGO-DESPLIEGUE-01.md`, **M-3** (fase B1, sin VPS), y la sesión 1 del teléfono por la **M-5** y la **M-6** puntos 1 a 7 (`c237fcf`). Contrato v2.2 (`c2ceb02`) para la sesión.
**Rama:** `despliegue-01`, worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-despliegue`, rebasada sobre `main` `889a91b`.
**Estado:** sobre la ENTREGA DEV B1 (`71b5ef0`): **regresión local con NGINX 78 de 78 en verde**, con la regla de la imagen ajustada por la M-4 (se apartó la prueba, vuelta 1). Guion de las dos sesiones completo. **Sesión 1 del teléfono (§5): (a), (b), (c) y (e) VERDES** (la e.2 y la e.3, confirmadas por el humano vía PM); quedan pendientes el borrado del pcap del correo y la papelera de `Downloads\`; un incidente para el acta (el pcap por correo, M-6 p.7). No se miró el código del DEV (del `Dockerfile` solo se leen las líneas `FROM`, M-4).

La fase A (v1, `ef8917d`) dejó `test_despliegue_vps.py`, `test_compose_vps.py` y `pruebas/despliegue/COMANDOS-VPS.md` sin informe propio; quedan descritos aquí con sus cambios de la v2.1.

## 1. Qué hay (M-3, TESTER)

| Punto de la M-3 | Archivo | Qué cambió |
|---|---|---|
| 1. Pruebas de NGINX en local | `services/api/tests/test_proxy_nginx.py` (nuevo) | Ver la matriz §2 |
| 2. `test_despliegue_vps.py` | `services/api/tests/test_despliegue_vps.py` | De Caddy a NGINX; la ruta del APK (`401`, `200` con `APK_SHA256`, `404` en el resto de `/descargas/`); la redirección por HTTP también para la ruta del APK y sin pedir la credencial por HTTP; el APK descargado no es depurable (`aapt`). Se sigue omitiendo sin `URL_VPS` (comprobado: 21 omitidas) |
| 2 bis. Compose del VPS | `services/api/tests/test_compose_vps.py` | v2: `certbot` en el VPS y sin puertos; el `proxy` es `nginx` con versión fijada; el volumen de `DESCARGA_APK_DIR` de solo lectura; `certbot` no cuenta como herramienta con perfil |
| 2 ter. Comandos en el VPS | `pruebas/despliegue/COMANDOS-VPS.md` | v2.1: el APK de release descargado de la ruta (§8), `certbot renew --dry-run` (§9), la credencial de la descarga fuera de los logs (§10) y el `htpasswd` y el APK fuera del repositorio (§11) |
| 3. Guion del teléfono | `pruebas/datos/GUION-DESPLIEGUE-01-dispositivo.md` (nuevo) | **Sesión 1, local** (dato del LEAD): (a) de la CA de Caddy a la de NGINX con un login de `agente1`; (b) nivel 1 con PCAPdroid (la app y después `com.google.android.gms`, con la placa `ZZ` impresa y la subida forzada); (c) nivel 2 con mitmproxy y el APK de depuración; (e) limpieza. **Sesión 2, con el VPS:** (d) la descarga del release sin cable. Lo que depende de la entrega del DEV está marcado `[DEV B1]` |
| 3 bis. Herramientas del nivel 2 | `pruebas/datos/mitm_guardar_subidas.py` (nuevo) y `pruebas/datos/revisar_datatransport.py --cuerpos` | El complemento de mitmproxy guarda solo los cuerpos de las subidas a servidores que no son `localhost` (sin cabeceras, sin la consulta de la URL, sin respuestas). El modo `--cuerpos` los descomprime (gzip, zlib y gzip incrustado) y busca imágenes y texto `ZZ…`. Probado con cuerpos sintéticos: limpio → código 0; `zza-101` en gzip y un JPEG en un gzip incrustado → código 1 con los dos hallazgos |
| 3 ter. Guion de la migración | `pruebas/datos/GUION-MIGRACION-FLUTTER-dispositivo.md` | Nota al inicio: sus pasos de Caddy (0.6, 0.6b, 11.8b, 11.10, 11.10b y 12.3) se reemplazan por la parte (a) del guion nuevo y por el informe del DEV para NGINX |
| Comentarios | `conftest.py`, `test_hu04_sin_cache.py` | "CA local de Caddy" → "CA local del proxy (NGINX)". Sin cambios de lógica |

## 2. Matriz: caso del contrato → prueba (NGINX en local)

| Caso (contrato v2.1) | Prueba en `test_proxy_nginx.py` |
|---|---|
| §1 "Solo `/v1/*` y el APK": `404` al resto | `test_rutas_fuera_de_v1_y_del_apk_dan_404` (11 rutas: `/`, `/openapi.json`, `/docs`, `/v2/salud`, `/salud`, `/descargas`, `/descargas/`, `/descargas/otro.apk`, `/descargas/movil-buscador.apk/`, mayúsculas, subcarpeta) |
| §1 `/v1/` llega a la API | `test_v1_sigue_llegando_a_la_api` (con la cabecera de traza) |
| §2 "HTTP → HTTPS" y §5 "Solo por HTTPS" | `test_http_redirige_a_https` (`/v1/salud` y la ruta del APK: `301` o `308` a `https://`, sin `WWW-Authenticate` por HTTP) |
| §2 "Solo TLS 1.2 y 1.3" | `test_tls_12_y_13_completan` y `test_tls_10_y_11_no_completan` (si el OpenSSL de la PC no puede ofrecer 1.0 o 1.1, se omite como NO VERIFICADO; no se da por verde) |
| §2 "Cabeceras de seguridad" en **toda** respuesta | `test_cabeceras_de_seguridad_en_toda_respuesta` (`200`, `404` del proxy, `401` de la descarga, error de la API y `413`) |
| §2 "Cuerpo máximo" | `test_cuerpo_de_mas_de_5_mb_recibe_413_del_proxy` (sin la traza de la API) y `test_cuerpo_de_menos_de_5_mb_llega_a_la_api` (con la traza) |
| §2 "Registro sin secretos" | La de siempre, `test_hu01_bitacora_config.py::test_la_clave_no_queda_en_los_logs_del_proxy`, ahora sobre NGINX |
| §2 "Caddy desaparece" y §1 imagen fijada | `test_proxy_es_nginx_con_version_fijada` y `test_no_queda_el_caddyfile` |
| §5 "Sin credencial" | `test_descarga_sin_credencial_401_con_basic` |
| §5 "Credencial incorrecta" | `test_descarga_con_credencial_incorrecta_401` (usuario, clave, las dos) |
| §5 "Con credencial" | `test_descarga_con_credencial_200_y_mismo_sha256` (archivo de prueba de bytes aleatorios, no un APK, en `DESCARGA_APK_DIR/movil-buscador.apk`; al terminar se deja lo que había) |
| §5 "Otras rutas" con credencial | `test_otras_rutas_de_descargas_dan_404_tambien_con_credencial` |
| §5 "Ruta exacta": volumen de solo lectura | `test_volumen_de_la_descarga_es_de_solo_lectura` |
| §5 "La clave no queda en los logs" | `test_la_credencial_de_la_descarga_no_queda_en_los_logs_del_proxy` (ni la clave, ni una clave incorrecta, ni el valor Basic, ni la cabecera `Authorization`) |
| Regresión: `no-store` por el proxy | `test_hu04_sin_cache.py` (por el proxy), sin cambios |

La credencial se lee de `DESCARGA_APK_USUARIO` y `DESCARGA_APK_CLAVE` de `infra/.env` y nunca se escribe; los mensajes de las pruebas no la incluyen.

## 3. Cómo se corren

Con el compose con NGINX arriba desde `-despliegue` y el venv de pruebas (`pytest==9.2.0`):

```
PROXY_DISPONIBLE=1 C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -m pytest \
  services/api/tests/test_proxy_nginx.py services/api/tests/test_hu04_sin_cache.py \
  services/api/tests/test_hu01_bitacora_config.py::test_la_clave_no_queda_en_los_logs_del_proxy \
  services/api/tests/test_compose_vps.py --integracion --url-base https://localhost:8443
```

Contra el VPS (fase B2): `URL_VPS=https://<DOMINIO>`, `CLAVE_USUARIOS_PRUEBA`, `DESCARGA_APK_USUARIO`, `DESCARGA_APK_CLAVE` y `APK_SHA256` en el entorno, y `pytest services/api/tests/test_despliegue_vps.py`.

## 4. Resultados

**Corrida sobre la ENTREGA DEV B1 (`71b5ef0`, 25-nov), una vez, ~31 s**, con el compose arriba desde `-despliegue` (comando del §3, más `test_compose_vps.py`): **78 de 78 en verde**.

| Archivo | Resultado |
|---|---|
| `test_proxy_nginx.py` | 32 de 32, incluida `test_proxy_es_nginx_con_version_fijada` con la regla de la M-4 (`build:` con `FROM nginx:1.30.8-alpine`; `nginx -v` en marcha = 1.30.8) |
| `test_compose_vps.py` | Todo en verde, incluida `test_proxy_del_vps_es_nginx_fijado` (M-4) |
| `test_hu04_sin_cache.py` (red interna y proxy) | 28 de 28 |
| `test_hu01_bitacora_config.py::test_la_clave_no_queda_en_los_logs_del_proxy` | Verde, sobre NGINX |

`movil-buscador-descargas` quedó vacía, como estaba. El guion quedó completo con el informe del DEV (sin marcas `[DEV B1]`): APK de depuración de `main` `5f62f6a4…`, PCAPdroid 2.0.5, mitmproxy 12.3.1, `protoc` 36.2, el proxy del teléfono en el **8090** y cómo se deshace, la CA de mitmproxy en `C:/Willy/Trabajo/MININTER/flutter-capturas/red/mitm-conf`, las huellas esperadas de las dos CA y, en (a), el borrado de `ca-local` y de los volúmenes `movil-buscador_caddy-datos` y `_caddy-config` (los borra el DEV; van al acta). **Diferencia con el informe del DEV:** el guion no guarda los flujos de mitmproxy con `-w` (llevarían el login con la clave); solo guarda los cuerpos de las subidas con `mitm_guardar_subidas.py`.

### Corridas anteriores (M-3)

**Regresión local con NGINX** (25-nov, una vez, ~30 s; comando del §3), con el compose recreado por el DEV a las ~17:47 (`proxy` de `infra/nginx/`, `PROXY_PUERTO_HTTP=8080`, `PROXY_PUERTO_HTTPS=8443`, `DESCARGA_APK_DIR` = `C:\Willy\Trabajo\MININTER\movil-buscador-descargas`):

| Archivo | Resultado |
|---|---|
| `test_proxy_nginx.py` | **31 de 32** en verde: 404 (11 rutas y 6 con credencial), `/v1` llega a la API, HTTP → HTTPS (`/v1/salud` y la ruta del APK, sin `WWW-Authenticate`), TLS 1.2 y 1.3 sí y 1.0 y 1.1 no (el OpenSSL 3.0.16 de la PC sí los ofrece, así que no quedó omitida), HSTS y `nosniff` en las cinco respuestas, `413` sin traza y el cuerpo menor con traza, la descarga (`401` con Basic, `401` con usuario, clave o las dos incorrectas, `200` con el mismo SHA-256), volumen de solo lectura y la credencial fuera de los logs. **ROJO:** `test_proxy_es_nginx_con_version_fijada` |
| `test_hu04_sin_cache.py` (red interna y proxy) | **28 de 28** |
| `test_hu01_bitacora_config.py::test_la_clave_no_queda_en_los_logs_del_proxy` | Verde (sobre NGINX) |
| `test_compose_vps.py` | **ROJO:** `test_proxy_del_vps_es_nginx_fijado`; el resto en verde (`certbot` sin puertos, volumen de solo lectura, sin credenciales de administración en la API) |

Después de la corrida, `movil-buscador-descargas` quedó como estaba (vacía).

**El rojo, para el arbitraje del LEAD:** el contrato §1 dice "`proxy` (**NGINX, imagen oficial `nginx` con versión estable fijada por el DEV**)". El compose del DEV no declara `image:` sino `build:` de `infra/nginx/` (aviso del DEV: `nginx:1.30.8-alpine` más `openssl`). La imagen construida, `movil-buscador-proxy`, trae `NGINX_VERSION=1.30.8` (`docker image inspect`). La prueba exige `image: nginx:<versión>` y no se aflojó. Puede ser que el código se apartó (el contrato pide la imagen oficial tal cual), que se apartó la prueba (si "imagen oficial" incluye una imagen propia `FROM nginx:<versión fijada>`) o que el contrato no lo dice. No se miró el `Dockerfile`.

Antes de esta corrida hubo una que **no cuenta**: coincidió con un reinicio del compose por el DEV (`service "api" is not running`) y con un error de alcance de fixture mío en `test_proxy_nginx.py` (`https` de módulo sobre `sistema_sano` de función), ya corregido.

Sin el sistema también se comprobó: los archivos compilan (`py_compile` con `-W error`), `test_despliegue_vps.py` se omite entero sin `URL_VPS` (21 omitidas) y el modo `--cuerpos` (§1).

## 5. Sesión 1 del teléfono (M-5 y M-6), 25-nov

**Fuente:** el registro del DEV, `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\DESPLIEGUE-01\resultados-sesion1.md`, que está fuera del repositorio. Me lo pasó el LEAD.

- **Equipo:** el S23 Ultra, con el compose arriba solo desde `-despliegue`.
- **Quién hizo qué:** el DEV corrió los `adb`, PCAPdroid y mitmproxy. El humano operó el teléfono con los pasos que le llegaban por el LEAD (M-6 p.3). El TESTER no corrió `adb`.
- **Qué va aquí:** solo dominios, categorías, conteos y horas. Ningún identificador: ni de instalación, ni huella del build, ni UID, ni id de job.

**Resultado:** las partes (a), (b) y (c) están **VERDES**, según el LEAD, y la (e) también: el humano confirmó por el PM la e.2 y la e.3. Ningún paso salió `ROJO`. Quedan dos pendientes del acta (§5.5): el borrado del pcap del correo y la papelera de `Downloads\`.

### 5.1 Parte 0 y (a): de la CA de Caddy a la de NGINX

| Paso | Resultado |
|---|---|
| 0.1 a 0.6 | OK. El APK de depuración coincide con `5f62f6a4…`. El primer `adb devices` salió vacío porque el cable aún no estaba conectado; el segundo, OK |
| a.1 y a.2 | OK. El humano quitó la CA de Caddy del teléfono. El DEV borró `ca-local`, que solo tenía `caddy-root.crt`, y los volúmenes `movil-buscador_caddy-datos` y `movil-buscador_caddy-config`, que no usaba ningún contenedor. **Van al acta** |
| a.3 y a.4 | OK. La CA de NGINX exportada fuera del repositorio tiene la huella esperada, `14:74:99:F3…98:D2`, y no se regeneró. Quedó instalada en Usuario con esa huella; la de Caddy ya no está. El `.crt` no quedó en `Download/` |
| a.5 y a.6 | OK. El APK es depurable y no permite copias de seguridad (no tiene `ALLOW_BACKUP`) |
| a.7 y a.8 | OK. El login de `agente1` llega a HOME-01, con `POST /v1/auth/login` y `GET /v1/me` en 200 por HTTP/2. ZZA-101 da "TIENE REQUISITORIA", con `POST /v1/consultas/placa` en 200. El log del proxy no tiene ningún `handshake` |
| a.9 | OK. La clave no aparece en los logs: 0 de 4 líneas del proxy y 0 de 107 de la API. La clave estuvo solo en memoria, y el script se borró |

### 5.2 Parte (b), nivel 1 con PCAPdroid 2.0.5 (M-6 p.1 y p.5)

**Corrida 1, la app (filtro Movil Buscador).** Teléfono en Wi-Fi real, sin otra VPN y sin `http_proxy`.

| Qué | Resultado |
|---|---|
| Cola antes del OCR (b.2) | **0 eventos**. La base de `datatransport` todavía no existía porque la app se acababa de instalar |
| OCR (b.5) | ZZA-101, de la hoja impresa, ~20:09–20:10 |
| Cola antes de forzar la subida (b.3, 2.ª vez) | **5 eventos `FIREBASE_ML_SDK`**, con destino `firebaselogging.googleapis.com`, sin intentos y sin cargas útiles. **2 jobs** de `JobInfoSchedulerService`. `revisar_datatransport.py` sale con código 0: ninguna imagen ni texto `ZZ` |
| Lo que la cola deja leer, por categoría | Paquete de la app, versión del SDK, idioma, **un identificador de instalación**. Del equipo: país, producto, modelo, fabricante, hardware, build y huella del SO, SDK de Android, tipo de red y zona horaria |
| Subida forzada (b.6) | 20:11:34, `run -f` de los 2 jobs, los dos `Running job [FORCED]` con código 0 |
| Conexiones de la app (b.8) | **2 conexiones, las dos cerradas, ningún otro dominio:** (1) DNS/UDP 53, consulta `firebaselogging.googleapis.com`, 76 B enviados y 204 B recibidos, 20:11:34; (2) HTTPS/TCP 443, SNI `firebaselogging.googleapis.com`, IP de Google, 2,7 KB enviados y 5,4 KB recibidos, 20:11:34–20:12:36. Fuente: la lista y el detalle de PCAPdroid, sin pcap (el volcado estaba en "Ninguno"). La API local no aparece porque va por `adb reverse` y no pasa por la VPN de PCAPdroid |
| En la ventana del OCR | **Ninguna conexión.** La conexión a Google sale solo con la subida forzada |
| Cola después (b.9) | **0 eventos**, sin jobs pendientes, código 0 |
| **Decisión de la M-6 p.1** | **Se corre la (c):** la app tiene tráfico a `firebaselogging.googleapis.com`. Según la M-6 p.5, la cola pasó de 5 a 0 **con un envío visible** (TCP 443 a las 20:11:34): **no es una anomalía** |

**Corrida 2, `com.google.android.gms` (filtro Servicios de Google Play).** Según la M-6 p.1, esta corrida no decide; se anota igual.

| Qué | Resultado |
|---|---|
| OCR | ZZB-201, hecho a las 20:35:45 |
| Cola de la app | **5 eventos** antes de forzar la subida (código 0, ningún `ZZ` ni imagen) y **0** después. Los 2 jobs se forzaron a las 20:35:56, con código 0. La subida sale por el UID de la app, así que no entra en el filtro de esta corrida |
| Conexiones de gms (pcap 20_34_36) | DNS: `mtalk.google.com` ×2. **5 conexiones TCP 5228 a `mtalk.google.com`** (FCM), de ~1,9 a 4,7 KB, que se reconectan cada ~1–1,5 min. Una estuvo abierta durante el OCR y la subida (**DENTRO** de la ventana, 2347/4688 B); las otras 4 fueron después (**FUERA**). **Ninguna a `firebaselogging` ni a otro host** en la ventana |
| pcap anterior (20_31_19) | Es de antes del OCR y no se confirmó su filtro. DNS de `spot-pa.googleapis.com` y `mtalk.google.com`, UDP/QUIC 443 a `spot-pa.googleapis.com` (6662/5691 B) y TCP 5228 a `mtalk` (2310/1950 B). Todo **FUERA** de la ventana |
| Pantallas de la corrida 2 | `NO HECHO`: el teléfono estaba bloqueado. La fuente de esta corrida es el pcap |
| Cierre | PCAPdroid detenido y **sin VPN activa** |

### 5.3 Parte (c), nivel 2 con mitmproxy 12.3.1 (M-6 p.6)

| Qué | Resultado |
|---|---|
| Lo que pide la M-6 p.6 | OK en todo. El APK es el de depuración (a.6). Antes de la c.5 se leyó una placa `ZZ` nueva (ZZB-201), así que la cola volvió a tener **5 eventos** antes de forzar la subida. Los ids de los jobs se sacaron de nuevo y no habían cambiado. El `run -f` se repitió |
| c.1 a c.4 | OK. mitmdump escucha en el **8090**, **sin `-w`**, con `mitm_guardar_subidas.py`. El proxy del teléfono quedó en `127.0.0.1:8090` y `mitm.it` responde a través de él. La CA de mitmproxy tiene la huella esperada, `95:E3:03:AC…BD:AC`, y está instalada en Usuario junto a la de NGINX. El `.cer` se borró de `Download/` |
| c.5, el OCR por el proxy | ZZB-201 a las 20:52, sin error. Por el proxy pasaron solo las llamadas a la API local (no se guardan). **Antes del `run -f` no hubo ningún POST a `firebaselogging`, así que no hubo subida automática** |
| c.6, la subida forzada | `run -f` a las 20:53:37. La conexión a `firebaselogging.googleapis.com:443` sale a las 20:53:38, con **2 POST a `/v0cc/log/batch`**, los dos `200 OK`. La cola pasó de **5 a 0** |
| c.7, los cuerpos | **2 cuerpos**, `Content-Type: application/json`, `Content-Encoding: gzip`, de **819 B y 1827 B** ya descomprimidos (mitmproxy los guarda decodificados; empiezan con `{`). `revisar_datatransport.py --cuerpos` sale con código 0. El DEV buscó además en el JSON y en los base64 decodificados: 0 `ZZB-201`, 0 `ZZB201`, 0 `ZZA-101`, 0 `ZZA101`, 0 `ZZ` y 0 firmas JPEG o PNG, ni crudas ni en base64 |
| c.8, categorías | **El cuerpo entero es JSON, no protobuf.** Contiene `logRequest[]` con la hora y el uptime; `clientInfo` (tipo de cliente; Android: SDK, modelo, hardware, dispositivo, producto, build del SO, fabricante, **huella del build**, idioma, país, mcc/mnc y build de la app); `logSourceName`; `logEvent[]` (hora, uptime, zona horaria, tipo de red y `sourceExtension`); y `qosTier`. Los **5 `sourceExtension`**, uno por evento, son protobuf en base64. Con `protoc --decode_raw` (código 0) dan: paquete de la app, versión del SDK de ML Kit, idioma y región, **un UUID de instalación**, y el resto son **solo enteros** (códigos de evento, tiempos y métricas). **Ningún texto libre ni bytes de imagen.** No se anotaron valores |
| c.9 | `NO HECHO`: es opcional, y el LEAD ordenó no correrla |

**Lo que muestran los niveles 1 y 2 juntos**, para la evaluación del ARCH:
- **Qué sale y cuándo:** la app solo habla con `firebaselogging.googleapis.com`, y solo cuando corre el job de `datatransport`. No sale nada en el momento del OCR.
- **Qué lleva:** telemetría de uso de ML Kit con datos del equipo y un identificador de instalación.
- **Qué no lleva:** ni la imagen ni el texto de la placa (ninguna placa `ZZ` en dos lecturas, ZZA-101 y ZZB-201).

### 5.4 Parte (e), limpieza

| Paso | Resultado |
|---|---|
| e.1 | OK. Se quitó el proxy en el orden del guion y `http_proxy` volvió a `null`. Sin el proxy, `mitm.it` responde con el sitio real ("traffic is not going through mitmproxy") |
| e.2 | OK, **confirmado por el humano vía PM**: la CA de mitmproxy se quitó y la de NGINX se queda |
| e.3 | OK, **confirmado por el humano vía PM**: PCAPdroid desinstalado |
| e.4 | OK. mitmdump cerrado y el 8090 sin escucha. Se borró el log de consola, que estaba en el scratchpad |
| e.5 y los pcap | OK. Se borraron: los 2 pcap del teléfono y la carpeta `Download/PCAPdroid` (`find *pcap*` da 0); el pcap de `Movil_Buscador_capturas\DESPLIEGUE-01\`; y `flutter-capturas\red\`, con 30 archivos (colas, pantallas, pcap, cuerpos, salidas de `protoc` y `mitm-conf` con la CA y su llave). No quedaron capturas de pantalla en el teléfono: se tomaron por `adb exec-out`, directo a la PC |
| e.6 | OK. Se corrió `adb reverse --remove-all` y la lista quedó vacía |

**Comprobado por el TESTER en la PC, sin `adb`:**
- `flutter-capturas\red` no existe.
- No queda ningún `*pcap*` en `Movil_Buscador_capturas` ni en `Downloads`.
- En `Movil_Buscador_capturas\DESPLIEGUE-01\` queda solo el registro.
- El repositorio (`git ls-files` de `-despliegue`) no tiene ningún pcap, captura, cuerpo, `.cer`, `.crt` ni `.pem`. Los únicos `.png` son los íconos de la app.
- `git status` está limpio.

### 5.5 Para el acta de eliminación

- **Lo borrado de la CA de Caddy:** `C:\Willy\Trabajo\MININTER\ca-local\` y los volúmenes `movil-buscador_caddy-datos` y `movil-buscador_caddy-config`, con la llave de la CA.
- **Dónde estaban las capturas borradas:**
  - teléfono: `Download/PCAPdroid/` (2 pcap);
  - PC: `Movil_Buscador_capturas\DESPLIEGUE-01\` (1 pcap), `Downloads\` y `flutter-capturas\red\`, que incluía la CA de mitmproxy y su llave.
- **Incidente del pcap por correo (M-6 p.7):**
  - **Qué pasó:** el pcap de la corrida 2 salió del teléfono **por correo**, al correo propio del humano, para pasarlo a la PC. Es una **salida a un servicio externo**.
  - **Qué contenía:** ningún dato real. Solo telemetría de red de un teléfono de prueba: conexiones de Servicios de Google Play a `mtalk.google.com`, con el identificador de instalación y datos del equipo.
  - **Pendiente del humano:** borrarlo de Enviados, de la Bandeja de entrada y de la papelera, en el teléfono y en la PC. Lo confirma por el PM.
  - **Regla desde ahora**, también para el bloque HU-05 + HU-06: el pcap sale del teléfono **solo por `adb pull`**, nunca con "compartir" ni por correo.
- **Falta averiguar quién borró la copia de `Downloads\`:** cuando el DEV fue a borrarla en la (e), ya no estaba. El registro dice que cómo llegó el pcap a la PC lo confirma el PM. **Pendiente:** confirmar que tampoco quedó en la papelera de reciclaje.

### 5.6 Observaciones, sin rojo

1. **Pantallas de la corrida 2:** quedaron sin recorrer porque el teléfono estaba bloqueado. La corrida 2 se respalda solo con el pcap. No decide nada (M-6 p.1).
2. **pcap anterior (20_31_19):** no se confirmó con qué filtro se tomó. Como está fuera de la ventana, no cambia el resultado.
3. **USB en la b.9:** el enlace falló una vez. Windows mostró "Error de solicitud de descriptor de dispositivo". Las dos copias de la cola salieron de 0 bytes, se descartaron y **no se contaron como cola vacía**. Con otro puerto y otro cable salió bien.
4. **Login en la c.5:** dio un `401` antes del `200`. Es coherente con un error al teclear la clave. Ya se sabía que el login de la app funciona (a.7).
5. **Forma del cuerpo en el guion:** la c.8 esperaba aplicar `protoc` al cuerpo entero. El cuerpo es JSON con `sourceExtension` en base64 y protobuf, y el DEV decodificó cada `sourceExtension` aparte. La búsqueda de `revisar_datatransport.py --cuerpos` cubre el cuerpo tal cual. La búsqueda del DEV sobre los base64 decodificados cubre lo de adentro.

## 6. NO VERIFICADO

| Qué | Motivo |
|---|---|
| §2 `/.well-known/acme-challenge/` sin redirección | Solo existe en el VPS con `certbot` (fase B2) |
| §2 `X-Forwarded-For` y `X-Forwarded-Proto` | No es observable desde afuera; el contrato pide que la API siga respondiendo igual, y eso lo cubre la regresión |
| Lo del VPS (`test_despliegue_vps.py`, `COMANDOS-VPS.md`) | No hay VPS (fase B2) |
| Sesión 2 del teléfono, la (d): la descarga del release sin cable | Necesita el VPS (fase B2) |
| Que el pcap se borró del correo (M-6 p.7) | Pendiente: lo confirma el humano por el PM |
| La copia del pcap en `Downloads\` (§5.5) | Pendiente: falta confirmar que tampoco quedó en la papelera |

## M-19. Registradores de ML Kit en el APK release

`python -I pruebas/datos/revisar_registradores_mlkit_apk.py <app-release.apk>` revisa todos los `classes*.dex` y distingue una clase ausente de un constructor `<init>()V` ausente. La lectura de DEX se hace en memoria. Si `dexdump` de Windows no puede mapear una entrada comprimida, el script verifica la integridad y lee las tablas de cada DEX en memoria.

El APK rojo (SHA-256 `c75301a6…`) devolvió **1**. Encontró las cuatro clases y reportó el constructor ausente en CommonComponentRegistrar, VisionCommonRegistrar, TextRegistrar y FaceRegistrar. Un APK multidex sintético comprobó la salida verde, ambos diagnósticos de ausencia y los fallos de entrada. La verificación del APK corregido queda pendiente del aviso de DEV-A.

## M-20. Despliegue local y galería sintética

Contrato v3.15, con los casos de despliegue de v3.11 y v3.13 y el ensayo de galería de v3.14. La línea base de pruebas quedó en `def74ac`. Dio **5 rojos y 5 verdes** antes de D1 a D3 y D7.

| Caso | Prueba | Línea base |
|---|---|---|
| T1 · D1 | `test_desplegar_local.py`, casos de correo y dominio ausentes | 2 rojos. Con certificado por emitir, faltó la emisión sin correo. Sin dominio, faltó el diagnóstico exigido. |
| T1 · D2 | `test_docker_puede_consumir_stdin_sin_cortar_el_despliegue` | 1 rojo sin `-CargarUsuarios`. Con la opción llegó a salud y salió con 0. |
| T1 · D3 | `test_ssh_exitoso_sin_ejecutar_el_remoto_no_es_un_despliegue` | 1 rojo. SSH simulado salió con 0 sin ejecutar y PowerShell anunció «Despliegue terminado». |
| T2 | `pruebas/despliegue/COMANDOS-VPS.md` | Guion actualizado en las secciones 2, 6, 7 y 9. Ejecución reservada para T5. |
| T3 | `test_despliegue_vps.py::test_aviso_simulado_201_y_repetido_409` | Escrito y comprobado con `py_compile`. Ejecución reservada para T4. |
| T3 bis (a) · D7 | `test_compose_vps.py::test_vps_conserva_galeria_sin_directorio_de_origen` | 1 rojo. Con los dos compose, `SIM_FOTOS_DIR` era `/fotos-origen`. |
| T3 bis (b) · D7 | `test_galeria_despliegue.py::test_t3_bis_b_galeria_persiste_al_recrear` | **Verde.** El contenedor nuevo sirvió los mismos dos JPEG y la misma versión sin el origen. |
| T3 bis (c) · D6 | `test_llaves_rostro_despliegue.py` | 4 verdes. Llaves ausentes, vacías, mixtas y existentes. El archivo quedó idéntico tras la segunda corrida. |
| T6 | `test_galeria_despliegue.py::test_t6_borrado_p2_sintetico` | **Verde.** Galería de 18 a 19 y de vuelta a 18. Se recuperó la versión inicial con los mismos JPEG. La foto eliminada dio 404. Tras reiniciarlo, el motor quedó listo con 18 personas y la versión inicial. |

Desde la raíz, con el Python del entorno de pruebas:

```powershell
python -m pytest services/api/tests/test_desplegar_local.py services/api/tests/test_compose_vps.py::test_vps_conserva_galeria_sin_directorio_de_origen services/api/tests/test_llaves_rostro_despliegue.py --integracion -q --tb=short
python -m pytest services/simuladores/tests/test_galeria_despliegue.py --galeria-sintetica-despliegue "<CARPETA-SFHQ-DE-M-20>" -q -s --tb=short
```

El segundo comando corresponde al turno de Docker del LEAD. Usa únicamente las caras sintéticas de SFHQ de la adenda 3, en una carpeta de origen temporal. Cada caso crea su proyecto, red y volumen, y comprueba la limpieza al salir. T6 registra la evolución de la galería con 18, 19 y 18 personas, el regreso a la versión inicial y el estado del motor tras reiniciarlo.

Sobre `11ec589`, T1 y T3 bis (a) y (c) dieron **10 verdes** con el primer comando.

En el turno de Docker, la corrida final dio **2 verdes en 67,75 s**. Dos intentos de T6 sirvieron para corregir el arnés. El primero pasó un valor sin protocolo al motor y se corrigió la configuración temporal para usar la URL interna del simulador. El segundo pasó las aserciones de galería y motor, pero falló al imprimir una flecha que la consola Windows no podía codificar. La corrida final incorporó ambos ajustes.

Se retiraron los directorios temporales. El arnés verificó que no quedaban contenedores, redes ni volúmenes de los proyectos de prueba. Una comprobación posterior tampoco encontró imágenes con el prefijo `tester-m20-`. La carpeta SFHQ se usó en lectura y Docker quedó encendido. T3 se conserva para la futura corrida autorizada contra el VPS.

## M-21. C4, preparación local de la foto de P2

Las tres tomas se procesaron con `procesar_fotos_consentidas.py --piloto`. Se verificó en los JPEG ya escritos un rostro en cada recorte y cero segmentos de EXIF, XMP, IPTC o comentario. Los tres pasaron la calidad del motor. La corrida usó OpenCV 5.1.0 y la cadena `services/motor/app/vision.py`, con los modelos YuNet y SFace verificados contra el catálogo del motor.

| Toma | Rostro (px y % del ancho) | Nitidez | Giro aprox. / inclinación | Luz media / contraste | Mín. P2 | Mediana P2 | Máx. SFHQ |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 160 px / 22 % | 1016,66 | −0,76° / 0,90° | 133,74 / 58,30 | 0,61941 | 0,80106 | 0,16186 |
| **2** | **224 px / 31 %** | **1221,63** | 4,32° / −1,97° | 141,51 / 56,66 | 0,60226 | 0,79713 | 0,20233 |
| 3 | 164 px / 23 % | 1196,48 | −0,95° / 2,29° | 139,09 / 59,04 | 0,62199 | 0,81566 | 0,18734 |

El ancho se midió en la foto orientada y redimensionada a 721 × 1280 px. La nitidez es la varianza del Laplaciano y el contraste es la desviación estándar de la luz en el rostro alineado. El giro se aproxima por el desplazamiento de la nariz respecto a los ojos y la inclinación por el ángulo de la línea entre los ojos, según YuNet. Los scores son cosenos SFace frente a 31 referencias de P2 (10 del día 1, 20 del día 2 y `P2_GAL`) y 18 sintéticas de SFHQ. Los umbrales siguen **NO CALIBRADOS**. Los scores se usaron para seleccionar entre estas tomas.

**Elegida la toma 2.** Fue la única dentro del rango de encuadre de 25 % a 33 % y tuvo la mayor nitidez, con un máximo frente a SFHQ de 0,20233, inferior a 0,28. La toma 3 tuvo la mejor mediana frente a P2, pero quedó en 23 % de ancho y el recortador marcó el encuadre.

**Ojos — NO MEDIDO.** Pendiente de confirmación por el humano en su PC.

La carpeta `Consentidas/carga-vps/` quedó con los 19 nombres previstos, desde `SIM-P-0001__1.jpg` hasta `SIM-P-0018__1.jpg` y `SIM-P-0020__1.jpg`. Se comprobaron 19 hashes distintos y que las 18 copias de SFHQ coincidían byte por byte con el origen. La toma elegida difiere por bytes de la foto sintética adicional y de los 89 archivos revisados de P1. Una verificación independiente cotejó los 19 archivos con `Consentidas/carga-vps.sha256` y comprobó dos espacios entre cada hash y nombre y fin de línea LF.

**Para el acta FR-10.** La única copia nueva de la foto de P2 que queda es `Consentidas/carga-vps/SIM-P-0020__1.jpg`. Queda también el manifiesto `Consentidas/carga-vps.sha256`, fuera de esa carpeta. Se retiraron `vps-entrada` y `vps-procesadas`, y se conservaron los originales. La carpeta quedó preparada en local para el PM.
