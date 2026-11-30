# Evaluación ARCH: ¿se puede bloquear la telemetría de ML Kit en el MVP? (PA #31)

- **Fecha:** 2026-11-30
- **Pedido por:** PM, por decisión del humano del 2026-11-30 (PRD, PA #31, rama `hu-05`, `2ca8cd8`).
- **Rama:** `arch-mlkit-bloqueo`, creada desde `hu-05` (`2ca8cd8`). Sin push.
- **Tipo:** evaluación corta, sin código. **No cambia ningún ADR.** Las opciones las decide el humano.
- **Antecedentes:** [HU-04-telemetria-mlkit.md](HU-04-telemetria-mlkit.md) (con el resultado de la red de los niveles 1 y 2 del 2026-11-25) y [HU-05-telemetria-face-detection.md](HU-05-telemetria-face-detection.md). Brecha 10 de TECH-DESIGN y ADR-0017 punto 3.
- **Contexto nuevo:** el MININTER no quiere el aviso automático de ML Kit en OCR-01 ni en ROS-02. Solo acepta un botón que explique el envío cuando el usuario lo pulsa. Por eso el humano pide ver si el envío se puede cortar.

## Decisión (humano, 2026-11-30, informada por el PM)

**Opción A:** el envío de ML Kit se mantiene y se informa con el botón a pedido y por escrito a los agentes del piloto. **B1 no se aplica.** El riesgo de la sección 5 y la pregunta a Legal están en el PA #31 del PRD (`hu-05`, `654f8b9`). Las secciones 2 a 4 quedan como referencia para producción.

## Resumen

1. **Sí se puede cortar en el MVP, pero no por una vía oficial.** Google no ofrece ningún interruptor (evaluación de HU-04, sección 2, y los términos revisados de nuevo hoy). Hay una vía **no oficial, barata y de bajo riesgo técnico**: quitar del manifiesto fusionado la declaración del *backend* de envío (`cct`) del transporte de Google. ML Kit sigue escribiendo sus eventos en la cola local, pero el transporte no encuentra a quién entregarlos y **los borra sin conectarse** (sección 2, con la evidencia en las clases de la librería). Costo: **1 día** entre el DEV y la verificación en el S23.
2. **El riesgo de esa vía no es técnico sino contractual.** Las condiciones de las API de Google dicen "You will not interfere with this monitoring" (sección 3.a) y prohíben "interfere with or disrupt the APIs or the servers or networks providing the APIs" (sección 4.a.4). Los términos de ML Kit no hablan de desactivar las métricas, ni para prohibirlo ni para permitirlo. Si cortar el envío infringe esas condiciones **lo decide Legal**, no el ARCH (sección 3).
3. **Lo que no conviene:** excluir las dependencias `datatransport` o `firebase-*` (ML Kit las usa directamente y fallaría), quitar los programadores de subida (riesgo de cierre de la app) y bloquear la red de la app en Android (no existe una API para eso sin root ni MDM). Cambiar de OCR o de detector cuesta de 4 a 10 días y obliga a rehacer pruebas y ADRs (sección 2).
4. **Recomendación ARCH:** opción **B1** (quitar el *backend* `cct` del manifiesto) en el MVP **si Legal o el humano aceptan el riesgo contractual**, con la verificación de la sección 4 en el S23, también con el APK de release. Si no se acepta, se mantiene el envío y vale el texto de riesgo de la sección 5, que el PM pasa al PRD.

## 1. Qué hay que cortar (lo que ya está verificado)

| Hecho | Evidencia |
|---|---|
| La app se conecta a **un solo destino de Google**, `firebaselogging.googleapis.com` (HTTPS), y solo cuando se sube la cola. Durante el OCR no hay red | Niveles 1 y 2 en el S23, 2026-11-25 (evaluación de HU-04, "Resultado 2026-11-25") |
| Lo que sale no lleva la imagen ni la placa, pero sí datos del teléfono y de la red (modelo, país, operador MCC/MNC, huella del build) y un identificador de instalación | Mismo resultado, nivel 2 |
| El envío lo hace el **transporte de Google** (`com.google.android.datatransport`), con el *backend* `cct`, desde el proceso de la app | Cola del S23 (`transport_name = FIREBASE_ML_SDK`, *backend* `cct`) y manifiesto fusionado: `TransportBackendDiscovery` con `backend:com.google.android.datatransport.cct.CctBackendFactory` = `cct`, `JobInfoSchedulerService` y `AlarmManagerSchedulerBroadcastReceiver` (`apps/movil/build/app/intermediates/merged_manifest/debug/processDebugMainManifest/AndroidManifest.xml`, compilación del 25-nov) |
| Face Detection usa **el mismo transporte**: `face-detection:16.1.7` declara `transport-api`, `transport-backend-cct` y `transport-runtime` en su POM, igual que `mlkit:common` y `vision-common` | POM en la caché de Gradle (`~/.gradle/caches/modules-2/.../com.google.mlkit/face-detection/16.1.7/*.pom`). El manifiesto fusionado registra `FaceRegistrar` y `TextRegistrar` en el mismo `MlKitComponentDiscoveryService` |
| Face Detection en la red, en el S23 | **NO VERIFICADO.** El nivel 1 reducido del bloque HU-05 + HU-06 sigue pendiente. Por el POM y la cola común, se espera el mismo destino |
| Google Play services (`play-services-mlkit-*`, transitivas) no mostró tráfico ligado al OCR | Nivel 1, corrida 2 (filtro por `com.google.android.gms`). Ninguna opción de este documento toca ese proceso, porque no es de la app |

**Conclusión:** basta con cortar **un** canal, el transporte dentro de la app, y el corte cubre a la vez el OCR (HU-04) y Face Detection (HU-05).

## 2. Opciones

Lo que se afirma sobre el comportamiento interno de la librería sale de leer las clases compiladas de la caché de Gradle (`transport-runtime-2.2.6`, `transport-backend-cct-2.3.3`, `mlkit:common-18.11.0`, `vision-common-17.3.0`, `face-detection-16.1.7`), buscando texto y referencias a clases. **No se descompiló el flujo completo** y nada se probó en el teléfono: todo lo de esta sección es **NO VERIFICADO en ejecución** hasta la sección 4.

| Opción | Qué es | Evidencia | Costo | Riesgo | Veredicto ARCH |
|---|---|---|---|---|---|
| **B1. Quitar el *backend* `cct` del manifiesto** | En `apps/movil/android/app/src/main/AndroidManifest.xml`, declarar `TransportBackendDiscovery` y quitar con `tools:node="remove"` su `meta-data` `backend:com.google.android.datatransport.cct.CctBackendFactory`. Las clases quedan en el APK; solo se borra la declaración que el transporte lee para encontrar el *backend* | `MetadataBackendRegistry` busca las claves `backend:` en los metadatos de `TransportBackendDiscovery` y, si no hay ninguna, devuelve una lista vacía ("Could not retrieve metadata, returning empty list of transport backends"). `Uploader`, al subir, tiene el mensaje "Unknown backend for %s, deleting event batch for it..." (`transport-runtime-2.2.6`, `Uploader.class`): sin *backend*, borra los eventos en vez de conectarse | **1 día:** 0,5 del DEV (manifiesto, compilación de depuración y de release, `dependencyInsight` sin cambios) + 0,5 de verificación en el S23 (sección 4), que se puede sumar a la sesión del bloque HU-05 + HU-06 | **Técnico, bajo:** ML Kit no sabe que no hay *backend*; el OCR y la detección no dependen de la red (sección 10 del S23). Que el borrado ocurra como dice el mensaje es NO VERIFICADO en ejecución. **Mantenimiento:** al actualizar ML Kit o el transporte, el nombre de la clave podría cambiar (las versiones están fijadas, ADR-0017 regla 5). **Contractual:** sección 3 | **Recomendada**, sujeta a la sección 3 |
| **B2. Anclar un certificado falso para el dominio** (`pin-set` en el `network_security_config`) | Un `domain-config` para `firebaselogging.googleapis.com` con un `pin-set` que no coincide con ningún certificado: el TLS falla y el cuerpo nunca sale. Es un mecanismo oficial de Android, aunque no de ML Kit | `CctTransportBackend` usa `java.net.HttpURLConnection`, que respeta el `network_security_config` | 0,5 día del DEV + la misma verificación | **Corta solo el contenido, no la conexión:** salen el DNS y el inicio de TLS con el nombre del servidor (la IP del teléfono y el hecho de que usa ML Kit). La cola no se vacía y el transporte reintenta, así que el tráfico fallido se repite. Mismo riesgo contractual que B1. El APK de depuración, con `debug-overrides`, también aplica el `pin-set` (salvo `overridePins`) | **Respaldo** si B1 falla en la verificación. No suma nada si B1 funciona |
| B3. Quitar los programadores de subida (`JobInfoSchedulerService` y `AlarmManagerSchedulerBroadcastReceiver`) | `tools:node="remove"` sobre el servicio y el receptor | El transporte sigue llamando al programador de trabajos de Android con un componente que ya no existe | 0,5 día | Android rechaza programar un trabajo con un servicio que no está en el manifiesto (excepción). Puede cerrar la app o el hilo de ML Kit. NO VERIFICADO, pero el riesgo es real | **Descartada** |
| B4. Excluir las dependencias `datatransport` o `firebase-*` en Gradle | `exclude group: 'com.google.android.datatransport'` (o `transport-backend-cct`) | Las clases internas de ML Kit referencian `com.google.android.datatransport.cct.CCTDestination` de forma directa (`mlkit_common/zzsp`, `mlkit_vision_common/zzmp`, `mlkit_vision_face_bundled/zzsm`). Los `firebase-components` y `firebase-encoders` son los que usa ML Kit para registrarse (`MlKitComponentDiscoveryService`); no son el SDK de Firebase y la app no tiene `google-services.json` | 0,5 día | Error de clase no encontrada al iniciar ML Kit o al registrar un evento: el OCR o la detección fallan | **Descartada** |
| B5. Bloquear la red solo para la app | Android no tiene una API para que una app se bloquee a sí misma un dominio. Lo único posible sería una VPN local dentro de la app (como hace PCAPdroid) | — | Varios días | Desproporcionado: un permiso de VPN, un diálogo del sistema y código de red propio | **Descartada.** B2 es lo único "de red" razonable dentro de la app |
| C1. Otro OCR sin telemetría | Tesseract (Apache-2.0) en el teléfono, por un plugin de Flutter o un canal nativo propio | NO VERIFICADO que haya un plugin mantenido compatible con Flutter 3.50.1 | **5 a 7 días** del DEV y el TESTER: integración, rehacer la prueba de lectura (§7 de HU-04, PA #4) y las pruebas de la app. ADR nuevo que reemplace la parte de OCR del ADR-0002 y del ADR-0017 | Menor precisión que ML Kit con fotos de cámara (más correcciones a mano). Pone en riesgo el plazo | Solo si el MININTER exige cero tráfico **y** Legal no acepta B1 |
| C2. Otro detector facial sin telemetría | YuNet (el mismo modelo del motor, ADR-0004) en el teléfono, con OpenCV o TFLite por un plugin de Flutter | NO VERIFICADO que haya un plugin mantenido. YuNet da el recuadro y 5 puntos, pero **no la probabilidad de ojos abiertos** que usa CONTRATO-HU-05 §5 | **4 a 6 días** del DEV y el TESTER, más cambiar el contrato (§5 sin "ojos abiertos" o con otra regla) | Cambia una regla de calidad ya aprobada. Más peso en el APK | Igual que C1 |
| C3. La calidad del rostro en el servidor | Quitar Face Detection del teléfono y que el motor (YuNet) revise la calidad y recorte | — | 3 a 4 días, más ADR | **Contradice el ADR-0015:** hoy solo viaja el recorte del rostro elegido; con C3 viajaría la foto completa, con todas las personas que salgan. Es peor para la Ley 29733 que la telemetría | **Descartada** |
| D. Quitar el OCR (placa solo a mano) | Se elimina `google_mlkit_text_recognition` | — | 0,5 día de código, pero HU-04 pierde su función principal (decide el PM con el negocio) | Pierde alcance. No resuelve HU-05, que sigue con Face Detection | Solo como último recurso para HU-04 |
| E. Control de red en producción | MDM o firewall de la entidad bloquean `firebaselogging.googleapis.com` | Brecha 10 | Sin costo en el MVP | No aplica a los teléfonos de prueba del MVP | Sigue como brecha de producción, sea cual sea la decisión |

**Por qué B1 y no B2:** con B1 no sale nada (ni DNS ni TLS) y la cola se vacía; con B2 salen intentos fallidos repetidos. Las dos tienen el mismo riesgo contractual, así que no hay razón para preferir la más débil, salvo que B1 no funcione.

## 3. Riesgo contractual de cortar el envío (a validar por Legal)

Condiciones leídas el 2026-11-30:

- **Términos de ML Kit** (<https://developers.google.com/ml-kit/terms>, "Last modified: May 14, 2025"): "The ML Kit APIs also send metrics about the performance and utilization of the APIs in your app to Google." y "You are responsible for informing users of your app about Google's processing of ML Kit metrics data as required by applicable law." **No dicen nada sobre desactivar las métricas.** La sección 2 de los términos generales prohíbe la ingeniería inversa de las API.
- **Condiciones de las API de Google** (<https://developers.google.com/terms>, "Last modified: November 9, 2021"), que se aplican a ML Kit salvo que los términos de ML Kit digan otra cosa: sección 3.a, "You will not interfere with this monitoring." (sobre el monitoreo del uso de las API por parte de Google) y sección 4.a, punto 4, "Interfere with or disrupt the APIs or the servers or networks providing the APIs."

**Lectura del ARCH (no es asesoría legal):** las condiciones no definen "monitoring" y no está claro que las métricas de ML Kit lo sean, pero una lectura razonable es que **sí**, porque las métricas sirven a Google para "detect misuse or abuse". Si es así, B1 y B2 se pueden leer como una interferencia. La consecuencia que prevén las condiciones es que Google suspenda el acceso a las API. En ML Kit empaquetado no hay una clave ni una cuenta que suspender, así que el riesgo práctico en el MVP es bajo, pero **el riesgo de incumplimiento existe y es del MININTER como dueño de la app**. Para producción, cortar el envío con un MDM o un firewall de la entidad (opción E) tiene el mismo problema de fondo; la diferencia es quién lo hace.

**Pregunta para Legal (va al PA #31):** ¿el MININTER puede cortar en la app el envío de métricas de ML Kit (B1) sin incumplir las condiciones de las API de Google (secciones 3.a y 4.a.4)? Si no, ¿se cambia de motor (C1 y C2) o se acepta el envío con la información a pedido (sección 5)?

## 4. Cómo se verificaría en el S23

El mismo método de la verificación de red del 25-nov (nivel 1, PCAPdroid), que ya está probado y **no necesita la CA de mitmproxy**, así que sirve **también con el APK de release**. Unos 60 minutos, dentro de la sesión del bloque HU-05 + HU-06.

| Paso | Qué | Se espera con B1 |
|---|---|---|
| 0. Estático (DEV, sin teléfono) | El manifiesto fusionado de depuración y de release ya no tiene la clave `backend:…CctBackendFactory` en `TransportBackendDiscovery`. `dependencyInsight` igual que antes | Sin la clave |
| 1. Funcional | Instalación limpia en modo avión: leer una placa `ZZ…` impresa (OCR-01 → OCR-02) y detectar un rostro con consentimiento en ROS-02 | Las dos funcionan, sin errores en `logcat` de ML Kit ni del transporte |
| 2. Cola antes | Copiar la cola y contarla con `pruebas/datos/revisar_datatransport.py` (como el H7) | Hay eventos `FIREBASE_ML_SDK` (ML Kit sigue escribiéndolos) |
| 3. Captura | PCAPdroid con filtro por `pe.prototipo.movilbuscador`, Wi-Fi real. OCR y rostro. Forzar la subida: `adb shell cmd jobscheduler run -f pe.prototipo.movilbuscador <id>` (el id sale de `dumpsys jobscheduler`). Esperar 5 minutos | **Ningún DNS ni ninguna conexión a `firebaselogging.googleapis.com` ni a otro dominio de Google** |
| 4. Cola después | Copiar y contar de nuevo | **0 eventos** (borrados por "Unknown backend"). Si la cola se vacía **sin** tráfico, aquí es el resultado esperado y no una anomalía (a diferencia de la M-6) |
| 5. Release | Repetir los pasos 1, 3 y 4 con el APK de release | Igual |
| 6. Google Play services | Una corrida con filtro por `com.google.android.gms` | Nada ligado a la ventana del OCR o del rostro, como el 25-nov |
| 7. Control | La línea de base ya existe: la captura del 25-nov, sin B1, mostró `firebaselogging` con el job forzado | — |

**Qué reabre la decisión:** cualquier conexión a `firebaselogging` u otro host de Google desde la app, que el OCR o la detección fallen, o que la cola crezca sin vaciarse (en ese caso B1 no borra y hay que probar B2). Los cuidados son los de siempre: capturas por `adb` y fuera del repositorio, sin valores identificadores en el repositorio, placas `ZZ…` y fotos con consentimiento (ADR-0008), PCAPdroid desinstalado al terminar.

**Lo que cambia en otros documentos si se elige B1** (cada rol en lo suyo): el contrato de HU-05 y el de HU-04 (H7 y la fila "Cola de telemetría", que hoy esperan eventos pendientes; el LEAD), la brecha 10 y el ADR-0017 punto 3 (ARCH), el texto del botón de explicación (UX y BA: diría que la app no envía esos datos, o se quita el botón) y el PA #31 (PM).

## 5. Si no se corta: el riesgo frente a la Ley N.º 29733 (texto para el PRD)

Texto propuesto para que el PM lo pase al PA #31. Se basa en la Ley N.º 29733 y su reglamento **sin una fuente oficial consultada en esta evaluación**: los artículos citados son **a validar por Legal**.

> **Riesgo (ARCH, 2026-11-30): envío de datos técnicos a Google sin aviso automático.** ML Kit (lectura de placa en HU-04 y calidad facial en HU-05) envía a `firebaselogging.googleapis.com`, en servidores de Google fuera del Perú, datos técnicos del teléfono y de la red (modelo, versión del sistema, huella del build, país, idioma, operador móvil) y un identificador de la instalación. No envía la foto, la placa ni los datos del rostro (verificado en la red en el S23 el 2026-11-25 para el OCR; para el rostro, según Google). No hay una forma oficial de desactivarlo. Con el aviso solo a pedido (botón), el agente puede no enterarse nunca del envío. **Por qué puede ser un problema:** (1) el identificador, junto con la hora, el operador y el país, permite vincular cada envío a un teléfono y, si el teléfono está asignado a un agente, a una persona: podría ser un **dato personal del agente** (no de los ciudadanos consultados); (2) el titular tiene **derecho a ser informado antes** de que se recojan sus datos (art. 18), y un botón que nadie está obligado a pulsar podría no bastar; (3) es un **flujo transfronterizo** (art. 15) hacia un país cuyo nivel de protección habría que evaluar; (4) los términos de ML Kit obligan al MININTER a informar "as required by applicable law". **Lo que lo reduce en el MVP:** teléfonos de prueba, datos sintéticos, pocos usuarios conocidos que pueden ser informados fuera de la app (por ejemplo, por escrito al entregarles el teléfono), y el botón disponible en las dos pantallas. **Para producción:** Legal decide si el aviso a pedido alcanza, si hace falta el consentimiento o la información por escrito del agente, si se corta el envío (opción B1, con el riesgo contractual de la sección 3, o un MDM) o si se cambia de motor (C1 y C2). Fuente: `docs/arch/evaluaciones/PA-31-bloqueo-telemetria-mlkit.md`.

**Mitigación sin código, compatible con lo que pide el MININTER:** informar a los agentes del piloto por escrito al entregarles el teléfono (una línea en el acta de entrega o en la guía de uso), además del botón. No cambia la app y cubre el "antes" del aviso. Lo decide el PM.

## Puntos abiertos (deciden el humano, el PM y Legal)

1. ¿Se aplica B1 en el MVP, aceptando el riesgo contractual de la sección 3, o se lleva antes la pregunta a Legal?
2. Si se aplica B1: ¿la verificación de la sección 4 va en la sesión del bloque HU-05 + HU-06?
3. Si no se aplica: ¿el PM pasa el texto de la sección 5 al PA #31? ¿Se suma la información por escrito a los agentes del piloto?
4. Para producción: B1, el MDM de la entidad (E) o cambiar de motor (C1 y C2), según lo que diga Legal.
