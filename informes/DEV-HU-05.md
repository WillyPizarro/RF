# Informe DEV — HU-05 Verificar un rostro (escenarios 1 a 7, motor separado)

**Contrato:** `docs/contratos/CONTRATO-HU-05.md` v1.2 a **v1.4** (más CONTRATO-HU-04 v8 y CONTRATO-HU-07 v6). **Encargo:** `docs/contratos/ENCARGO-HU-05.md`.
**Rama:** `hu-05`, apilada sobre `main`, sin push. Los hashes de abajo son los de después del último rebase del LEAD y pueden volver a cambiar.

| Commit | Qué |
|---|---|
| `5ec306e` | Paso 1: `contratos/motor/motor.yaml` (antes del código) |
| `7a975eb` | Servicio `motor` (`services/motor/`) |
| `9f0b684` | `infra/`: motor en el compose, variables, límite de NGINX |
| `1807382` | API: `POST /v1/consultas/rostro`, migración `0004_rostro`, cifrado y vencimiento |
| `abbc957` | App: ROS-01 a ROS-09, cámara de rostro y cámara de prueba |
| `30d992a` | HU-07 v6: `score` siempre `null` en `GET /v1/bitacora` |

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
  - ROS-02 tiene el visor de la cámara trasera, el óvalo guía, "2 de 2" y el aviso propio, con una marca en memoria aparte de la de OCR-01.
  - ROS-03 muestra los rechazos del teléfono y del servidor, sin la foto.
  - ROS-04 a ROS-08 no muestran score ni datos del candidato, ni usan verde. Cualquier error da ROS-08.
  - ROS-09 cubre E6 y E7. Al volver de los ajustes, si la app sigue en memoria, vuelve a ROS-02 con el mismo motivo.
- **Cámara:** igual que OCR-01. Cámara trasera, `ResolutionPreset.high`, JPEG. **La resolución real de `takePicture` en el S23 todavía no está medida:** se mide cuando el S23 esté conectado.
- **Calidad en el teléfono** (`CamaraRostroDispositivo` en `lib/bordes/dispositivo.dart`):
  - Usa ML Kit Face Detection con `enableClassification: true`, `enableLandmarks: false`, `enableContours: false`, `enableTracking: false` y modo `accurate`. **No uso landmarks:** el recorte sale de la caja del rostro, con un margen del 35 %.
  - Reglas: con 0 rostros, `sinRostro`; con más de 1, `variosRostros`. Un giro horizontal (Y) o una inclinación (Z) de más de 20° da `noDeFrente`. Si algún ojo tiene una probabilidad menor que 0,4, `ojosCerrados`. Un ancho menor que el 20 % de la foto da `rostroPequeno`.
  - Los valores se cambian con `--dart-define`: `ROSTRO_GIRO_MAX`, `ROSTRO_OJOS_MIN` y `ROSTRO_ANCHO_MIN`.
  - Ningún resultado de la detección se registra ni sale de la función.
- **Recorte:** se decodifica con `image`, se aplica la orientación EXIF, se recorta, se reduce a 720 px como máximo y se codifica en JPEG de 1 MB o menos. Corre en otro isolate y vive solo en memoria. La foto se borra en un `finally`, pase o no la calidad.
- **Envío:** multipart con `motivo_codigo`, `motivo_texto` (solo con "Otro") y `captura` (`image/jpeg`), con un límite de 15 s.
- El aviso de OCR-01 tiene el texto de CONTRATO-HU-04 v8.
- `Dependencias.camaraRostro` es **opcional**, para no romper las pruebas que ya construyen `Dependencias`. Sin cámara, "Continuar a cámara" lleva a ROS-08.

### Cámara de prueba (decisión 17)

- `CamaraRostroDispositivo.deCarpeta(carpeta)`. Antes de cada "Capturar": `camara.siguiente = "archivo.jpg"`. Copia el archivo a un temporal (el original no se toca), corre ML Kit y el recorte reales, y borra el temporal en el `finally`.
- **Carpeta propuesta en el S23:** `/storage/emulated/0/Android/data/pe.prototipo.movilbuscador/files/rostros-prueba`. Es la carpeta externa propia de la app: queda fuera de `/data/data/<pkg>`, así que R8 no ve las fotos de prueba. Se carga con `adb push` desde `PRUEBAS_ROSTROS_DIR` y se borra con `adb shell rm -rf`. **Todavía no está verificada en el S23**, porque el teléfono no estaba conectado. Si Android 16 no deja escribir ahí con `adb`, la alternativa es `/data/local/tmp` más `run-as cp`.
- **Arranque desde `integration_test`:** como `lib/main.dart`, pasando `camaraRostro: CamaraRostroDispositivo.deCarpeta(ruta)`. Se corre con `flutter test integration_test/<archivo>.dart -d <serie> --dart-define=API_URL=https://localhost:8443` y `adb reverse tcp:8443 tcp:8443`. El permiso de cámara es el real (`pm grant` y `pm revoke`). Se lo pasé al TESTER por herdr.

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
