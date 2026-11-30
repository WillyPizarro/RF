# CONTRATO — HU-05 Verificar un rostro y recibir posibles coincidencias (escenarios 1 a 7, motor separado)

**Tipo:** Feature
**Versión:** v1.8 (**PROPUESTA**, pendiente de aprobación del humano vía PM)
**Estado v1.4:** aprobada (humano vía PM, 2026-11-25), con el H9 ajustado por el ARCH · **v1.5:** aprobada (humano vía PM, 2026-11-26): el motor va al VPS y los umbrales de demo quedan como "no calibrados" · **v1.7 aprobada (humano vía PM, 2026-11-30), sujeta a la revisión del UX:** ROS-02 ya no muestra el aviso de ML Kit solo; un botón a la izquierda de "Capturar" muestra la explicación a pedido (PA #31, respuesta del MININTER), como OCR-01 en CONTRATO-HU-04 v9. El UX revisa la pantalla del botón
**Estado:** Aprobado (2026-11-25, humano vía PM). Las 18 decisiones se aprobaron en bloque y las respuestas a las preguntas están en "Respuestas del humano"
**Origen:** `docs/hus/HU-05-verificar-rostro.md` (escenarios 1 a 7). Encargo del PM del 2026-11-25, autorizado por el humano: solo el contrato, sin código, en paralelo a la sesión 1 de DESPLIEGUE-01.
**Alcance:** los escenarios 1 a 7. Los escenarios 8 a 10 (foto con varias personas) quedan **fuera** del MVP por decisión del humano del 2026-11-24 (`PRD.md`, "Alcance del MVP con el stack del MININTER"). HU-06 (revisión) tiene su propio contrato, pero se prueba en el teléfono **en el mismo bloque** que esta HU (§9).

---

## Paquete de contexto

| Fuente | Por qué entra |
|---|---|
| HU-05, escenarios 1 a 7, supuestos y puntos abiertos | La historia y sus criterios |
| HU-06, escenarios 1, 3 y 4 | Esta HU crea la revisión pendiente, y su vencimiento a las 24 h afecta a la captura (decisión 9) |
| TECH-DESIGN.md › Criterios › Verificación facial, Modelo de datos y Matriz de tratamiento | Bandas, `captura_rechazada`, como máximo 3 candidatos, score solo en la bitácora, `captura_pendiente`, eventos y p95 |
| TECH-DESIGN.md › Modelos biométricos fijados | OpenCV `5.1.0.95`, YuNet `2026may` y SFace `2021dec`, con sus SHA-256 |
| ADR-0004 | Lista acotada, calidad en dos pasos, bandas y cómo se fijan los umbrales, y la **prueba de OpenCV 5.1 en la imagen Linux**, requisito de este contrato |
| ADR-0019 | El motor es el servicio interno `motor`, con su contrato en `contratos/motor/`. No guarda nada, no tiene puerto público y, si falla, la API responde con un error controlado |
| ADR-0008 | La captura se guarda solo si hay candidato, cifrada y por 24 h como máximo; la app no guarda nada |
| ADR-0014 | La comparación no se reintenta; un error nunca da un resultado negativo |
| ADR-0005 | La bitácora se escribe antes de responder (*fail-closed*) |
| ADR-0003, CONTRATO-HU-02 | Solo el rol `agente` consulta; otro rol recibe `403 SIN_PERMISO` |
| ADR-0011 | Catálogo de motivos más "Otro" de al menos 10 caracteres; p95 ≤ 5 s con 20 usuarios |
| ADR-0017 | Flutter: `camera` con `takePicture()`, ML Kit en el dispositivo detrás de una interfaz Dart, el JPEG temporal se borra en un `finally` |
| ADR-0015 | El recorte en el dispositivo; el servidor sigue exigiendo un solo rostro |
| CONTRATO-HU-03 | Nombres ya fijados: `motivo_codigo`, `motivo_texto`, `MOTIVO_REQUERIDO`, `SOLICITUD_INVALIDA`, `SERVICIO_NO_DISPONIBLE` y la forma de `ErrorRespuesta` |
| CONTRATO-HU-04 **v9** §3 | La explicación de ML Kit a pedido: sin aviso automático ni texto fijo, un botón ⓘ a la izquierda de "Capturar", "Entendido" o "atrás" la cierran sin salir, y nada en memoria, teléfono, API ni bitácora (**v1.7**; reemplaza la fila de la v7) |
| `PRD.md` PA #31, respuesta del MININTER (`2ca8cd8`, 2026-11-30) (**v1.7**) | Sin aviso de ML Kit en cada foto ni fijo; un botón a la izquierda que muestra la explicación al pulsarlo. El ARCH evalúa si el envío se puede bloquear |
| CONTRATO-HU-08 | `GET /galeria`, `GET /personas/{id}` y sus fotos; carga desde `SIM_FOTOS_DIR`; nombres `<persona_id>__<n>.jpg` |
| CONTRATO-MIGRACION-FLUTTER v1.5 | Cliente `ok_http` y nada guardado en el teléfono |
| `docs/contratos/PENDIENTES.md` | La carga JPEG antes de las fotos con consentimiento, OpenCV 5.1 en el contenedor, ML Kit Face Detection y su aviso, y que "identificado" se busca solo en `apps/`, `services/` y `contratos/` |
| `docs/arch/evaluaciones/HU-05-telemetria-face-detection.md` (**v1.2**) | Lo que envía ML Kit Face Detection (opción A confirmada para el rostro), la minimización y la verificación de red en el bloque |
| Wireframes ROS-01 a ROS-09 (`docs/ux/wireframes/HU-05-verificar-rostro.md`) | Textos y comportamiento de las pantallas |

## Interfaz observable

1. **API:** `POST /v1/consultas/rostro`, a través del proxy (NGINX).
2. **Servicio `motor`:** su contrato OpenAPI en `contratos/motor/motor.yaml`. Solo es visible en la red interna de Docker.
3. **Fuentes:** `GET /galeria`, `GET /personas/{id}` y `GET /personas/{id}/fotos/{foto_id}` del simulador (CONTRATO-HU-08). No cambian.
4. **Base de datos:** las tablas `consulta`, `candidato`, `revision`, `captura_pendiente` y `bitacora`.
5. **App:** las pantallas ROS-01 a ROS-09 y el botón "Verificar rostro" de HOME-01.

## Comportamiento

### 1. Consultar rostro (API)

**Entrada**

```text
POST /v1/consultas/rostro
Authorization: Bearer <token de agente>
Content-Type: multipart/form-data
  captura        archivo image/jpeg (el recorte del rostro, ≤ 1 MB)
  motivo_codigo  texto (catálogo de GET /v1/motivos)
  motivo_texto   texto (obligatorio si motivo_codigo = otro)
```

**Casos**

| Caso | Entrada | Salida esperada | Origen |
|---|---|---|---|
| Posible coincidencia | Recorte de una persona de la galería; el score más alto es ≥ el umbral alto | `200` `{"consulta_id":"…","resultado":"candidato","estado":"pendiente_revision","motivo":{"codigo":"…","texto":…},"consultado_en":"<ISO 8601 UTC>"}`. **Sin score ni datos del candidato.**<br>• `consulta`: `tipo = rostro`, `resultado = candidato`, `estado = pendiente_revision`.<br>• `candidato`: entre 1 y 3 filas, en orden de score.<br>• `revision`: una fila `pendiente`, con `vence_en` = creada + `CAPTURA_RETENCION_S`.<br>• `captura_pendiente`: **una** fila cifrada.<br>• Bitácora `CONSULTA_ROSTRO` con `resultado`, `score` (el más alto), `version_modelo`, `version_umbral`, `captura_id` y `consulta_id` | Gherkin 1 · TDD · ADR-0004 §1 y §5 · ADR-0008 · DECISIÓN PROPUESTA 1 y 2 |
| No concluyente | umbral bajo ≤ score más alto < umbral alto | `200` con `"resultado":"no_concluyente"` y `"estado":"completada"`. Sin filas en `candidato`, `revision` ni `captura_pendiente`. Bitácora `CONSULTA_ROSTRO` con el score | Gherkin 3 · ADR-0004 §4 · ADR-0008 |
| Sin coincidencia | score más alto < umbral bajo | `200` con `"resultado":"sin_coincidencia"` y `"estado":"completada"`. Sin filas en `candidato`, `revision` ni `captura_pendiente`. Bitácora `CONSULTA_ROSTRO`. **Nunca** "sin requisitoria" | Gherkin 4 · ADR-0004 §4 |
| Rechazada en el servidor | El motor no encuentra exactamente 1 rostro en el recorte, o la imagen es borrosa o tiene mala exposición | `200` `{"consulta_id":"…","resultado":"captura_rechazada","estado":"completada","rechazo":{"codigo":"<sin_rostro|varios_rostros|borrosa|exposicion>","mensaje":"<texto de §6>"},…}`. **No se compara.** Sin filas en `candidato`, `revision` ni `captura_pendiente`. Bitácora `CAPTURA_RECHAZADA` con `parametros.rechazo` y sin score | Gherkin 2 · ADR-0004 §3 · TDD (criterio de calidad del servidor) · DECISIÓN PROPUESTA 3 |
| Sin motivo | Falta `motivo_codigo`, viene vacío o no está en el catálogo activo | `422 MOTIVO_REQUERIDO` "Indique el motivo de la consulta". **No llama al motor** · sin evento | Regla 2 · CONTRATO-HU-03 |
| "Otro" corto | `otro` con un `motivo_texto` recortado de menos de 10 caracteres | `422 MOTIVO_REQUERIDO` "Describa el motivo (mínimo 10 caracteres)". No llama al motor | ADR-0011 · CONTRATO-HU-03 |
| Captura ausente o no JPEG | Sin `captura`, vacía, o que no es un JPEG (se mira el contenido, no el nombre) | `422 SOLICITUD_INVALIDA`. No llama al motor · sin evento | DECISIÓN PROPUESTA 4 |
| Captura grande | Más de 1 MB (`CAPTURA_MAX_BYTES`) | `413 CAPTURA_DEMASIADO_GRANDE` "La captura es demasiado grande". No llama al motor. Si NGINX la corta antes de llegar a la API, la respuesta lleva el mismo código | DECISIÓN PROPUESTA 4 |
| Faltan el motivo y la captura | — | `422 MOTIVO_REQUERIDO`: primero el motivo | CONTRATO-HU-03, decisión 7 (mismo criterio) |
| Otro rol | `revisor` o `supervisor` | `403 SIN_PERMISO` y `ACCESO_DENEGADO`. No llama al motor | CONTRATO-HU-02 |
| Sin sesión | Sin token o con un token vencido | `401`, como en el resto de la API (CONTRATO-HU-01) | CONTRATO-HU-01 |

**Trazabilidad de versiones (v1.6, ADR-0019 punto 5):**
- **Todo** `CONSULTA_ROSTRO` (`candidato`, `no_concluyente` y `sin_coincidencia`) lleva en la bitácora el `version_modelo` y el `version_umbral` que devolvió el motor. Las columnas `version_modelo` y `version_umbral` de esa fila de `consulta` llevan los mismos valores.
- `CAPTURA_RECHAZADA` del servidor lleva el `version_modelo` de `/calidad` y `version_umbral` en `null`.
- `version_modelo` incluye la versión de OpenCV y los nombres de los dos archivos de modelo (ADR-0004), por ejemplo `opencv-5.1.0.95+yunet-2026may+sface-2021dec`.
- La regla de recalibrar ante un cambio de motor, modelo, preprocesamiento, cámara o fotos de referencia es de **proceso** (ADR-0019 punto 5): no es una prueba de este contrato.

### 2. Errores del motor (Gherkin 5)

| Caso | Cómo se provoca | Salida esperada | Origen |
|---|---|---|---|
| Motor caído | El contenedor `motor` está detenido | `503` `{"codigo":"MOTOR_NO_DISPONIBLE","mensaje":"No se pudo completar la verificación; intente nuevamente",…}`. **Sin reintento** (1 llamada) | Gherkin 5 · ADR-0014 · ADR-0019 §2 |
| Motor lento | El motor no responde en `MOTOR_TIMEOUT_S` (8 s) | `503 MOTOR_NO_DISPONIBLE` en ≤ 9 s | ADR-0014 · DECISIÓN PROPUESTA 5 |
| Motor sin galería | El motor arrancó pero todavía no tiene la galería cargada, o la galería del simulador está vacía o falla | `503 MOTOR_NO_DISPONIBLE`. **Nunca** `sin_coincidencia`: comparar contra una lista vacía no es una lista consultada | Regla 7 · ADR-0019 Consecuencias · DECISIÓN PROPUESTA 6 |
| Respuesta fuera de contrato | El motor responde algo que no cumple `contratos/motor/motor.yaml` | `502` `{"codigo":"MOTOR_RESPUESTA_INVALIDA","mensaje":"No se pudo completar la verificación; intente nuevamente",…}` | ADR-0006 §3 (mismo criterio que las fuentes) · CONTRATO-HU-03 decisión 8 |
| Evento de error | Cualquiera de los cuatro | Bitácora `ERROR_FUENTE` con `parametros.fuente = "motor"`, `resultado = "error"`, `codigo_error`, `id_traza` y `consulta_id`. En `consulta`: `resultado = error` y `estado = error`. Sin filas en `captura_pendiente` | Gherkin 5 ("el error queda registrado") · ADR-0005 · TDD |
| Vuelve el motor | El motor arranca después de un error | La consulta siguiente funciona normal | ADR-0014 (sin *circuit breaker*) |
| Bitácora caída | Falla la escritura de la bitácora (forma de CONTRATO-HU-07 §3) | `503 SERVICIO_NO_DISPONIBLE`, sin resultado. Si era un candidato, **no queda** una fila en `captura_pendiente` | ADR-0005 §2 · ADR-0008 |

### 3. Servicio `motor` (ADR-0019)

| Caso | Salida esperada | Origen |
|---|---|---|
| Contrato propio | `contratos/motor/motor.yaml` (OpenAPI 3.1) con `POST /comparar` (recorte JPEG → banda, hasta 3 candidatos con score, `version_modelo`, `version_umbral` y `version_galeria`), `POST /calidad` (recorte → aceptado o el código de rechazo de §1) y `GET /salud`. Lo escribe el DEV y queda **antes** del código | ADR-0019 §2 · DECISIÓN PROPUESTA 7 |
| Sin puerto público | `docker compose port motor <puerto>` sin salida, y la PC no se puede conectar al motor. La API sí lo alcanza por la red interna | ADR-0019 §2 |
| No guarda nada | En el contenedor `motor` no queda ningún archivo de imagen después de 20 consultas (sin volúmenes de escritura para capturas) | ADR-0019 §2 · ADR-0008 |
| Versiones fijadas (**OpenCV 5.1 en Linux**) | `GET /salud` del motor, desde la red interna, responde `{"estado":"listo","version_opencv":"5.1.0.95","modelos":{"detector":{"archivo":"face_detection_yunet_2026may.onnx","sha256":"ebafce4e…f0f0"},"reconocedor":{"archivo":"face_recognition_sface_2021dec.onnx","sha256":"0ba9fbfa…4e79"}},"version_galeria":"…","personas":N,"version_umbral":"…"}`. Con el motor arriba, una comparación sobre una imagen generada en tiempo de ejecución termina sin error de API de OpenCV (la constante `cv.FaceRecognizerSF_FR_COSINE`, `alignCrop` de 112×112 y `feature` de 1×128) | ADR-0004 "Requisito del contrato de HU-05" · PENDIENTES · DECISIÓN PROPUESTA 7 |
| Arranque | Mientras carga los modelos y calcula los embeddings de la galería, `GET /salud` responde `"estado":"cargando"` y la API devuelve `503 MOTOR_NO_DISPONIBLE` (§2) | ADR-0019 Consecuencias |
| Caché de la galería | Si cambia `version` en `GET /galeria`, el motor recalcula los embeddings antes de la comparación siguiente. Nunca compara contra embeddings de otra versión de la galería ni de otro modelo | ADR-0004 §2 · ADR-0006 · TDD `embedding_galeria` |
| Umbrales configurables | `MOTOR_UMBRAL_ALTO`, `MOTOR_UMBRAL_BAJO` y `MOTOR_UMBRAL_VERSION` en `infra/.env.example`, marcados **PROVISIONALES, sin calibrar**. Cambiarlos no requiere tocar código, y `version_umbral` llega a la bitácora | ADR-0004 §4 · ADR-0011 · DECISIÓN PROPUESTA 8 |
| En el VPS (**v1.5**) | `motor` está también en `infra/docker-compose.vps.yml`, **sin puertos**, sin perfil (es un servicio más, no una herramienta) y sin las pruebas montadas. La lista de servicios del VPS de CONTRATO-DESPLIEGUE-01 §1 suma `motor` (ADR-0019, que lo agrega al despliegue). La memoria del VPS con el motor se mide en la fase B2 | Rojos (e) y (f) de la M-2, "el contrato no lo decía" · decisión del humano (2026-11-26, opción A) · **v1.5** |
| Reemplazable | Con `MOTOR_URL` apuntando a un doble que cumple `contratos/motor/motor.yaml`, la API responde las mismas formas de §1 y §2, sin cambios en la app ni en el código | ADR-0019 §3 · HU-08 esc. 2 (mismo patrón) |

### 4. Retención de la captura (ADR-0008)

| Caso | Salida esperada | Origen |
|---|---|---|
| No candidato | Con `no_concluyente`, `sin_coincidencia`, `captura_rechazada` o un error, no queda **ninguna** fila en `captura_pendiente` ni ningún archivo de imagen en el contenedor `api` | ADR-0008 §1 · TDD |
| Candidato, cifrada | La fila de `captura_pendiente` no contiene los bytes del JPEG enviado: no empieza con `FF D8`, y el JPEG no aparece en ella ni en base64. La llave viene de `CAPTURA_LLAVE`, que no se versiona | ADR-0008 §1 · regla 8 |
| Vencimiento a las 24 h | Al cumplirse `CAPTURA_RETENCION_S` (por defecto 86 400; en las pruebas, unos pocos segundos):<br>• la fila de `captura_pendiente` se **borra**;<br>• la revisión pasa a `vencida` y la consulta a `estado = vencida`;<br>• la bitácora registra `CAPTURA_ELIMINADA` (con `parametros.causa = "vencimiento"` y `captura_id`) y `REVISION_VENCIDA`.<br>El proceso periódico corre cada `CAPTURA_PURGA_CADA_S` (por defecto 300) | ADR-0008 §1 · HU-06 esc. 4 · DECISIÓN PROPUESTA 9 |
| Nada de la imagen en la bitácora | Ningún evento lleva la imagen ni su base64 | ADR-0005 · TDD |

### 5. Calidad en el dispositivo (Gherkin 2)

ML Kit Face Detection se usa en el teléfono, sobre la foto tomada y **antes de enviar nada**.

**Minimización (v1.2, evaluación del ARCH §3, aprobada por el humano):**
- Variante **empaquetada**: `com.google.mlkit:face-detection` declarado **directo**, nunca la variante que baja el modelo por Google Play services. **v1.4:** que aparezca la dependencia **transitiva** `com.google.android.gms:play-services-mlkit-face-detection` no la vuelve *thin*: la variante la define de dónde sale el detector (guía oficial de ML Kit Face Detection para Android, leída por el ARCH el 2026-11-25). Es el mismo patrón que el OCR, y la red de la sesión 1 de DESPLIEGUE-01 solo mostró `firebaselogging`. Lo que hace la transitiva en tiempo de ejecución queda NO VERIFICADO; lo cubren H7 y H9.
- Sin contornos (`enableContours: false`) y sin seguimiento (`enableTracking: false`).
- Con clasificación, para los ojos. Los landmarks van apagados, salvo que el recorte los necesite: el DEV lo justifica en su entrega.
- **Ningún resultado de la detección** llega a `logcat`, a la bitácora ni a la API. A la API viaja solo el recorte JPEG.

| Caso | Salida visible | Origen |
|---|---|---|
| Sin rostro | ROS-03 "No se detectó un rostro". No se envía nada | Gherkin 2 · ROS-03 |
| Más de un rostro | ROS-03 "Hay más de una persona en la foto", con la nota "Acérquese a una sola persona y repita la captura." No se envía nada (E8 no se construye) | DECISIÓN PROPUESTA 10 · pregunta 6 |
| De perfil o inclinado | Con un giro horizontal o una inclinación de más de 20°: ROS-03 "Mire de frente". No se envía nada | Gherkin 2 · ADR-0004 §3 · DECISIÓN PROPUESTA 11 |
| Ojos cerrados | Si la probabilidad de ojos abiertos es menor que 0,4 en alguno de los dos ojos: ROS-03 "Abra los ojos". No se envía nada | ADR-0004 §3 · DECISIÓN PROPUESTA 11 |
| Rostro pequeño | Si el ancho del rostro es menor que el 20 % del ancho de la foto: ROS-03 "Acérquese más". No se envía nada | ADR-0004 §3 · DECISIÓN PROPUESTA 11 |
| Pasa | La app recorta el rostro con un margen, lo envía como JPEG de 1 MB o menos y muestra ROS-04 | ADR-0015 (recorte en el dispositivo) · DECISIÓN PROPUESTA 4 |
| Minimización (**v1.2**, verificación **v1.4**) | En el APK, la variante empaquetada, verificada por tres cosas: (1) `com.google.mlkit:face-detection` declarado directo en el build; (2) el detector nativo dentro del APK (`lib/*/libface_detector_v2_jni.so`); (3) el manifest fusionado **sin** `com.google.mlkit.vision.DEPENDENCIES` con `face`. ~~"sin `play-services-mlkit-face-detection` en las dependencias"~~: viene como transitiva y no indica la variante. Después de R1 a R3, `adb logcat -d` sin coordenadas, ángulos ni probabilidades de la detección, y el cuerpo que recibe la API sin campos aparte del recorte y el motivo | Evaluación del ARCH §3 y §5 · **v1.2** · escala del DEV y respuesta del ARCH (2026-11-25) · **v1.4** |
| Nada en el teléfono | La foto tomada y el recorte se borran en un `finally`, pase o no la calidad. No queda nada en la galería, la caché, el disco ni el almacenamiento seguro (`almacen.leerTodo()` sin claves nuevas) | ADR-0008 §1 · ADR-0017 · CONTRATO-HU-04 (mismo patrón) |

### 6. App: pantallas

| Pantalla | Acción o respuesta | Resultado visible | Origen |
|---|---|---|---|
| HOME-01 (agente) | — | "Verificar rostro" se **habilita** y abre ROS-01 | CONTRATO-HU-02 |
| ROS-01 | — | Título "Verificar rostro", "1 de 2". Selector "Motivo de consulta *" con el catálogo de `GET /v1/motivos` (el mismo componente de PLA-01) y "Describa el motivo *" si se elige "Otro". Botón "Continuar a cámara". **Sin** campo "Identidad declarada" (PA #7: lista acotada, ADR-0004) | ROS-01 · ADR-0004 |
| ROS-01 | Sin motivo, o "Otro" corto | Los mensajes de PLA-02. La cámara **no** se abre | ROS-01 · regla 2 |
| ROS-01 sin catálogo | `GET /v1/motivos` falla | El error de PLA-07, con "Reintentar" y "Volver" | CONTRATO-HU-03 v4 |
| ROS-02 | — | Visor de la cámara **trasera** con el óvalo guía, "2 de 2", "Rostro de frente, buena luz." y "Capturar". Sin video, sin galería y sin cargar una foto. El texto "Si hay varias personas, después elegirá una." **no** aparece, porque E8 no se construye | ROS-02 · ADR-0017 · decisión 10 |
| Explicación de ML Kit (**v1.7**; reemplaza la fila del aviso de la v1.2) | Se abre ROS-02, cualquier vez | Igual que OCR-01 en CONTRATO-HU-04 v9 §3: **ninguna** tarjeta ni texto fijo sobre ML Kit al abrir el visor, y "Capturar" activo desde el principio. Un botón con el ícono ⓘ a la **izquierda** de "Capturar", en la misma fila, con la etiqueta de accesibilidad "Datos que usa ML Kit", abre la tarjeta con el texto de la decisión 12 y "Entendido". Mientras se ve, "Capturar" no responde. "Entendido" o "atrás" la cierran y la app sigue en ROS-02, con el mismo motivo. Se abre cada vez que se toca el botón y nunca sola: sin marca de "visto" en memoria ni en el teléfono, sin solicitud a la API y sin evento en la bitácora. En ROS-09 no hay botón ni tarjeta | PA #31 · CONTRATO-HU-04 v9 (decisiones 6 a 8) · DECISIÓN PROPUESTA 12 · **v1.7** |
| ROS-03 | Rechazo en el dispositivo (§5) o `captura_rechazada` del servidor | ⚠, el motivo en grande y "La captura no se envió a comparar.", con "Repetir captura", que vuelve a ROS-02 con el mismo motivo. **No muestra la foto** | ROS-03 · Gherkin 2 |
| ROS-03 (servidor) | `rechazo.codigo` | `sin_rostro` → "No se detectó un rostro" · `varios_rostros` → "Hay más de una persona en la foto" · `borrosa` → "Imagen borrosa" · `exposicion` → "Más luz" | ROS-03 · DECISIÓN PROPUESTA 3 |
| ROS-04 | Mientras espera | "Comparando con la lista de prueba…". Sin botón para enviar de nuevo | ROS-04 |
| ROS-05 | `candidato` | Bloque ámbar con "Posible coincidencia — requiere revisión", "Esto no es una identificación. Un revisor debe validar la coincidencia.", "Estado: Pendiente de revisión", "Motivo: …", "Consultado: dd/mm/aaaa hh:mm" y "Nueva verificación". **Sin** score, sin datos del candidato y sin "Revisar ahora". El botón "Ver en mis verificaciones" llega con HU-06 | Gherkin 1 · ROS-05 · HU-06 esc. 3 · ADR-0003 |
| ROS-06 | `no_concluyente` | Bloque gris azulado con "No concluyente — verifique por otros medios" y "Nueva verificación" | Gherkin 3 · ROS-06 |
| ROS-07 | `sin_coincidencia` | Bloque gris neutro con "Sin coincidencia en la lista consultada", "La comparación se hizo solo contra la lista disponible." y "Nueva verificación". **Sin verde ni ✓**, y nunca "persona sin requisitoria" | Gherkin 4 · ROS-07 |
| ROS-08 | `503`, `502`, error de red, tiempo agotado (`ok_http`, 15 s) o cualquier respuesta inesperada | ⚠, "No se pudo completar la verificación; intente nuevamente", "Repetir captura" (vuelve a ROS-02 con el mismo motivo) y "Volver". **Ninguno** de los tres resultados | Gherkin 5 · ROS-08 · regla 7 |
| `403` | `SIN_PERMISO` | ERR-01 de CONTRATO-HU-02 | CONTRATO-HU-02 v3 |
| ROS-09 (E6) | Sin permiso de cámara al tocar "Continuar a cámara" | 📷, "La app no tiene permiso para usar la cámara.", "Sin ese permiso no se puede verificar el rostro.", "Para darlo: Ajustes › Aplicaciones › Movil Buscador › Permisos › Cámara.", "Abrir ajustes" (abre los ajustes de la app) y "Volver al inicio". Sin galería ni otra vía de captura. **No se envía nada y no se registra nada** (PA #29, provisional) | Gherkin 6 · ROS-09 · DECISIÓN PROPUESTA 13 |
| ROS-09 (E7) | El permiso se retiró desde los ajustes antes de capturar, y el usuario vuelve a ROS-02 o toca "Capturar" | La misma ROS-09. No se envía ni se registra nada. Android termina el proceso al retirar un permiso, así que la app vuelve con la sesión retomada (CONTRATO-MIGRACION-FLUTTER §1.2) | Gherkin 7 · ROS-09 · decisión 13 |
| Volver de ajustes con el permiso | El usuario da el permiso y vuelve | Si la app sigue en memoria, vuelve a ROS-02 **con el mismo motivo**. Si Android recreó la actividad o terminó el proceso, el motivo se pide de nuevo en ROS-01. No se guarda en el teléfono (PA #30, provisional) | DECISIÓN PROPUESTA 14 · ADR-0013 |
| Aviso de OCR-01 (HU-04, **v1.2**) | La primera vez que se abre OCR-01 en la sesión | El texto del aviso de CONTRATO-HU-04 cambia a "…pero sí le envía datos técnicos del teléfono y de uso, y un código de esta instalación." (CONTRATO-HU-04 **v8**), para que los dos avisos digan lo mismo. El resto del comportamiento de OCR-01 no cambia. **v1.7:** el texto sigue igual, pero OCR-01 ya no lo muestra solo: queda a pedido, con el botón de CONTRATO-HU-04 v9 | Evaluación del ARCH §4 · decisión 4 del humano (2026-11-25) · **v1.2** · PA #31 · **v1.7** |
| Palabra prohibida | En toda la app | "identificado" no aparece en ninguna pantalla | Regla 1 · Gherkin 1 |

### 7. Datos de la galería y fotos

| Caso | Salida esperada | Origen |
|---|---|---|
| **JPEG en el simulador (antes de las fotos con consentimiento)** | Un JPEG generado en tiempo de ejecución, puesto en `SIM_FOTOS_ORIGEN` como `SIM-P-0001__1.jpg`, aparece en `GET /galeria`. `GET /personas/SIM-P-0001/fotos/SIM-P-0001__1` lo devuelve con `Content-Type: image/jpeg`, con los mismos bytes, y la respuesta se valida contra `contratos/fuentes/requisitorias-personas.yaml`. **Las fotos con consentimiento no se cargan hasta que esta prueba esté en verde** | PENDIENTES (condición del humano, 2026-11-19) · CONTRATO-HU-08 §4 bis |
| Sin fotos en el repositorio | `git ls-files` no tiene ningún archivo de imagen fuera de `apps/movil/assets/` y de `apps/movil/android/app/src/main/res/` (**solo** íconos generados de la app, como `ic_launcher_*.png`; nunca fotos de personas) (**v1.3**). Las fotos de rostros para las pruebas viven **fuera** del repositorio, en `PRUEBAS_ROSTROS_DIR` | Regla 8 · CONTRATO-HU-08 v2 C3 · DECISIÓN PROPUESTA 15 |

### 8. Transversales

| Caso | Salida esperada | Origen |
|---|---|---|
| Palabra prohibida | `git grep -niw identificado -- apps services contratos` sin resultados | Regla 1 · PENDIENTES |
| Desempeño | p95 ≤ 5 s con 20 usuarios concurrentes, de la subida a la respuesta. Se mide en el VPS de referencia durante la fase de pruebas, **fuera del veredicto**, igual que el p95 de HU-03 | ADR-0011 · CONTRATO-HU-03 decisión 10 · DECISIÓN PROPUESTA 16 |
| Logs | Los logs de `api`, `motor` y `proxy` no contienen la imagen ni su base64 (búsqueda de `/9j/` y de las cabeceras JPEG después de una consulta) | ADR-0014 (logs sin imágenes) |

## 9. Pruebas en el teléfono: bloque HU-05 + HU-06

**Una sola sesión con el humano** para las dos HU, cuando estén entregadas las dos y la carga JPEG (§7) esté en verde. Se hace igual que la M-14 de la migración y la M-5 de DESPLIEGUE-01: el DEV corre los `adb`, el humano opera el teléfono y los pasos del humano van por el LEAD y el PM.

### 9.1 Automatizado con `integration_test` en el S23 (lo escribe el TESTER y lo corre el DEV por `adb`, sin el humano)

Requisito para el DEV (**DECISIÓN PROPUESTA 17**): la app se puede arrancar desde `integration_test` con una **cámara de prueba** detrás de la misma interfaz Dart (ADR-0017). Esa cámara entrega un JPEG leído de una carpeta del teléfono. La carpeta se copia con `adb push` desde `PRUEBAS_ROSTROS_DIR`, fuera del repositorio, y se borra al terminar. ML Kit Face Detection, el recorte, la API, NGINX y el motor son los **reales**. Si el S23 no deja leer esa carpeta, el DEV lo dice en su entrega y se busca otra con el LEAD.

| Recorrido | Cubre | Por qué en el teléfono |
|---|---|---|
| R1 · Rechazos en el dispositivo | Las fotos sin rostro, con 2 rostros, de perfil, con los ojos cerrados y con el rostro pequeño muestran el ROS-03 que les toca, y la API **no** registra nada | Usa ML Kit Face Detection real |
| R2 · Tres resultados | Personas de la galería (candidato), una cerca del umbral (no concluyente, si el set lo permite) y una que no está (sin coincidencia), cada una con ROS-05, ROS-06 o ROS-07 y su evento en la bitácora | El recorrido completo, con el recorte real |
| R3 · Rechazo del servidor | Una foto borrosa que pasa ML Kit y que el motor rechaza da ROS-03 "Imagen borrosa" | El recorte real hacia el motor real |
| R4 · Motor caído | Con `motor` detenido: ROS-08, el evento `ERROR_FUENTE` y nunca un resultado | La app real y el error real |
| R5 · Explicación a pedido (**v1.7**) | Al abrir ROS-02 no aparece ninguna tarjeta y "Capturar" funciona sin abrirla; el botón ⓘ la abre, "Capturar" no responde mientras se ve, y "Entendido" y "atrás" la cierran sin salir de ROS-02 | La misma lógica que OCR-01 en CONTRATO-HU-04 v9, pero en la pantalla real de ROS-02 |
| R6 · Sin permiso (E6, negado del todo) (**v1.8**) | Antes de la prueba: `adb shell pm revoke pe.prototipo.movilbuscador android.permission.CAMERA` **y** `adb shell pm set-permission-flags pe.prototipo.movilbuscador android.permission.CAMERA user-fixed` ("no volver a preguntar"). Después, "Continuar a cámara" muestra ROS-09 **sin** el diálogo de Android, y nada llega a la API. Al terminar: `pm clear-permission-flags … user-fixed` y `pm grant`. **v1.8:** con `revoke` solo, Android vuelve a mostrar su diálogo y la app espera la respuesta, lo cual es correcto: el camino con el diálogo ("No permitir") lo cubre H3 con el humano | Permiso real de Android · ROJO R6 de la sesión corta (2026-11-30) · **v1.8** |
| R7 · HU-06 en el mismo teléfono | El agente deja un candidato, sale, entra el revisor, ve la cola, decide sin motivo (rechazo) y con motivo (se guarda), y el agente vuelve a entrar y ve el resultado | Dos roles en secuencia, sin otro teléfono |
| R8 · Nada en el teléfono | Después de R1 a R7: `adb shell run-as pe.prototipo.movilbuscador find . -name '*.jpg' -o -name '*.jpeg'` sin resultados, sin archivos nuevos en `cache/` y sin claves nuevas en el almacenamiento seguro | Disco real del teléfono |

### 9.2 Con el humano (lo que no se puede automatizar), unos 60 a 75 minutos

| Paso | Qué hace el humano | Cubre |
|---|---|---|
| H1 | Una captura en vivo de un integrante del equipo **que está en la galería y firmó el consentimiento** → ROS-05 | E1 con la cámara real, la luz y la distancia de campo |
| H2 | Una captura de perfil y otra a contraluz | E2 en vivo (UX: el motivo se lee bien) |
| H3 | El diálogo de permiso de Android: **Denegar** en el primer uso, y después dar el permiso desde "Abrir ajustes" y volver | E6 con el diálogo real, PA #30 |
| H4 | Retirar el permiso desde Ajustes con la app abierta y volver | E7 (Android termina el proceso) |
| H5 | El revisor decide sobre el candidato de H1, y el agente ve el resultado (HU-06) | HU-06 E1 en vivo |
| H6 | Capturas de pantalla ROS-01 a ROS-09 y las de HU-06 para el UX | Revisión UX |
| H7 (**v1.2**) | La cola de telemetría (`datatransport`) después de capturar rostros: ninguna imagen y ningún dato de la detección. Para el ARCH, también: cuántos eventos nuevos hay, su `transport_name`, el tamaño de cada payload y las claves de los metadatos, sin valores. **v1.4:** en los metadatos aparece **solo** el UUID de instalación y **ningún identificador del dispositivo** | Evaluación del ARCH §5 |
| H8 (**v1.2**) | **Nivel 1 de red, reducido** (unos 20 min). PCAPdroid con filtro por la app y por `com.google.android.gms`, solo con capturas de rostro: dominios, bytes y hora, y si Google Play services descarga algo de Face Detection. Se espera solo `firebaselogging.googleapis.com` desde la app. **Nivel 2 condicional**, con el criterio de la M-6 de DESPLIEGUE-01: solo si la app muestra tráfico hacia Google. La limpieza siempre | Evaluación del ARCH §5 · decisión 2 del humano (2026-11-25) |
| H9 (**v1.4**) | **Instalación limpia en modo avión:** se desinstala la app, se instala el APK, se activa el modo avión (sin Wi-Fi ni datos) y se abre ROS-02 por primera vez. ML Kit tiene que detectar el rostro en el **primer uso, sin red** (la variante *thin* no daría resultado sin la descarga). Ajuste del ARCH: el modo avión se activa **antes** de abrir la app por primera vez, con `adb reverse tcp:8443 tcp:8443` activo. El modo avión no corta el `reverse` (sección 10 de la sesión S23 de la migración), así que la API llega por USB (login, motivos y consulta) y Google no es alcanzable. Para confirmar que no hubo salida a Internet: después de forzar el job, la cola `datatransport` sigue con eventos pendientes | Respuesta del ARCH sobre la variante (2026-11-25) |

**Lo que sale de la sesión con el humano gracias a 9.1:** las variantes de calidad, los tres resultados, el motor caído, el aviso y la comprobación del disco. La sesión baja de unas 2,5 h (como la de la migración) a unos 80 a 95 minutos, con H8 (**v1.2**). Si corre el nivel 2, suma de 60 a 90 minutos.

**Fuera del teléfono** (pruebas del TESTER contra la API, el motor y la base, sin el humano): §1 a §4, §7 y §8. El vencimiento a las 24 h se prueba con `CAPTURA_RETENCION_S` corto, nunca esperando 24 h.

## Nombres que no se negocian

| Tipo | Valor exacto |
|---|---|
| Rutas | `POST /v1/consultas/rostro` · motor: `POST /comparar` · `POST /calidad` · `GET /salud` |
| Campos de entrada | `captura` (multipart, `image/jpeg`) · `motivo_codigo` · `motivo_texto` |
| Campos de respuesta | `consulta_id` · `resultado` · `estado` · `motivo.codigo` · `motivo.texto` · `consultado_en` · `rechazo.codigo` · `rechazo.mensaje` |
| Resultados | `candidato` · `no_concluyente` · `sin_coincidencia` · `captura_rechazada` |
| Estados | `pendiente_revision` · `completada` · `vencida` · `error` |
| Códigos de rechazo | `sin_rostro` · `varios_rostros` · `borrosa` · `exposicion` |
| Códigos de error | `422 MOTIVO_REQUERIDO` · `422 SOLICITUD_INVALIDA` · `413 CAPTURA_DEMASIADO_GRANDE` · `503 MOTOR_NO_DISPONIBLE` · `502 MOTOR_RESPUESTA_INVALIDA` · `503 SERVICIO_NO_DISPONIBLE` · `403 SIN_PERMISO` |
| Eventos | `CONSULTA_ROSTRO` · `CAPTURA_RECHAZADA` · `ERROR_FUENTE` (`fuente = "motor"`) · `CAPTURA_ELIMINADA` · `REVISION_VENCIDA` · `ACCESO_DENEGADO` |
| Variables | `MOTOR_URL` · `MOTOR_TIMEOUT_S` (8) · `MOTOR_UMBRAL_ALTO` · `MOTOR_UMBRAL_BAJO` · `MOTOR_UMBRAL_VERSION` · `CAPTURA_MAX_BYTES` (1 048 576) · `CAPTURA_LLAVE` · `CAPTURA_RETENCION_S` (86 400) · `CAPTURA_PURGA_CADA_S` (300) · `PRUEBAS_ROSTROS_DIR` (solo pruebas, fuera del repositorio) |
| Textos de la app | "Verificar rostro" · "1 de 2" · "2 de 2" · "Continuar a cámara" · "Rostro de frente, buena luz." · "Capturar" · "La captura no se envió a comparar." · "Repetir captura" · "No se detectó un rostro" · "Hay más de una persona en la foto" · "Acérquese a una sola persona y repita la captura." · "Mire de frente" · "Abra los ojos" · "Acérquese más" · "Imagen borrosa" · "Más luz" · "Comparando con la lista de prueba…" · "Posible coincidencia — requiere revisión" · "Esto no es una identificación. Un revisor debe validar la coincidencia." · "Estado: Pendiente de revisión" · "No concluyente — verifique por otros medios" · "Sin coincidencia en la lista consultada" · "La comparación se hizo solo contra la lista disponible." · "No se pudo completar la verificación; intente nuevamente" · "Nueva verificación" · "Volver" · los textos de ROS-09 · "Abrir ajustes" · "Volver al inicio" · "Motivo:" · "Consultado:" |

## Rutas de cada rol

| Rol | Rutas | Origen |
|---|---|---|
| TESTER | `services/api/tests/`, `services/simuladores/tests/`, `apps/movil/test/`, `apps/movil/integration_test/`, `pruebas/datos/` (guion de la sesión, sin fotos) y **`services/motor/tests/`** | AGENTS.md · DECISIÓN PROPUESTA 18 |
| DEV | `services/api/` (salvo `tests/`), `apps/movil/` (salvo `test/` e `integration_test/`), `infra/`, `contratos/api/` (OpenAPI de `/v1/consultas/rostro`) y **`services/motor/` (salvo `tests/`) y `contratos/motor/`** | AGENTS.md · ADR-0019 · DECISIÓN PROPUESTA 18 |
| LEAD | Con la aprobación, la fila de `services/motor/` y `contratos/motor/` en `AGENTS.md` | AGENTS.md (solo LEAD o humano) |

## Avisos de contexto

- **La calibración de los umbrales no está hecha.** El ADR-0004 la ubica en la "prueba biométrica temprana", con fotos del equipo con consentimiento firmado. Sin ella, los umbrales del motor son provisionales y la demo con rostro muestra bandas sin respaldo (pregunta 1).
- **Consentimiento:** el ADR-0008 pide el consentimiento firmado y ampliado de cada integrante antes de cargar su foto. Sin él, la galería del demo queda vacía y el motor responde `MOTOR_NO_DISPONIBLE` (§2), nunca "Sin coincidencia" (pregunta 1).
- **NGINX (ADR-0018):** hay que subir el tamaño máximo del cuerpo para `/v1/consultas/rostro` a por lo menos 1 MB. Está en `infra/`, del DEV.
- **HU-07:** la vista de la bitácora del supervisor tiene que mostrar `CONSULTA_ROSTRO`, `CAPTURA_RECHAZADA`, `CAPTURA_ELIMINADA` y `REVISION_VENCIDA` sin la imagen. Si el score se muestra al supervisor es la pregunta 9.

## Decisiones propuestas (no venían en la tarea)

| # | Decisión | Por qué hace falta | Estado |
|---|---|---|---|
| 1 | `POST /v1/consultas/rostro` en multipart, con `captura` y el motivo, y una respuesta con la forma de la de placa | ADR-0007 pide la ruta, pero no la forma | Aprobada (humano, 2026-11-25) |
| 2 | Con candidato, el agente no ve el score ni datos del candidato (PA #15 y #22, por defecto "no se muestran", ROS-05) | HU-05: "el score no se muestra"; los datos del candidato no los decide la HU | Aprobada (humano, 2026-11-25) |
| 3 | `captura_rechazada` responde `200` con `rechazo.codigo` (`sin_rostro`, `varios_rostros`, `borrosa` o `exposicion`), se registra como `CAPTURA_RECHAZADA`, y cada código tiene su texto en la app | El TDD dice "con su motivo", pero no da los códigos | Aprobada (humano, 2026-11-25) |
| 4 | La app envía solo el **recorte** del rostro, en JPEG de 1 MB como máximo. Más grande → `413 CAPTURA_DEMASIADO_GRANDE`; sin JPEG → `422 SOLICITUD_INVALIDA` | Minimiza el dato sensible (ADR-0015, aplicado también a una sola persona) y evita rechazar a gente que pasa al fondo | Aprobada (humano, 2026-11-25) |
| 5 | `MOTOR_TIMEOUT_S = 8` en la API y 15 s en la app | Que el p95 de 5 s quepa con margen; ADR-0014 no fija un timeout para el motor | Aprobada (humano, 2026-11-25) |
| 6 | Galería vacía o motor sin galería → `503 MOTOR_NO_DISPONIBLE`, nunca `sin_coincidencia` | Regla 7: sin lista no hay "lista consultada" | Aprobada (humano, 2026-11-25) |
| 7 | El contrato del motor tiene las 3 operaciones de §3, y `GET /salud` del motor es la prueba de OpenCV 5.1 en Linux | ADR-0019 nombra 2 operaciones, sin campos; PENDIENTES pide la prueba en el contenedor | Aprobada (humano, 2026-11-25) |
| 8 | Los umbrales viven en las variables del motor (`MOTOR_UMBRAL_*`), y el motor devuelve `version_umbral` | El ADR-0019 dice que el motor "devuelve las bandas"; la tabla `config_umbral` de la API queda como registro de la versión | Aprobada (humano, 2026-11-25) |
| 9 | El vencimiento a las 24 h (borrado, `vencida` y los dos eventos) entra en **HU-05**, no en HU-06 | Si HU-06 se atrasa, ninguna captura pasa de 24 h (ADR-0008) | Aprobada (humano, 2026-11-25) |
| 10 | Con 2 o más rostros, el dispositivo rechaza la foto con "Hay más de una persona en la foto" | E8 queda fuera del MVP y la HU ya no dice qué hacer con varios rostros | Aprobada (humano, 2026-11-25) |
| 11 | Valores provisionales de calidad en el dispositivo: giro o inclinación ≤ 20°, ojos abiertos ≥ 0,4 y rostro ≥ 20 % del ancho, configurables con `--dart-define` | ADR-0004 nombra los controles, pero no los valores | Aprobada (humano, 2026-11-25) |
| 12 | Aviso de telemetría propio en ROS-02: "Antes de capturar el rostro" · "Para revisar la calidad de la foto, la app usa ML Kit, una herramienta de Google que funciona en este teléfono. Según Google, ML Kit no le envía la foto del rostro ni los datos de la detección, pero sí le envía datos técnicos del teléfono y de uso, y un código de esta instalación." · "Entendido" (**v1.2**) | PENDIENTES pide su propio aviso. El texto es un **borrador del LEAD** para el UX y el BA, y depende de la confirmación del ARCH (pregunta 3). **v1.7:** el texto no cambia; se muestra solo al tocar el botón (PA #31) | Aprobada (humano, 2026-11-25) · **v1.7** aprobada (humano vía PM, 2026-11-30) |
| 13 | PA #29, provisional: un intento sin permiso de cámara **no** se registra en la bitácora | La HU solo fija "no se registra como comparación"; el prototipo del UX no registra nada | Aprobada (humano, 2026-11-25) |
| 14 | PA #30, provisional: el motivo se conserva en memoria al volver de ajustes, y se pide de nuevo si Android recreó la app | La HU lo deja abierto; es lo mismo que CONTRATO-HU-04 v7 | Aprobada (humano, 2026-11-25) |
| 15 | Las fotos de rostros para las pruebas viven en `PRUEBAS_ROSTROS_DIR`, fuera del repositorio. Son de integrantes con consentimiento o rostros sintéticos con una licencia que lo permita, y el TESTER anota de dónde salen. **v1.3:** para las pruebas funcionales, SFHQ (CC0/MIT); los sets no comerciales (SynMulti-PIE, DigiFace-1M) quedan descartados | Regla 8; las pruebas de §1 y §9 necesitan rostros reales o sintéticos | Aprobada (humano, 2026-11-25) |
| 16 | El p95 de 5 s se mide en el VPS, fuera del veredicto, como en HU-03 | En la PC de desarrollo no es representativo | Aprobada (humano, 2026-11-25) |
| 17 | La app acepta una cámara de prueba en `integration_test`, detrás de la interfaz de ADR-0017 | Sin ella, ninguna variante de calidad se puede automatizar en el teléfono (§9.1) | Aprobada (humano, 2026-11-25) |
| 18 | `services/motor/`, `contratos/motor/` y `services/motor/tests/` en el mapa de rutas | El servicio es nuevo (ADR-0019) y `AGENTS.md` no lo tiene | Aprobada (humano, 2026-11-25) |

## Fuera del contrato (decide el DEV)

- La estructura interna de la API y del motor, el formato del cifrado (con AES-GCM, ADR-0008) y cómo se mide la nitidez y la exposición. Los valores de nitidez y exposición los fija el DEV y quedan en las variables del motor.
- Cómo se dibujan el óvalo y las tarjetas, siempre que se respeten los textos y los colores de los wireframes (sin verde).
- El orden interno entre la llamada a `/calidad` y a `/comparar`, siempre que una captura rechazada **no** se compare.

## Respuestas del humano (2026-11-25, vía PM)

1. **P1, fotos y calibración.** No informó el estado de los consentimientos. Se arranca con **rostros sintéticos de licencia abierta** (decisión 15) hasta que lo confirme. El TESTER y el ARCH **calibran los umbrales antes de la sesión del bloque** (§9). Mientras tanto, los umbrales siguen PROVISIONALES.
2. **P2.** La carga JPEG en el simulador (§7) va **dentro de HU-05**.
3. **P3.** El PM le encarga la confirmación al ARCH. ~~El DEV no usa ML Kit Face Detection en ROS-02 hasta esa confirmación.~~ **v1.2: confirmado.** El ARCH lo confirmó con la fuente oficial (`docs/arch/evaluaciones/HU-05-telemetria-face-detection.md`, `563b00f`) y el humano lo aprobó: la opción A vale para el rostro y el DEV **puede** usar ML Kit en ROS-02, en la variante empaquetada y con la minimización de §5. **Qué reabre la decisión:** que aparezca una imagen, o algo parecido a contornos, landmarks o resultados, en la cola o en la red. También que el DEV no pueda usar la variante empaquetada.
4. **P4.** El borrador del aviso (decisión 12) queda aprobado. El UX y el BA lo revisan **antes de la sesión del teléfono**; si cambian el texto, sale una versión nueva del contrato.
5. **P5, P6, P7 y P10.** Sí: las decisiones 13, 10, 14 y 9 quedan como están.
6. **P8.** Si la prueba de OpenCV 5.1 de §3 falla en el contenedor, se baja a `opencv-python-headless==4.14.0.94` con `face_detection_yunet_2023mar.onnx` (la alternativa del ADR-0004), **sin detener HU-05**. El DEV lo avisa en su entrega, `GET /salud` del motor informa la versión real y los umbrales se calibran con esa versión.
7. **P9.** El supervisor ve en la bitácora (HU-07) **solo el resultado, sin score**, salvo que el MININTER lo pida. El score queda guardado en la tabla `bitacora` y no lo devuelve `GET /v1/bitacora`. **Precisión (2026-11-25, humano vía PM, opción A):** la clave `score` se queda en la forma del registro, siempre en `null` (CONTRATO-HU-07 **v6**).
8. ~~**Umbrales de demo (2026-11-25, humano vía PM).**~~ **Reemplazado en la v1.5 (punto 9).** Umbral alto PROVISIONAL = máx(score impostor máximo de la calibración + margen, 0,363). Umbral bajo PROVISIONAL = el que da FNMR ≤ 5 % en la calibración. Plan: `docs/arch/evaluaciones/HU-05-plan-calibracion-demo.md` (5 personas, validación cruzada por día, advertencia de n = 5). La fecha de los consentimientos la confirma el humano el 26 o 27-nov.

9. **Umbrales y galería de la demo (v1.5, humano vía PM, 2026-11-26).** Solo hay 2 integrantes cerca, así que no se puede calibrar (evaluación conjunta del TESTER y el ARCH):
   - **Umbral alto:** 0,363, declarado **NO CALIBRADO** (referencia de OpenCV para SFace).
   - **Umbral bajo:** lo propone el ARCH con su justificación desde lo publicado para SFace, declarado **arbitrario**. Se revisa con la verificación de sanidad de las 2 personas (2 días, 10 a 12 fotos por día) y vuelve al humano para aprobarlo. Mientras tanto, la banda "No concluyente" existe con ese valor provisional.
   - **Sanidad, no calibración:** solo hechos (scores genuinos de cada persona contra su galería, A contra B, contra SFHQ y cuántas búsquedas darían un candidato falso). **Ni FMR ni FNMR.** Nunca se presenta como calibración.
   - **Galería de la demo:** al menos 5 personas con requisitoria simulada: las 2 con consentimiento firmado y rostros sintéticos de SFHQ (la cantidad la proponen el TESTER y el ARCH). Con los 2 reales, la demo muestra "Posible coincidencia — requiere revisión", y contra los sintéticos se cuentan los candidatos falsos por búsqueda.
   - **Aprobado el 2026-11-26 (humano vía PM):** umbral bajo **0,28**, PROVISIONAL y arbitrario hasta la sanidad (propuesta del ARCH: el margen de 0,08 por debajo de 0,363 es elegido, no derivado). Galería de **20** (2 reales y 18 de SFHQ) y **60 o más** de SFHQ fuera de la galería para la sanidad, que se corre también sin las 2 personas reales.
   - **Mejora sin frenar la demo:** hasta 3 voluntarios adultos, si el humano aprueba la precisión del ADR-0008 §2 y firman a tiempo.

## Preguntas que se hicieron al humano (v1)

1. **Fotos y calibración (bloquea la demo con rostro).** ¿Están firmados los consentimientos ampliados del equipo (ADR-0008 §2)? ¿Cuántas personas y cuántas fotos por persona? ¿Quién hace la calibración de los umbrales (TESTER y ARCH), y cuándo, antes de la sesión del bloque? Sin consentimientos, la galería queda vacía y HU-05 solo se puede probar con rostros sintéticos de licencia abierta (decisión 15).
2. **Carga JPEG en el simulador (§7).** ¿Va dentro de HU-05, como propone el contrato, o la corre el TESTER antes, como prueba suelta de HU-08?
3. **ML Kit Face Detection (pendiente del 2026-11-20).** El ARCH tiene que confirmar con la fuente oficial que Face Detection no envía la imagen ni los contornos o *landmarks*. Si no lo confirma, la opción A no vale para el rostro y la decisión se reabre **antes** de que el DEV use ML Kit en ROS-02. ¿Se le encarga ya al ARCH?
4. **Texto del aviso (decisión 12).** ¿Lo revisan el UX y el BA antes de aprobar el contrato, o se aprueba el borrador y lo ajustan después?
5. **PA #29 (decisión 13).** ¿Se acepta "un intento sin permiso no se registra" como provisional?
6. **Varios rostros (decisión 10).** ¿Se acepta rechazar la foto con varias personas mientras E8 está fuera del MVP?
7. **PA #30 (decisión 14).** ¿Se acepta "el motivo se conserva solo en memoria"?
8. **OpenCV 5.1 en Linux (decisión 7).** Si la prueba de §3 falla en el contenedor, ¿se baja a `4.14.0.94` con `2023mar` (la alternativa del ADR-0004) o se detiene HU-05 hasta resolverlo?
9. **Score para el supervisor.** ¿La vista de la bitácora del supervisor (HU-07) muestra el score del rostro, o solo el resultado?
10. **Vencimiento en HU-05 (decisión 9).** ¿Se acepta adelantar el vencimiento a las 24 h, que la HU ubica en HU-06?

## Changelog

| Versión | Fecha | Cambio | Motivo | Aprobado por |
|---|---|---|---|---|
| v1 | 2026-11-25 | Versión inicial: escenarios 1 a 7, el motor separado (ADR-0019), la retención y el bloque de pruebas en el teléfono con HU-06 | Encargo del PM, autorizado por el humano el 2026-11-25 | Humano (vía PM), 2026-11-25 |
| v1.1 | 2026-11-25 | Aprobación: decisiones 1 a 18 en bloque. Respuestas P1 a P10: rostros sintéticos hasta confirmar los consentimientos, calibración del TESTER y el ARCH antes del bloque, JPEG dentro de HU-05, sin ML Kit en ROS-02 hasta la confirmación del ARCH, se baja a 4.14 si 5.1 falla, el supervisor sin score | Respuestas del humano | Humano (vía PM), 2026-11-25 |
| v1.8 | 2026-11-30 | §9.1 R6: la receta suma `set-permission-flags … user-fixed` después del `revoke`, para simular "negado del todo" sin el diálogo de Android, y se limpia al final. El diálogo ("No permitir") queda en H3. La app no cambia | ROJO R6 de la sesión corta parte 1: con `revoke` solo, Android muestra su diálogo (comportamiento correcto) y la prueba no ve ROS-09. El contrato no lo decía bien | **PROPUESTA**, pendiente del humano (vía PM) |
| v1.7 | 2026-11-30 | §6: sin aviso automático en ROS-02; un botón ⓘ a la izquierda de "Capturar" abre la explicación a pedido, con el texto de la decisión 12, como OCR-01 en CONTRATO-HU-04 v9; nada en memoria, teléfono, API ni bitácora; sin botón en ROS-09. La fila del aviso de OCR-01 apunta a la v9. §9.1 R5 cambia a "explicación a pedido". Paquete de contexto con el PA #31 | Respuesta del MININTER al PA #31 (`2ca8cd8`, 2026-11-30) | Humano (vía PM), 2026-11-30, con las decisiones 6 a 8 y la lectura "a la izquierda de Capturar" confirmada; sujeto a la revisión del UX de la pantalla del botón. PA #31 decisión A (`654f8b9`): el envío se mantiene y se informa; H7 y H8 quedan como estaban |
| v1.6 | 2026-11-26 | §1: `version_modelo` y `version_umbral` en todo `CONSULTA_ROSTRO` y en las columnas de `consulta`; `CAPTURA_RECHAZADA` del servidor con `version_modelo` y `version_umbral` en `null`; `version_modelo` con OpenCV y los dos archivos de modelo. El TESTER lo verifica en las tres bandas y en el rechazo | ADR-0019 punto 5 (trazabilidad de la recalibración) | Humano (vía PM), 2026-11-26 |
| v1.5 | 2026-11-26 | §3: `motor` también en el compose del VPS, sin puertos ni perfil (DESPLIEGUE-01 §1 lo suma). Respuestas, punto 9: umbral alto 0,363 NO CALIBRADO, umbral bajo arbitrario que propone el ARCH, sanidad con 2 personas sin FMR ni FNMR, y galería de la demo con al menos 5 personas (2 reales y sintéticos de SFHQ) | Rojos (e) y (f) de la M-2; solo hay 2 integrantes cerca para las fotos | Humano (vía PM), 2026-11-26 |
| v1.4 | 2026-11-25 | §5: la variante empaquetada se verifica por (1) `face-detection` directo, (2) `libface_detector_v2_jni.so` en el APK y (3) el manifest sin `vision.DEPENDENCIES` de `face`; la transitiva `play-services-mlkit-face-detection` no la vuelve *thin*. §9.2: H7 exige solo el UUID de instalación y ningún identificador del dispositivo, y H9 nuevo (instalación limpia en modo avión) | La verificación literal de v1.2 fallaba por una transitiva que trae el plugin (escala del DEV); el ARCH confirma con la guía oficial que sigue siendo empaquetada. H9 ajustado por el ARCH (modo avión con `adb reverse`) | Humano (vía PM), 2026-11-25 |
| v1.3 | 2026-11-25 | §7 "Sin fotos": `apps/movil/android/app/src/main/res/` queda como excepción, solo para íconos generados de la app (la migración a Flutter dejó ahí `ic_launcher_*.png`; Android los exige en `res/`). Igual en CONTRATO-HU-08 v5. Rostros de prueba: **SFHQ** (CC0/MIT), descargado por el humano fuera del repositorio; no se usan sets no comerciales | Rojo latente que encontró el TESTER (`test_repositorio.py`), arbitrado como "el contrato no lo decía"; licencia del set (P1) | Humano (vía PM), 2026-11-25 |
| v1.2 | 2026-11-25 | P3 confirmada: ML Kit Face Detection en ROS-02, en la variante empaquetada. §5: minimización (sin contornos ni seguimiento, landmarks solo si hacen falta, ningún resultado en `logcat`, bitácora ni API) y su verificación. Aviso con "datos técnicos del teléfono y de uso", también en OCR-01 (CONTRATO-HU-04 v8). §9.2: H7 ampliado y H8 (nivel 1 reducido, nivel 2 condicional) | Evaluación del ARCH (`563b00f`), 4 puntos | Humano (vía PM), 2026-11-25 |
