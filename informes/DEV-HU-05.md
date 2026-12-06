# Informe DEV — HU-05 Verificar un rostro (escenarios 1 a 7, motor separado)

**Contrato:** `docs/contratos/CONTRATO-HU-05.md` v1.2 a **v1.4**, `CONTRATO-HU-06.md` **v1.1** (M-1), más CONTRATO-HU-04 v8 y CONTRATO-HU-07 v6 y v7. **Encargo:** `docs/contratos/ENCARGO-HU-05.md`.
**Rama:** `hu-05`, apilada sobre `main`, sin push. Los hashes de abajo son los de después del último rebase del LEAD y pueden volver a cambiar.

| Commit | Qué |
|---|---|
| `362f929` | Paso 1: `contratos/motor/motor.yaml` (antes del código) |
| `179674b` | Servicio `motor` (`services/motor/`) |
| `ee0e5f3` | `infra/`: motor en el compose, variables, límite de NGINX |
| `7ae5ae3` | API: `POST /v1/consultas/rostro`, migración `0004_rostro`, cifrado y vencimiento |
| `a25990e` | App: ROS-01 a ROS-09, cámara de rostro y cámara de prueba |
| `60bf7e4` | HU-07 v6: `score` siempre `null` en `GET /v1/bitacora` |
| `90a4686` | Este informe (HU-05) |
| `6e7c71d` | HU-06 API: revisiones, imágenes con `CAPTURA_VISTA`, decisión, vista del agente |
| `15115f8` | HU-07 v7: etiquetas de los 6 eventos del bloque |
| `272a5b8` | HU-06 app: REV-01 a REV-04, VER-01, VER-02 |
| `51bba36` | M-2, rojo (a): `clock.now()` en la cámara de prueba |

## 1. Versiones reales

| Pieza | Versión |
|---|---|
| OpenCV (motor) | `opencv-python-headless==5.1.0.95` en `python:3.12-slim` (Linux). **La prueba de 5.1 en Linux pasó: no se bajó a 4.14 (P8)** |
| numpy | `2.5.5` |
| Detector | `face_detection_yunet_2026may.onnx`, 229.738 bytes, SHA-256 `ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0` |
| Reconocedor | `face_recognition_sface_2021dec.onnx`, 38.696.353 bytes, SHA-256 `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79` |
| Origen de los modelos | opencv_zoo, commit `48b10fa505aeb51fbd127fc60a5c660040e823b7`. Se descargan **al construir la imagen** y se verifican por SHA-256 (`python -m app.modelos --descargar`). Si un hash no coincide, la imagen no se construye. No viven en el repositorio |
| ML Kit (app) | `google_mlkit_face_detection 1.0.3`, que trae `com.google.mlkit:face-detection:16.1.7` (**variante empaquetada**). Ver §5 |
| Recorte (app) | `image 4.12.0` |
| Otros de la app | `path_provider 2.1.6` y `http_parser 4.1.2`, que ya estaban como transitivas, ahora directas y fijadas |
| API | `cryptography==50.0.2` (AES-GCM), la misma del simulador |

**Prueba de OpenCV en la imagen Linux** (`services/motor/app/autoprueba.py`): corre en `RUN python -m app.autoprueba` al construir. Comprueba los SHA-256, crea `FaceDetectorYN` y `FaceRecognizerSF`, hace `alignCrop` a (112, 112, 3), `feature` a (1, 128) y `match` con `cv.FaceRecognizerSF_FR_COSINE`, sobre una imagen generada en tiempo de ejecución. Salida real: `autoprueba OK: opencv 5.1.0, … alignCrop (112, 112, 3), feature (1, 128), coseno consigo mismo 1.0000`. `GET /salud` del motor informa `version_opencv: 5.1.0.95`.

## 2. Motor (`services/motor/`, `contratos/motor/motor.yaml`)

- `http://motor:8002`, solo en la red `interna`, sin `ports`, sistema de archivos de **solo lectura** (`read_only` más un `tmpfs` en `/tmp`) y sin volúmenes de escritura. Los logs llevan método, ruta, estado, duración e `X-Id-Traza`; nunca la imagen ni los scores.
- `GET /salud` responde siempre 200, con `estado` `cargando`, `listo` o `sin_galeria`.
- `POST /calidad`: un solo rostro (YuNet), nitidez (varianza del Laplaciano del rostro alineado) y exposición (brillo medio). Los valores son provisionales y se cambian por variables: `MOTOR_NITIDEZ_MIN` (40), `MOTOR_BRILLO_MIN` (50), `MOTOR_BRILLO_MAX` (210) y `MOTOR_DETECCION_SCORE_MIN` (0,8).
- `POST /comparar`: banda, `score_max` (siempre), de 1 a 3 candidatos solo con `candidato`, `version_modelo`, `version_umbral` y `version_galeria`. Sin exactamente un rostro responde `422 CAPTURA_NO_COMPARABLE` y no compara.
- **Galería:** los embeddings se calculan en memoria desde el simulador (`GET /galeria` y las fotos). Antes de cada comparación se consulta `version`: si cambió, se recalculan. Si la galería está vacía o el simulador falla, el motor queda en `sin_galeria` y responde `503 MOTOR_NO_LISTO`, que la API convierte en `503 MOTOR_NO_DISPONIBLE`.
- **Umbrales PROVISIONALES:** `MOTOR_UMBRAL_ALTO` (por defecto 0,363) y `MOTOR_UMBRAL_BAJO` (0,25). Los fija la calibración (TESTER y ARCH); yo no los cambio.
- Decisiones dentro de "Fuera del contrato": el puerto 8002, el cuerpo JPEG crudo (sin multipart) y el estado `sin_galeria`.

**Cómo correrlo:** viene en el compose (`docker compose … up -d --build`). Suelto, para probar: `docker build -t motor services/motor` y `docker run --rm -e SIMULADORES_URL=… motor`.

## 3. API

- `POST /v1/consultas/rostro` (multipart). El cuerpo se lee **en memoria**, con un parser propio, así que el recorte no pasa por un archivo temporal.
- **Orden de validación:** sesión y rol (401 y 403 con `ACCESO_DENEGADO`), después el motivo (`422 MOTIVO_REQUERIDO`), después la captura: ausente o no JPEG da `422 SOLICITUD_INVALIDA`; más de 1 MB da `413 CAPTURA_DEMASIADO_GRANDE`.
- **Motor:** se llama a `/calidad` y, si pasa, a `/comparar`, **una vez cada uno y sin reintento**, con `MOTOR_TIMEOUT_S` (8 s) para las dos juntas. Las respuestas se validan contra `motor.yaml`. Si algo no calza: `502 MOTOR_RESPUESTA_INVALIDA`. Si el motor está caído, lento o sin galería: `503 MOTOR_NO_DISPONIBLE`.
- **Rechazo:** `422 CAPTURA_NO_COMPARABLE` del motor da 200 `captura_rechazada` con el mismo `rechazo.codigo`, y `CAPTURA_RECHAZADA` en la bitácora (pedido del LEAD).
- **Una sola transacción** por consulta (fail-closed, ADR-0005): `consulta`, más `candidato` (1 a 3), `revision` (`pendiente`, con `vence_en = creada_en + CAPTURA_RETENCION_S`), `captura_pendiente` cifrada y el evento de la bitácora. Si la bitácora falla: `503 SERVICIO_NO_DISPONIBLE`, sin resultado y sin captura guardada.
- **Cifrado:** AES-GCM con `CAPTURA_LLAVE` (32 bytes en base64, no se versiona) y el `consulta_id` como dato asociado. Sin llave válida, un candidato da `503 SERVICIO_NO_DISPONIBLE`.
- **Vencimiento:** una tarea periódica (cada `CAPTURA_PURGA_CADA_S`) borra la captura y pasa la revisión y la consulta a `vencida`. Registra `CAPTURA_ELIMINADA` (`parametros.causa = "vencimiento"`, con `captura_id`) y `REVISION_VENCIDA`.
- **Score:** solo en la tabla `bitacora` y en la tabla `candidato`. En `GET /v1/bitacora` la clave `score` va siempre en `null` (HU-07 v6).
- **Migración `0004_rostro`:** tablas `candidato` (`consulta_id`, `persona_ref_id`, `score`, `orden`), `revision` (`consulta_id`, `estado`, `revisor_id`, `decision`, `motivo_decision`, `decidida_en`, `vence_en`) y `captura_pendiente` (`consulta_id`, `imagen_cifrada`, `nonce`, `expira_en`), con las columnas del TDD. `api_app` puede insertar y actualizar `candidato` y `revision`, e insertar y borrar `captura_pendiente`. `embedding_galeria` **no** se crea: los embeddings viven en el motor (ADR-0019). `config_umbral` tampoco: `version_umbral` llega a cada evento.
- **NGINX:** `location = /v1/consultas/rostro` acepta hasta 2 MB (1 MB de recorte más el multipart). Si corta antes, responde `413` en JSON con `CAPTURA_DEMASIADO_GRANDE`.
- **OpenAPI:** regenerado en `contratos/api/openapi.json`.

## 4. App

- **Pantallas:**
  - HOME-01 habilita "Verificar rostro".
  - ROS-01 muestra el motivo, con el mismo componente de PLA-01 (`OpcionMotivo`, ahora en `comunes.dart`), y "1 de 2".
  - ROS-02 tiene el visor de la cámara trasera, el óvalo guía, "2 de 2" y, desde la v1.7, el botón ⓘ de la explicación de ML Kit (ver sección 8).
  - ROS-03 muestra los rechazos del teléfono y del servidor, sin la foto.
  - ROS-04 a ROS-08 no muestran score ni datos del candidato, ni usan verde. Cualquier error da ROS-08.
  - ROS-09 cubre E6 y E7. Al volver de los ajustes, si la app sigue en memoria, vuelve a ROS-02 con el mismo motivo.
- **Cámara:** igual que OCR-01. Cámara trasera, `ResolutionPreset.high`, JPEG. Resolución real en el S23: **1280 × 720** (ver "Recorte de la app").
- **Calidad en el teléfono** (`CamaraRostroDispositivo` en `lib/bordes/dispositivo.dart`):
  - Usa ML Kit Face Detection con `enableClassification: true`, `enableLandmarks: false`, `enableContours: false`, `enableTracking: false` y modo `accurate`. **No uso landmarks:** el recorte sale de la caja del rostro, con un margen del 35 %.
  - Reglas: con 0 rostros, `sinRostro`; con más de 1, `variosRostros`. Un giro horizontal (Y) o una inclinación (Z) de más de 20° da `noDeFrente`. Si algún ojo tiene una probabilidad menor que 0,4, `ojosCerrados`. Un ancho menor que el 20 % de la foto da `rostroPequeno`.
  - Los valores se cambian con `--dart-define`: `ROSTRO_GIRO_MAX`, `ROSTRO_OJOS_MIN` y `ROSTRO_ANCHO_MIN`.
  - Ningún resultado de la detección se registra ni sale de la función.
- **Recorte:** se decodifica con `image`, se aplica la orientación EXIF, se recorta, se reduce a 720 px como máximo y se codifica en JPEG de 1 MB o menos. Corre en otro isolate y vive solo en memoria. La foto se borra en un `finally`, pase o no la calidad.
- **Envío:** multipart con `motivo_codigo`, `motivo_texto` (solo con "Otro") y `captura` (`image/jpeg`), con un límite de 15 s.
- La explicación de OCR-01 tiene el texto de CONTRATO-HU-04 v8; desde la v9 se muestra solo a pedido (sección 8).
- `Dependencias.camaraRostro` es **opcional**, para no romper las pruebas que ya construyen `Dependencias`. Sin cámara, "Continuar a cámara" lleva a ROS-08.

### Cámara de prueba (decisión 17)

- `CamaraRostroDispositivo.deCarpeta(carpeta)`. Antes de cada "Capturar": `camara.siguiente = "archivo.jpg"`. Copia el archivo a un temporal (el original no se toca), corre ML Kit y el recorte reales, y borra el temporal en el `finally`.
- **Carpeta propuesta en el S23:** `/storage/emulated/0/Android/data/pe.prototipo.movilbuscador/files/rostros-prueba`. Es la carpeta externa propia de la app: queda fuera de `/data/data/<pkg>`, así que R8 no ve las fotos de prueba. Se carga con `adb push` desde `PRUEBAS_ROSTROS_DIR` y se borra con `adb shell rm -rf`. **Verificada en el S23 (Android 16, 2026-11-30, M-7 F.1):** `adb shell mkdir -p` y `adb push` escriben sin error y la app lee el archivo con su usuario (`run-as … cat`). No hace falta la alternativa `/data/local/tmp`.
- **Arranque desde `integration_test`:** como `lib/main.dart`, pasando `camaraRostro: CamaraRostroDispositivo.deCarpeta(ruta)`. Se corre con `flutter test integration_test/<archivo>.dart -d <serie> --dart-define=API_URL=https://localhost:8443` y `adb reverse tcp:8443 tcp:8443`. El permiso de cámara es el real (`pm grant` y `pm revoke`). Se lo pasé al TESTER por herdr.

### Recorte de la app (M-8)

Lo que hace el código hoy (`lib/bordes/dispositivo.dart`, `CamaraRostroDispositivo.capturarYEvaluar` y `_recortar`, commit `ade821d`), sin interpretar:

- **Foto de entrada:** la de `takePicture()` de la cámara trasera, con `ResolutionPreset.high`. **Resolución real medida en el S23** (SM-S918B, Android 16, 2026-11-30, `dumpsys media.camera` con el visor de ROS-02 y de OCR-01 abierto, sin capturar): cámara 0, stream JPEG (`BLOB`, 0x21) de **1280 × 720**, con vista previa y YUV del mismo tamaño. Con el teléfono en vertical, la foto derecha (después del EXIF) queda de **720 × 1280**; esa orientación sale de la rotación del EXIF y no la medí con una foto real.
- **Detector:** ML Kit Face Detection, variante empaquetada, modo `accurate`, con clasificación y sin landmarks, contornos ni seguimiento. Corre sobre la **foto completa** (`InputImage.fromFilePath`). Se usa la **`boundingBox`** de la única cara (con 0 o más de 1 no hay recorte). El código toma las coordenadas de la caja como las de la imagen derecha y aplica el EXIF antes de recortar (`img.bakeOrientation`).
- **Antes del recorte:** si el ancho de la caja es menor que **0,2 × el ancho de la foto derecha**, es `rostroPequeno` y no hay recorte (`ROSTRO_ANCHO_MIN`). Con 720 de ancho, el mínimo es 144 px. Los otros rechazos (giro o inclinación de más de 20°, un ojo con probabilidad menor que 0,4) van antes.
- **Margen:** `margen = 0,35 × max(ancho de la caja, alto de la caja)`, en píxeles. Se suma **el mismo valor a cada uno de los 4 lados**: `x0 = x − margen`, `y0 = y − margen`, `x1 = x + ancho + margen`, `y1 = y + alto + margen`.
- **Bordes de la foto:** el rectángulo se **corta** al borde (`x0`, `y0` a 0 como mínimo con `floor`; `x1`, `y1` al ancho y al alto como máximo con `ceil`). No se rellena ni se corre la caja: cerca del borde, el recorte queda más chico y deja de estar centrado en la cara.
- **Tamaño final:** si el lado mayor del recorte pasa de **720 px**, se reduce para que ese lado mida 720, con la misma proporción (`copyResize`, interpolación `average`). Si no pasa de 720, queda igual (nunca se agranda).
- **JPEG:** `encodeJpg` con calidad **90**; si pasa de **1.048.576 bytes**, se baja de 10 en 10 hasta **50**. Si con 50 todavía no cabe, es un error (ROS-08), nunca un resultado. El código no hace nada explícito con el EXIF de la salida: **NO VERIFICADO** si el JPEG final lleva EXIF.
- **Librería:** `image` 4.12.0 (`decodeJpg`, `bakeOrientation`, `copyCrop`, `copyResize`, `encodeJpg`), en otro isolate. La foto original se borra en el `finally`.

## 5. Variante empaquetada de ML Kit (CONTRATO-HU-05 v1.4 §5)

`com.google.mlkit:face-detection:16.1.7` depende a su vez de `com.google.android.gms:play-services-mlkit-face-detection:17.1.0` (salida de `gradlew :app:dependencyInsight`). El OCR sigue el mismo patrón: `text-recognition:16.0.1` depende de `play-services-mlkit-text-recognition:19.0.1`. En la práctica la variante es empaquetada:

- el APK trae el detector nativo `lib/<abi>/libface_detector_v2_jni.so` (8.520.960 bytes en arm64-v8a);
- el manifest **no** tiene `com.google.mlkit.vision.DEPENDENCIES`, la clave que haría descargar el modelo por Google Play services.

Lo escalé al LEAD y el ARCH aceptó esta verificación, que entró en la **v1.4**.

## 6. Lo que verifiqué y lo que no

**Verificado:**
- **Motor en un contenedor suelto:**
  - `/salud` informa OpenCV 5.1.0.95 y `sin_galeria`.
  - `/calidad` sin rostro da `aceptada: false, sin_rostro`.
  - `/comparar` sin galería da 503 `MOTOR_NO_LISTO`.
  - Un cuerpo que no es JPEG, o vacío, da 422; uno de más de 1 MB, 413.
  - Los logs no llevan la imagen.
- **NGINX en un proxy desechable:**
  - 3 MB en `/v1/consultas/rostro` da 413 en JSON, con HSTS y `nosniff`.
  - 1,5 MB pasa a la API.
  - `/v1/*` sigue en 5 MB.
  - `nginx -t` da OK.
- **API de punta a punta, a través del proxy, con el compose de `-hu05`:**
  - Motivo y "Otro" corto: 422.
  - Sin captura y no JPEG: 422.
  - 1,2 MB: 413 de la API; 2,5 MB: 413 de NGINX.
  - Revisor: 403 más `ACCESO_DENEGADO`. Sin sesión: 401.
  - Un JPEG real sin rostro: 200 `captura_rechazada` más `CAPTURA_RECHAZADA` sin score.
- **API en el contenedor `api`, con la base real y un motor simulado en el proceso:**
  - Candidato: 2 filas en `candidato`, en orden, y `vence_en − creada_en = CAPTURA_RETENCION_S` exacto.
  - La captura cifrada no empieza con `FF D8` y no contiene el JPEG; se descifra igual.
  - `CONSULTA_ROSTRO` registra el score, el `captura_id` y `version_umbral`.
  - No concluyente y sin coincidencia: `completada`.
  - Motor caído: 503. Motor fuera de contrato: 502.
  - La purga deja todo `vencida`, borra la captura y registra los dos eventos.
- **Bitácora:** `GET /v1/bitacora` trae `score: null` en todos los registros.
- **App:** `flutter analyze` sin problemas y el APK de depuración compila.

**Sin verificar todavía:**
- Las tres bandas con el **motor real y rostros**: necesitan el set de rostros sintéticos y la calibración.
- El timeout real de 8 s y la bitácora caída: los cubren las pruebas del TESTER con su doble.
- **La app en el S23:** la cámara real, ML Kit Face Detection, el recorte, la carpeta de la cámara de prueba y la resolución real de `takePicture`.
- `flutter test` y las pruebas del TESTER: no las corrí (son del TESTER y del veredicto).

## 7. HU-06: revisión humana (M-1, CONTRATO-HU-06 v1.1)

### API

- **Revisor:**
  - `GET /v1/revisiones` lista solo las `pendiente` que no vencieron, las más antiguas primero.
  - `GET /v1/revisiones/{id}` da el detalle con `candidatos: [{orden}]`. Ninguna de las dos trae score ni datos de la persona de referencia.
  - Una revisión cuyo `vence_en` ya pasó cuenta como vencida, aunque la purga periódica todavía no haya corrido.
- **`GET .../captura`:**
  - Devuelve la captura descifrada, con los mismos bytes que mandó el agente, en `image/jpeg` con `no-store`.
  - **Cada** apertura registra `CAPTURA_VISTA` (revisor, rol, `consulta_id`, `captura_id`) en la misma transacción y **antes** de responder. Si la bitácora falla: 503 y no se entrega la imagen.
  - Si la revisión ya no está pendiente: `410 CAPTURA_ELIMINADA`.
- **`GET .../referencia/{orden}`:**
  - Devuelve la primera foto de la persona, traída del simulador (`FUENTE_REQUISITORIAS_URL`).
  - Si el simulador falla o la persona no tiene fotos: `503 FUENTE_NO_DISPONIBLE` y `ERROR_FUENTE` (`fuente = "requisitorias-personas"`).
  - Un orden que no existe: `404 CANDIDATO_NO_ENCONTRADO`.
- **`POST .../decision`:**
  - Validación: `DECISION_REQUERIDA` va primero y después `MOTIVO_REQUERIDO` (al menos 10 caracteres, recortado).
  - "Solo una gana": un `UPDATE … WHERE estado = 'pendiente' AND vence_en > now()` bloquea la fila, así que la segunda solicitud no encuentra la fila y recibe `409 REVISION_NO_PENDIENTE`.
  - Todo va en **una transacción**: la revisión pasa a `decidida`, la consulta a `revisada`, la captura se borra físicamente y se registran `DECISION_REVISION` (`parametros.decision`, motivo) y `CAPTURA_ELIMINADA` (`causa = "decision"`). Si la bitácora falla: 503, sin guardar nada.
  - Sobre la consulta propia (`revisor_id = agente_id`): 403 más `ACCESO_DENEGADO`.
- **Agente:** `GET /v1/consultas?tipo=rostro` y `GET /v1/consultas/{id}`, solo las consultas propias (una ajena da 404 `CONSULTA_NO_ENCONTRADA`). Devuelven `revision: {estado, decision, decidida_en}`, **sin** score, candidatos, imagen, ni el motivo o el nombre del revisor.
- El OpenAPI está regenerado.

### App

- **REV-01:** la cola, o "No hay coincidencias pendientes".
- **REV-02:**
  - Muestra "Motivo de la consulta:", la CAPTURA y la REFERENCIA del mismo tamaño y, con más de un candidato, "Candidato ‹ n de N ›".
  - Las tres decisiones van sin preselección y hay un campo de motivo.
  - No se puede guardar sin las dos imágenes.
- **REV-03:** muestra los errores en el campo y no envía nada.
- **REV-04:** "Decisión registrada".
- **409:** muestra "Esta revisión ya no está pendiente.".
- **VER-01 y VER-02:** el agente ve pendiente, revisada (con el texto de la decisión y la hora) o vencida, sin el motivo del revisor.
- **Accesos:** "Pendientes de revisión" y "Mis verificaciones" quedan habilitados. ROS-05 tiene "Ver en mis verificaciones", que abre VER-02 de esa consulta.
- **Imágenes:** se decodifican con `ui.decodeImageFromList` a `ui.Image` y se dibujan con `RawImage`. No pasan por `ImageCache`, el disco ni el almacenamiento seguro, y se liberan (`dispose`) al salir de REV-02. La captura se pide una vez por apertura de REV-02; cambiar de candidato solo vuelve a pedir la referencia.
- **Etiquetas de HU-07 v7:** los 6 eventos tienen su etiqueta en BIT-01, BIT-02 y el filtro por tipo.

### Verificado

Contra la base real, en el contenedor `api`, con el motor simulado solo para crear el candidato:
- La cola tiene las claves del contrato, sin score.
- La captura devuelve los mismos bytes, con `no-store`. Dos aperturas dejan dos `CAPTURA_VISTA`.
- Referencia:
  - con el simulador sin fotos: 503 `FUENTE_NO_DISPONIBLE` más `ERROR_FUENTE`;
  - con un orden 9: 404 `CANDIDATO_NO_ENCONTRADO`.
- Revisión que no existe: 404. Agente en la cola: 403.
- `{}` da 422 `DECISION_REQUERIDA`; un motivo corto, 422 `MOTIVO_REQUERIDO`.
- Dos decisiones **simultáneas**: una 200 y otra 409 `REVISION_NO_PENDIENTE`.
- Después de decidir:
  - la captura da 410 y sale de la cola;
  - en la base: `captura_pendiente` en 0, la consulta `revisada` y la revisión `decidida / descartar`;
  - en la bitácora: `CONSULTA_ROSTRO`, `CAPTURA_VISTA` dos veces, `ERROR_FUENTE`, `DECISION_REVISION` y `CAPTURA_ELIMINADA (decision)`.
- Vista del agente:
  - `GET /v1/consultas/{id}` da `revisada` y `decidida / descartar`, sin score;
  - una consulta de otro agente da 404;
  - el revisor en `GET /v1/consultas` da 403.
- `flutter analyze` sin problemas.

**Sin verificar:** la bitácora caída en `CAPTURA_VISTA` y en la decisión (las pruebas del TESTER), la referencia con fotos reales en el simulador (depende del set de rostros) y la app de HU-06 en el teléfono (R7, R7b y R8 en el bloque).

## 8. M-5 a M-23 (2026-11-30): botón de ML Kit, documentos, APK y sesión corta por adb

### Código (rama `hu-05`, sin push)

| Commit | Qué |
|---|---|
| `ade821d` | HU-04 v9 y HU-05 v1.7: sin aviso automático ni marca de "visto"; botón ⓘ ("Datos que usa ML Kit") a la izquierda de "Capturar" en OCR-01 y ROS-02, con tooltip; tarjeta a pedido con el mismo título, texto y "Entendido"; "atrás" con la tarjeta abierta solo la cierra; sin botón en OCR-04 ni ROS-09. Precisiones 1 a 6 del UX (PA #31): 56 × 56, `Icons.info_outline` fijo, barra visible en las dos tarjetas, ⓘ y "Capturar" sin responder con la tarjeta abierta, foco al título y de vuelta al ⓘ. Capturas B1 a B6 (UX conforme, `bc30a23`) |
| `a777edd`, `e0a707e` | `docs/despliegue/GUIA-PROBADORES.md` (sec. 6, 7 y 8, texto literal del PRD PA #31) y `docs/despliegue/ACTA-ENTREGA-TELEFONO.md` |
| `3b0a987` | Sección "Recorte de la app" (arriba) |
| `c21467d` | R8 (almacén), vuelta 1: cola del almacén y escritura de tokens atada a la generación de la sesión (una escritura tardía no reescribe una clave borrada) |
| `0ebbbe7` | R8 (almacén), vuelta 2: `cerrarSesion` borra las claves **antes** de mostrar el login (antes mostraba el login y después borraba). Es la causa del rojo del S23 |

**Riesgo anotado (M-23, NO VERIFICADO):** desde `0ebbbe7`, si la sesión se cierra por un 401 y en los milisegundos del borrado entra un login nuevo, el login del cierre podría pisar la sesión nueva. No se reprodujo (R7b repetido en verde). Corrección posible, no aplicada: no mostrar el login si después del borrado ya hay una sesión nueva.

### APK

`C:\Willy\Trabajo\MININTER\Movil_Buscador_apk\HU-05\movil-buscador-debug.apk` (depuración, `API_URL=https://localhost:8443`), desde `0ebbbe7`: SHA-256 `07ca9f2881de40d08764e9bcef69ca7d389bf74f80285d64594d939b3f803cb3` (`SHA256SUMS.txt` al lado). Reemplaza a `a2b9c8e7…` (`e0a707e`) y `d769b9af…` (`c21467d`). Sin APK de release (la sesión no lo pidió).

### Sesión corta en el S23 (SM-S918B, Android 16)

Registro completo fuera del repositorio: `Movil_Buscador_capturas\HU05-HU06\resultados-sesion.md`.

| Paso | Resultado |
|---|---|
| H0.1 / H0.2 | Verde: `face-detection` directo del plugin (transitiva anotada); `libface_detector_v2_jni.so` en 3 ABI, sin `DEPENDENCIES` con face |
| Resolución real | 1280 × 720 JPEG, cámara trasera, en OCR-01 y ROS-02 |
| Carpeta de la cámara de prueba | Opción (c) de la M-10: `/data/user/0/pe.prototipo.movilbuscador/files/rostros-prueba` (push a `/data/local/tmp` + `run-as cp`), `--dart-define=CARPETA_ROSTROS=…`. La carpeta externa no sirve: la crea `adb` con grupo `ext_data_rw` y la app no puede leerla |
| R1, R2, R3, R5, R8 (almacén) | Verde (`--no-uninstall`, `0ebbbe7`). R2 con ROS-05, ROS-06 y ROS-07 del motor real (umbrales de demo NO CALIBRADOS); R3 "Imagen borrosa" del motor real |
| R.L | 0 (filtro de la M-13) |
| R4 | Verde |
| R6 (v1.8) | Verde |
| R7 + R8 ampliado (almacén) | Verde |
| R7b | Verde (repetido en la M-23) |
| R8.a / R8.b | Verde: cero imágenes en la app y `cache/` vacío |
| Limpieza (e) | Hecha; `stayon` apagado |

**Lecciones de armado:** comprobar antes de cada corrida `mWakefulness=Awake`, `isKeyguardShowing=false` y `adb reverse --list` (un teléfono bloqueado o el túnel perdido dan "did not complete" o un login que no llega); `run-as` hereda los grupos del shell y no sirve para probar qué lee la app; `flutter test` desinstala la app al terminar salvo con `--no-uninstall`; bajar `CAPTURA_RETENCION_S` no vence revisiones creadas antes (`vence_en` se fija al crearlas).


## Revisión del guion del bloque (M-36)

Revisión de `pruebas/datos/GUION-HU05-HU06-dispositivo.md` en `445536a` (TESTER), sobre `f9257a0`, el miércoles 2-dic por la noche (adenda M-36). Solo lectura: sin contenedores, sin `adb`, sin APK y sin el S23. El guion no se editó.

**Lo que coincide** con el código y con este informe: el APK `07ca9f28…` sigue valiendo, porque desde `0ebbbe7` no cambió nada de `apps/movil/lib` (solo `integration_test/`, que el APK no lleva); `--dart-define` (`API_URL`, `CLAVE_PRUEBAS`, `CARPETA_ROSTROS`); la carpeta `files/rostros-prueba` de la opción (c); `stayon usb`/`false` (0.9 y e.8); `adb reverse` (0.5, 0.10, H9.2 y e.6); "nunca con `-v`"; y los nombres de los servicios del compose (0.1). La regla de las coordenadas (M-37) no choca con ningún paso: el guion no vuelca ubicación.

| # | Paso (línea) | Qué falla | Fuente | Propuesta | |
|---|---|---|---|---|---|
| O-1 | Orden 1 y 0.4/0.7 (l. 24, 57, 60) | **Ningún paso instala el APK antes de H1.** En el S23 quedó instalada la **build de `flutter test`** de `0ebbbe7`, no el APK `07ca9f28…`. 0.7 dice que "`flutter test` la instala", pero en el bloque §9.1 no se corre. H1 a H8 y H10 correrían sobre otra build, y el SHA de 0.4 no describiría lo que está en el teléfono | Registro `resultados-sesion.md`, (e) "App en el teléfono"; §9.1 "En el bloque del 4-dic no se corre" (l. 98) | Paso nuevo entre 0.6 y 0.7: `adb uninstall pe.prototipo.movilbuscador`; `adb install <APK de 0.4>` (`Success`); después 0.7 (`pm grant … CAMERA`) y 0.10 (`adb reverse --list`) | **BLOQUEA** |
| O-2 | e.5 (l. 183) | `-newer <marca de R.0>`: en el bloque no se corre R.0, así que no hay marca y el paso no se puede correr como está escrito | §9.1 (l. 98) | Paso 0.11, antes de H1: `adb shell touch /data/local/tmp/marca-bloque`. En e.5: `-newer /data/local/tmp/marca-bloque`. En e.1: borrarla con `adb shell rm -f /data/local/tmp/marca-bloque` | **BLOQUEA** |
| O-3 | H10.0 y H10.4 (l. 164, 168) | El `score_max` **no está en la fila de `consulta`**: esa tabla guarda `resultado` (la banda) pero no el score. El score queda en `bitacora.score`, en el evento `CONSULTA_ROSTRO`, con la banda en `bitacora.resultado`. Un rechazo del motor es `CAPTURA_RECHAZADA` (sin score, con `parametros->>'rechazo'`) | `services/api/app/rostro.py:271-275`; `alembic/versions/0002_sesion_bitacora.py` (bitacora.score); `0003` (consulta sin score) | H10.0 (mío, M-28), consulta de solo lectura: `SELECT b.tipo_evento, b.resultado, round(b.score::numeric,4) AS score_max, b.parametros->>'rechazo' AS rechazo FROM bitacora b JOIN usuario_perfil u ON u.id = b.usuario_id WHERE u.usuario = 'agente1' AND b.tipo_evento IN ('CONSULTA_ROSTRO','CAPTURA_RECHAZADA','ERROR_FUENTE') AND b.ocurrido_en BETWEEN '<H10.1>' AND '<H10.6>' ORDER BY b.ocurrido_en;` por `$C exec -T db psql -U movil -d movil`. Sin columnas de imagen. **Por verificar contra la base** cuando el LEAD lo autorice (hoy no hay contenedores) | No |
| O-4 | H10.2 a H10.4 (l. 166-168) | La persona sale "según el orden en que se capturó", pero un rechazo **de ML Kit en el teléfono** (ROS-03 "Mire de frente", "No se detectó un rostro", "Abra los ojos") no llega a la API ni deja fila. Las filas no se pueden emparejar con las capturas, y el corte P1/P2 queda adivinado | `rostro.py` (solo registra lo que llega a la API); HU-05 R1 (rechazo local) | Anotar la hora del servidor (`Date`, como H10.1) **al pasar de P1 a P2**. H10.4 separa por esa hora, y los ROS-03 locales se anotan desde la pantalla, uno por captura, sin fila de base | No |
| O-5 | H3 (l. 121) | Sin comandos: no dice cómo se desinstala ni con qué se reinstala, que no hay que dar el `pm grant` (para ver "Denegar") ni que se repita 0.10 (`adb reverse --list`) antes de abrir la app | Lecciones de armado de este informe (el túnel se pierde al desinstalar) | `adb uninstall …`; `adb install <APK de 0.4>`, **sin** `pm grant`; 0.10; recién ahí lo hace el humano. Si se elige "borrar los datos" (`pm clear`), anotar que también se quitan los permisos | No |
| O-6 | Orden (l. 20-34) y (e) | La M-37 no aparece. Va **después** de la limpieza y necesita el S23 conectado. Si al terminar (e) se desconecta el teléfono, la M-37 se pierde | M-37 (ENCARGO-HU-05) | Fila 12: "M-37, DEV-A, fuera del bloque: dumpsys location filtrado antes y después de O4; se omite si la sesión se alarga". En (e): "no desconectar el S23 hasta terminar la M-37" | No |
| O-7 | H8.1 (l. 142) | "PCAPdroid 2.0.5 (lo instala el humano)": ya está instalado (M-34 adenda 2). La versión no se verificó: solo el nombre del paquete | M-34 adenda 2 | "Ya instalado; el humano confirma la versión en *Acerca de*" | No |
| O-8 | 0.3 (l. 56) | "Desde `api`: `GET http://motor:8002/salud`" no trae el comando, y las imágenes no tienen `curl` | `services/api/Dockerfile`, `services/motor/Dockerfile` | El comando de la M-30 y la M-34: `$C exec -T motor python -c "import urllib.request;print(urllib.request.urlopen('http://localhost:8002/salud').read().decode())"` | No |


## Sesión del bloque, 3-dic, M-40

Sesión en el S23 (SM-S918B) con el APK `07ca9f28…`, guion `ea39e0c`, orden de la M-40; cierre del LEAD en la M-41. El detalle paso a paso, con las horas, está en el registro fuera del repositorio (`Movil_Buscador_capturas\HU05-HU06\resultados-sesion.md`, sección "Sesión adelantada, jueves 3-dic (M-40)"). Horas en UTC del 4-dic (local = UTC − 5, 3-dic). Aquí no hay códigos de la galería, nombres, fotos, valores de identificadores ni la clave.

### Tabla C (§3.4): todas las `CONSULTA_ROSTRO` de la sesión, por persona candidata y por hora

**NO CALIBRADO** (umbrales de demostración 0,363 / 0,28, `demo-nocal-2026-11-26`), **n = 2 personas**. Es un dato de la sesión, no una medida de calidad.

- **Fuente:** `bitacora` (`CONSULTA_ROSTRO`: hora, `resultado`, `score`) unida a `candidato` por la consulta. "P1" y "P2" son las dos personas presentes, puestas por su entrada candidata de la galería: P1 es la candidata de las 5 capturas de frente entre el corte 1 y el corte 2 (H10, P1) y P2 la de las 10 entre el corte 2 y el corte 3 (H10, P2). La base solo guarda la persona cuando la banda es `candidato`.
- **Condición:** solo donde se puede asignar. P1 posó dentro de la ventana de P2 y no hubo conteo por condición en el papel; por decisión del LEAD la tabla va por persona y por hora, y el resto queda "No asignable". No se adivina.
- **Cortes** (hora de la bitácora): 1 = 01:51:55, 2 = 01:58:42, 3 = 02:02:58 (empieza C), 4 = 02:11:33, 5 = 02:13:43.

| N.º | Hora (UTC) | Persona candidata | Score | Banda | Condición |
|---|---|---|---|---|---|
| 1 | 01:47:14 | P1 | 0,6702 | `candidato` | H1 = H9.3: primera captura, sin red (tarjeta V-295e) |
| 2 | 01:49:41 | P1 | 0,6193 | `candidato` | H2.b: contraluz (tarjeta V-c949); no llegó al rechazo |
| 3 | 01:57:43 | P1 | 0,6881 | `candidato` | De frente (H10, P1) |
| 4 | 01:57:52 | P1 | 0,6595 | `candidato` | De frente (H10, P1) |
| 5 | 01:58:03 | P1 | 0,6288 | `candidato` | De frente (H10, P1) |
| 6 | 01:58:12 | P1 | 0,6998 | `candidato` | De frente (H10, P1) |
| 7 | 01:58:21 | P1 | 0,7141 | `candidato` | De frente (H10, P1) |
| 8 | 01:59:14 | P2 | 0,7203 | `candidato` | De frente (H10, P2) |
| 9 | 01:59:34 | P2 | 0,6808 | `candidato` | De frente (H10, P2) |
| 10 | 01:59:56 | P2 | 0,6843 | `candidato` | De frente (H10, P2) |
| 11 | 02:01:33 | P2 | 0,7168 | `candidato` | De frente (H10, P2) |
| 12 | 02:01:38 | P2 | 0,7589 | `candidato` | De frente (H10, P2) |
| 13 | 02:01:46 | P2 | 0,7439 | `candidato` | De frente (H10, P2) |
| 14 | 02:01:54 | P2 | 0,7219 | `candidato` | De frente (H10, P2) |
| 15 | 02:02:03 | P2 | 0,7332 | `candidato` | De frente (H10, P2) |
| 16 | 02:02:13 | P2 | 0,7145 | `candidato` | De frente (H10, P2) |
| 17 | 02:02:29 | P2 | 0,7346 | `candidato` | De frente (H10, P2) |
| 18 | 02:03:33 | P1 | 0,6935 | `candidato` | No asignable |
| 19 | 02:03:43 | P1 | 0,7020 | `candidato` | No asignable |
| 20 | 02:04:00 | P1 | 0,5582 | `candidato` | No asignable |
| 21 | 02:04:06 | P1 | 0,5552 | `candidato` | No asignable |
| 22 | 02:04:13 | P1 | 0,6045 | `candidato` | No asignable |
| 23 | 02:04:22 | P1 | 0,5771 | `candidato` | No asignable |
| 24 | 02:04:50 | P2 | 0,5275 | `candidato` | No asignable |
| 25 | 02:05:00 | P2 | 0,5216 | `candidato` | No asignable |
| 26 | 02:05:12 | P2 | 0,4961 | `candidato` | No asignable |
| 27 | 02:05:21 | P2 | 0,5492 | `candidato` | No asignable |
| 28 | 02:05:33 | P2 | 0,4599 | `candidato` | No asignable |
| 29 | 02:05:42 | P2 | 0,5258 | `candidato` | No asignable |
| 30 | 02:07:46 | P1 | 0,5684 | `candidato` | No asignable |
| 31 | 02:07:58 | P1 | 0,5345 | `candidato` | No asignable |
| 32 | 02:08:47 | Sin candidato guardado | 0,3410 | `no_concluyente` | **P1 por contexto (filas vecinas) y por dicho del humano: gorra + lentes de sol; la fila no guarda persona** |
| 33 | 02:08:55 | P1 | 0,4240 | `candidato` | No asignable |
| 34 | 02:09:11 | P1 | 0,6517 | `candidato` | No asignable |
| 35 | 02:09:51 | P2 | 0,5123 | `candidato` | No asignable |
| 36 | 02:10:02 | P2 | 0,5239 | `candidato` | No asignable |
| 37 | 02:10:12 | P2 | 0,5322 | `candidato` | No asignable |
| 38 | 02:10:32 | P2 | 0,3921 | `candidato` | No asignable |
| 39 | 02:10:41 | P2 | 0,4170 | `candidato` | No asignable |
| 40 | 02:10:48 | P2 | 0,3747 | `candidato` | No asignable |
| 41 | 02:10:58 | P2 | 0,5248 | `candidato` | No asignable |
| 42 | 02:12:14 | P1 | 0,6388 | `candidato` | No asignable |
| 43 | 02:12:21 | P1 | 0,5981 | `candidato` | No asignable |
| 44 | 02:12:29 | P1 | 0,6596 | `candidato` | No asignable |
| 45 | 02:12:38 | P1 | 0,6371 | `candidato` | No asignable |
| 46 | 02:13:01 | P1 | 0,6603 | `candidato` | No asignable |
| 47 | 02:32:29 | Sintética del monitor | 0,9436 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 48 | 02:32:39 | Sintética del monitor | 0,9503 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 49 | 02:32:46 | Sintética del monitor | 0,9518 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 50 | 02:33:03 | Sintética del monitor | 0,8959 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 51 | 02:33:22 | Sintética del monitor | 0,9451 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 52 | 02:43:58 | Sintética del monitor | 0,9554 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 53 | 02:44:06 | Sintética del monitor | 0,9376 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 54 | 03:05:20 | Sintética del monitor | 0,9510 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 55 | 03:07:09 | Sintética del monitor | 0,9401 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 56 | 03:08:25 | Sintética del monitor (sin candidato guardado) | 0,2816 | `no_concluyente` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 57 | 03:09:33 | Sintética del monitor (sin candidato guardado) | 0,2245 | `sin_coincidencia` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 58 | 03:20:59 | Sintética del monitor | 0,9525 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |
| 59 | 03:21:42 | Sintética del monitor | 0,8961 | `candidato` | Rostro sintético en el monitor (D3, D4 y H8.5; no es de la tabla C) |

**Resumen de la tabla (contado de las filas):**

| | Filas | `candidato` | `no_concluyente` | `sin_coincidencia` | Score mínimo y máximo |
|---|---|---|---|---|---|
| P1 | 22 | 22 | 0 | 0 | 0,4240 a 0,7141 |
| P2 | 23 | 23 | 0 | 0 | 0,3747 a 0,7589 |
| Sin candidato guardado | 1 | 0 | 1 | 0 | 0,3410 a 0,3410 |
| Sintética del monitor | 13 | 11 | 1 | 1 | 0,2245 a 0,9554 |

- **Ningún candidato a otra persona:** en las 45 filas `candidato` con P1 y P2 presentes, la candidata es siempre una de las dos; ninguna consulta guardó más de un candidato.
- **`REVISAR UMBRALES` (como dato):** una `no_concluyente` de 0,3410 a las 02:08:47, debajo del umbral de candidato (0,363). Es P1 con gorra y lentes de sol **por contexto y por dicho del humano**; la fila no guarda persona.
- **Mínimo de un candidato:** 0,3747.
- **De frente (H10):** P1 5 de 5 `candidato`; P2 10 de 10 `candidato`.
- En la sesión: 0 `CAPTURA_RECHAZADA` del motor y 0 `ERROR_FUENTE` (ningún ROS-08).

**Rechazos locales (sin fila en la base, sin conteo):** los casos "malos" de la lista C (giro de más de unos 15°, lejos, gorra + lentes en varias tomas) y el perfil de H2.a ("Mire de frente") fueron rechazos de calidad en el teléfono, con su motivo en pantalla; la captura no se envió y por eso no hay fila. No hay conteo exacto: es dato de memoria del humano. La repetición con P1 y P2 juntas de frente (B2.c-bis) también fue un rechazo local, por más de una persona.

### Resultado por paso

| Paso | Resultado | Lo que se vio |
|---|---|---|
| A (0.1 a 0.11, H10.0) | `OK` | Compose arriba y sano; motor igual a la línea base (`listo`, 20 personas, `demo-nocal-2026-11-26`, 0,363 / 0,28); APK `07ca9f28…` reinstalado; túnel `tcp:8443`; marca de tiempo creada. H10.0: la consulta de O-3 corre sin corrección. `stayon` (0.9) no se usó: sin OK del humano |
| H9.1 a H9.3, H1 | `OK` | Sin red verificado por adb antes de abrir la app; primera captura en modo avión → ROS-05, tarjeta V-295e (01:47:14), al primer intento |
| H2.a | `OK` | Perfil: rechazo local "Mire de frente" |
| H2.b | **`NO VERIFICADO`** | El contraluz de la sesión no llegó al rechazo: dio ROS-05 con la persona correcta (V-c949) |
| H2.c (B2.c-bis) | `OK` | P1 y P2 juntas de frente: rechazo local por más de una persona, sin fila en la base |
| H10 | `OK` | P1 5 de 5 y P2 10 de 10 `candidato` de frente; ningún ROS-08 |
| C (§3.4) | Dato, NO CALIBRADO | La tabla de arriba |
| H9.4, H7.1 | `OK` | 208 eventos en la cola de telemetría antes y después del `run -f` sin red: nada salió |
| H9.5 | `OK` | Modo avión quitado y Wi-Fi encendido (02:21:48) |
| H5 | `OK` | `DECISION_REVISION` `confirmar` (02:23:35) y `CAPTURA_ELIMINADA` con causa `decision`; del lado del agente, VER-01 "Revisada" y VER-02 sin motivo ni nombre del revisor |
| H7.2 a H7.4 | `OK` | Cola sin imagen ni texto `ZZ` (código 0). Único identificador: un UUID de instalación, el mismo en todos los eventos, **dentro de la carga de cada evento** y no en los metadatos (dato para el ARCH). Ningún número de serie, IMEI, Android ID, MAC ni id de publicidad; la huella que va es la de compilación |
| H8.1 a H8.4 | `OK` | Con el rostro sintético en el monitor. Corrida A: solo `firebaselogging.googleapis.com`, en el segundo del `run -f`; nada durante las capturas. Corrida B (filtro con las dos apps, anotado y no repetido): `spot-pa.googleapis.com`, `mtalk.google.com:5228` y `firebaselogging`; sin `gstatic` ni descargas grandes |
| H8.5 (nivel 2) | `OK` | mitmproxy 12.3.1 en el 8090, sin `-w`. Antes del `run -f`, ningún POST a Google. Con el `run -f`: 2 POST a `firebaselogging.googleapis.com` `/v0cc/log/batch` (1163 y 15 111 bytes, JSON con gzip), con los 46 eventos de la cola. Sin imagen ni `ZZ` (código 0). Categorías: datos del equipo, del sistema y de la app, operador, país, idioma, horas, tipo de red y, por evento, una extensión protobuf con información del SDK, el UUID de instalación, un código de evento y métricas numéricas. Ningún campo tiene tamaño para una imagen. Dato sin atribuir: 4 conexiones TLS de otras apps rechazaron la CA del proxy (1 a `samsungosp.com`, 3 a `geller-pa.googleapis.com`) |
| H6, B1 a B6 | `OK` | Capturas para el UX (abajo). OCR-01 y ROS-02 abren sin tarjeta; ⓘ a la izquierda de "Capturar"; con la letra al máximo la tarjeta se desplaza y "Entendido" se alcanza |
| H6.2 | `OK` | Al dejar presionado el ⓘ sale la pista "Datos que usa ML Kit" y la tarjeta no se abre. Para el UX: la pista tapa parte de un texto vecino en las dos pantallas |
| H6.3 | `OK` | ✕, ← y 📷 se ven como símbolos; ◉ se ve, tenue |
| H6.1 (TalkBack) | **`NO VERIFICADO`** | El humano no logró navegar con TalkBack; por adb, el instructivo de TalkBack se interpone y el foco al abrir y cerrar la tarjeta no se pudo leer. Pasa a la vuelta del S23 con TalkBack de HU-09 |
| ROS-08 en captura | `NO HECHO` | Exige parar el motor; R4 lo cubre en automatizado |
| R8.b | `OK` | `find` de imágenes en la app: 0 (antes de H3) |
| H3 | `OK` | Reinstalada sin permiso; el humano denegó → ROS-09; "Abrir ajustes", concedió y volvió a ROS-02 con la app en memoria. Un primer intento no valió: el permiso apareció concedido 2,5 s después de abrirse el diálogo, sin toque de mis ayudantes ni del humano según él; causa no determinada; rehecho con `pm clear` |
| H4 | `OK` | Permiso retirado con la app abierta: Android terminó el proceso; la app volvió al inicio con la sesión retomada (sin ingreso nuevo); al ir a la cámara, Android preguntó otra vez, el humano denegó y salió ROS-09. OCR-04 capturada por "Leer placa" |
| (e) | `OK` | e.1 a e.8: proxy fuera, CA de mitmproxy eliminada por el humano (queda la de NGINX), PCAPdroid desinstalado y 0 pcap en el teléfono, `flutter-capturas\red\` borrada, 0 fotos nuevas en DCIM y Pictures, marca borrada, `adb reverse` vacío |
| M-37 | Hecho | `informes/DEV-HU-09.md` §6 (rama `hu-09`, `f16a452`) |

Con los tres rostros sintéticos de `dispositivo\` en el monitor salieron las tres pantallas de resultado con sus textos literales: "Posible coincidencia — requiere revisión" (0,9401), "No concluyente — verifique por otros medios" (0,2816) y "Sin coincidencia en la lista consultada" (0,2245).

### Incidentes

1. **Clave sintética a la vista (error mío).** En un reingreso por adb, el mensaje de error movió los campos y la clave de los usuarios de prueba cayó en el campo de usuario: se vio unos segundos en el S23 y quedó en mi consola. No está en el registro ni en el repositorio. Decisión del humano: no se rota. Desde entonces el ingreso por adb ubica cada campo por su posición real, comprueba el foco antes de escribir y no imprime el texto de los campos.
2. **Túnel `adb reverse`:** 6 caídas por reenumeración del USB entre 01:51 y 02:08; repuestas (desde la segunda, por un vigía cada 5 s). Ninguna después. Para la próxima sesión: otro cable o puerto y el teléfono apoyado.
3. **Vuelta al ingreso tras el corte 1:** no fue inactividad (600 s), ni un 401, ni la muerte del proceso; por el código queda "Salir". Es una inferencia, **sin confirmar** por el humano.
4. Los ingresos de `agente1` y `revisor1` los escribí yo por adb, a pedido del humano; un "Salir" de `revisor1` lo hizo el humano.
5. **Visor del rostro sintético:** dos veces el humano no tuvo la imagen en el monitor (una la cerró por error; otra, mi visor no llegó a abrirse). Se repitieron los pasos; no afecta ningún resultado.

### Capturas para el UX

25 capturas en `Movil_Buscador_capturas\HU05-HU06\pantallas\` (fuera del repositorio), con un `INDICE.md` que dice qué muestra cada una y para qué paso sirve. Tomadas por adb; ninguna muestra un rostro ni la pantalla REV-02 (las de cámara muestran una pared). Cubren B1 a B6, H6.2, H6.3, ROS-01, ROS-03, ROS-05 a ROS-07, ROS-09, OCR-01, OCR-04, PLA-01, VER-01 y VER-02. No hay ROS-04, ROS-08 ni pantallas del revisor.

### Cómo queda el S23

APK `07ca9f28…` instalado, con la cámara **denegada** (fin de H4) y la CA de NGINX en Usuario; sin PCAPdroid, sin proxy, sin CA de mitmproxy y sin túneles; O4 aplicado (M-37). La galería de la demo y `PRUEBAS_ROSTROS_DIR` se quedan hasta el cierre del proyecto.

## M-42: borrado por vencimiento de las capturas de la sesión (5-dic, Adenda 2)

**Arranque.** Desde `-hu05`, `docker compose -f infra/docker-compose.yml -f infra/docker-compose.fotos.yml --env-file infra/.env start` a las 23:14:22Z del 5-dic. Los contenedores estaban `Exited` desde hacía unas 43 h. Bastó con `start`: sin `up -d`, sin `down`, sin `-v` y sin recrear nada.

**0.1 a 0.3: `OK`.**

| Paso | Resultado |
|---|---|
| 0.1 | `db`, `auth`, `simuladores`, `motor` y `api` *healthy*; `proxy` arriba |
| 0.2 | `GET https://localhost:8443/v1/salud` → `200` |
| 0.3 | `motor/salud`: `listo`, 20 personas, `g-99503df178596f0b`, `demo-nocal-2026-11-26`, `opencv-5.1.0.95+yunet-2026may+sface-2021dec`. `docker inspect`: `MOTOR_UMBRAL_ALTO` 0.363, `MOTOR_UMBRAL_BAJO` 0.28, `MOTOR_UMBRAL_VERSION` `demo-nocal-2026-11-26`. Igual a la línea base |

**Purga.** Corrió en la primera pasada del proceso periódico, al arrancar la `api`. Log de la `api`: `{"ts": "2026-12-05T23:14:37.522753+00:00", "logger": "api.captura", "mensaje": "capturas_vencidas", "revisiones": 55}`. No se forzó nada.

**Consulta de solo lectura.** Se corrió en una transacción `READ ONLY` que termina en `ROLLBACK`, sin columnas de imagen: de `captura_pendiente` solo se cuentan filas. Ventana: consultas creadas entre 01:00Z y 04:00Z del 4-dic (noche del 3-dic, hora local). La ventana tiene 59 consultas de rostro: 56 `candidato`, 2 `no_concluyente` y 1 `sin_coincidencia`. Corte entre los grupos: 02:20Z, después de la última de P1 (02:12:29Z) y antes de la primera sintética (02:32:29Z).

| Grupo | Con revisión | Revisión vencida | Revisión decidida | Revisión pendiente | Consulta `vencida` | `CAPTURA_ELIMINADA` (vencimiento) | Hora de los eventos | Capturas guardadas |
|---|---|---|---|---|---|---|---|---|
| P1 y P2 | 45 | **44** | 1 (V-295e) | 0 | 44 | **44** | 23:14:37.40Z a 23:14:37.49Z | **0** |
| Rostro sintético | 11 | **11** | 0 | 0 | 11 | **11** | 23:14:37.49Z a 23:14:37.51Z | **0** |

`captura_pendiente` en toda la base: **0** filas. La única consulta de la ventana con revisión que no está `vencida` es `…b295e` (V-295e, `revisada` y `decidida` en la sesión, B1). No forma parte de las 44.

**VER-01.** Las 55 consultas quedan con `estado` `vencida` en la base. La `api` las devuelve así y la app muestra en ese caso "No concluyente — verifique por otros medios" (`apps/movil/lib/pantallas/pantalla_verificaciones.dart`, `_textoVencida`). No se miró en el S23: verificado por base y código, no en pantalla.

**Resultado: `OK`.** 44 + 11 capturas borradas por vencimiento (ADR-0008), 0 guardadas. Nadie borró nada a mano y la base no se tocó. El compose de `-hu05` queda arriba.
