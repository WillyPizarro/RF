# CONTRATO — HU-09 Aviso simulado al 105

**Tipo:** Feature
**Versión:** v1.10
**Estado:** **Aprobado** · **v1.10 (2026-12-17): texto propio de A13 en VER-02, humano vía PM (CONTRATO-HU-13 v1.2)** · **v1.9 (2026-12-15): HU-09 entra en el mismo PR que la API en Java (§8.2), humano vía PM** · **v1.8 (2026-12-15): el permiso de ubicación "Aproximada" se acepta como concedido (§4.1 punto 6), humano vía PM** · **v1.7 (2026-12-15): la telemetría de ML Kit es la única excepción de red durante el aviso (§4.1 punto 5), humano vía PM** · **v1.6 (2026-12-15): la sesión del S23 se hace entera en el puesto de la PC (§4.1 punto 4), humano vía PM** · **v1.5 (2026-12-15): sesión del S23 sin TalkBack y red reducida a un solo aviso (§4.1), decisión del humano vía PM** · **v1.4 (2026-12-09): adelanto en local en la rama `hu-09-java` (§8.1), aprobado por el humano vía PM** · v1.3 (2026-12-02): `parametros.tipo` en `AVISO_105_SIMULADO` para el ID de BIT-02 (LEAD, aplica lo aprobado en la v1.2; se informa al humano) · **v1.2 aprobada (humano vía PM, 2026-12-02)**, con los agregados del humano en A13 y BIT-02 · v1.1 aprobada (humano vía PM, 2026-12-02):** la rama sale ya de `hu-05`, el borde de la ubicación (§3.1) y `flutter_test` ya · v1 (humano vía PM, 2026-12-02): P1 = no (solo la placa), P2 = A (todos los candidatos) y las decisiones 1 a 6
**Origen:** encargo PM → LEAD (2026-12-02, aprobado por el humano): "el CONTRATO de HU-09, con el endpoint en Java según el ADR-0021 y la app a cargo del DEV-A". HU-09 aprobada el 2026-11-20 y dentro del MVP (PRD, decisión del humano del 2026-11-24). ADR-0016 (supuestos de trabajo del PA #32 y del PA #34). Wireframes aprobados (`docs/ux/wireframes/HU-09-aviso-simulado-105.md`)
**Quién:** **DEV-A**, la app (Flutter) y `contratos/api/openapi.json` · **DEV-B**, el *endpoint* en Java · **TESTER**, las pruebas de la API y de la app y la sesión en el S23 · **UX**, la revisión de AVI-00 a AVI-03, PLA-05 y VER-02
**Rama:** `hu-09`, que sale **ya** de `hu-05` `89c7808` (v1.1, adelanto autorizado por el humano vía PM el 2-dic) y se rebasa sobre `main` cuando se mergee `hu-05`. Worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09`. Ver §8 para el orden con la API en Java
**Pasa por UX:** sí (§7)

---

## Paquete de contexto

| Fuente | Por qué entra |
|---|---|
| `docs/hus/HU-09-aviso-simulado-105.md` | Escenarios E1 a E8, supuestos y fuera de alcance |
| ADR-0016 | Permiso en primer plano al pulsar; una sola lectura con tiempo máximo; coordenadas sin dirección; ubicación solo en la memoria de la app; la bitácora solo registra `AVISO_105_SIMULADO` con `ubicacion_disponible`; solo el agente que consultó y un solo aviso por consulta |
| ADR-0017 | Flutter; `geolocator` con `forceLocationManager: true` (en lugar de `expo-location`) |
| ADR-0021 y `CONTRATO-API-JAVA.md` v1.1 | El *endpoint* se construye directamente en Java (evaluación PA #37, §1.3); `openapi.json` es *contract-first* y la API lo sirve tal cual |
| ADR-0007, ADR-0014 | Formato de error único; ningún error se convierte en un resultado (regla 7) |
| Wireframes HU-09 (aprobados el 2026-11-20) | PLA-05 y VER-02 con el botón, AVI-00 a AVI-03, textos y reglas de pantalla |
| CONTRATO-HU-03, HU-06 v1.2 y HU-07 | PLA-05 (placa con requisitoria), VER-02 (decisión del revisor que ve el agente), la bitácora y sus etiquetas |
| `services/api/app/consultas.py` (`e0cc4f3`) | Una consulta ajena da 404 `CONSULTA_NO_ENCONTRADA` (se copia) |
| `contratos/fuentes/placas.yaml` y `requisitorias-personas.yaml` | De dónde salen el código de requisitoria y el nombre sintético |

**Puntos abiertos de la HU:** PA #32 y PA #34 a–e tienen **supuestos de trabajo vigentes del humano** (2026-11-20, ADR-0016), que este contrato aplica tal cual. PA #15 y PA #28 siguen abiertos ante el MININTER. Sin datos reales no bloquean el MVP (lo dice la HU), y las dos preguntas que sí tocan el contrato van abajo (P1 y P2).

## Interfaz observable

1. **API:** dos operaciones nuevas, `GET` y `POST /v1/consultas/{id}/aviso-105` (§1), y el evento nuevo `AVISO_105_SIMULADO` en la bitácora (§2).
2. **App:** el botón en PLA-05 y VER-02 y las pantallas AVI-00 a AVI-03 (§3), en `flutter_test` con dobles y en el S23 Ultra (`integration_test` y la sesión).
3. **Teléfono y red:** qué permisos pide la app y qué sale por la red (§4).

## Comportamiento

### 1. API: `/v1/consultas/{id}/aviso-105` (DEV-B, en Java)

**Quién:** solo el rol `agente` y solo sobre **sus** consultas. Otro rol: 403 `SIN_PERMISO`, con `ACCESO_DENEGADO` en la bitácora, igual que las demás rutas del agente. Una consulta ajena, inexistente o con un `{id}` que no es UUID (en las formas que acepta la API, V15 de CONTRATO-API-JAVA): 404 `CONSULTA_NO_ENCONTRADA` "La consulta no existe". Origen: HU E7; ADR-0016 punto 6; `consultas.py` (`_UNA`, 404 de una ajena).

**Consulta habilitada** (HU E1, E2 y E4; regla 4):
- placa: `tipo = 'placa'`, `resultado = 'con_requisitoria'` y `estado = 'completada'`;
- rostro: la revisión está `decidida` con `decision = 'confirmar'`.

Cualquier otra (sin requisitoria, placa no registrada, error, pendiente de revisión, revisión vencida, descartada, no concluyente, sin coincidencia, rechazada) **no** está habilitada.

#### 1.1 `GET /v1/consultas/{id}/aviso-105`: la vista previa (no registra nada)

**200**:

```json
{
  "consulta_id": "…",
  "tipo": "placa | rostro",
  "habilitado": true,
  "registrado_en": null,
  "mensaje": {
    "placa": "ABC-123",
    "candidatos": null
  }
}
```

| Campo | Regla | Origen |
|---|---|---|
| `habilitado` | `true` solo si la consulta está habilitada **y** todavía no tiene aviso | HU E4, E6 |
| `registrado_en` | Fecha y hora del servidor del aviso ya registrado (ISO 8601 UTC con `Z`, como `consultado_en`), o `null` | HU E6 ("Aviso simulado registrado · hh:mm") |
| `mensaje` | `null` si la consulta no está habilitada. Si está habilitada, tenga o no aviso: placa → `{"placa": "<placa>", "candidatos": null}`; rostro → `{"placa": null, "candidatos": [ … ]}` | HU E1, E2 |
| `candidatos[]` | Rostro: **los candidatos de la consulta**, en su `orden` (1 a 3), cada uno con `orden`, `codigo_requisitoria` y `nombre` (nombres y apellidos sintéticos de la fuente `requisitorias-personas`). **Sin** `score`, sin `persona_ref_id`, sin foto | HU E2; P2 |

- **Placa:** **sin** código de requisitoria (P1).
- **Errores:** 401, 403, 404 como arriba. Si la fuente de personas falla o responde fuera de su contrato: 503 `FUENTE_NO_DISPONIBLE` o 502 `FUENTE_RESPUESTA_INVALIDA`, **nunca** un mensaje con datos faltantes ni inventados (regla 7). Base caída: 503 `SERVICIO_NO_DISPONIBLE`.
- **Bitácora:** la vista previa **no** registra nada (HU E5) (DECISIÓN PROPUESTA 4).

#### 1.2 `POST /v1/consultas/{id}/aviso-105`: registrar el aviso simulado

**Cuerpo:** `{"ubicacion_disponible": true | false}`. Booleano estricto: un texto o un número no se convierten. **Cualquier otro campo se rechaza**: 422 `SOLICITUD_INVALIDA`, para que unas coordenadas nunca puedan llegar a la API (ADR-0016 punto 4) (DECISIÓN PROPUESTA 3).

| Caso | Respuesta | Bitácora | Origen |
|---|---|---|---|
| Habilitada y sin aviso | **201** `{"consulta_id": "…", "registrado_en": "…Z"}` | **Un** `AVISO_105_SIMULADO` (§2) | HU E1–E3 |
| Ya tiene aviso | **409** `AVISO_YA_REGISTRADO` "Esta consulta ya tiene un aviso simulado registrado" | Nada nuevo | HU E6; ADR-0016 punto 6 |
| No habilitada | **409** `AVISO_NO_HABILITADO` "Esta consulta no permite el aviso simulado" | Nada | HU E4 |
| Dos `POST` a la vez para la misma consulta | Exactamente **un** 201 y el otro 409 `AVISO_YA_REGISTRADO` | Exactamente un evento | ADR-0016 punto 6 |
| Cuerpo inválido | 422 `SOLICITUD_INVALIDA` | Nada | ADR-0007 |
| Rol que no es `agente` / consulta ajena | 403 `SIN_PERMISO` / 404 `CONSULTA_NO_ENCONTRADA` | `ACCESO_DENEGADO` solo en el 403 | HU E7 |
| No se puede escribir la bitácora | 503 `SERVICIO_NO_DISPONIBLE`, y **no** queda aviso | Nada | HU E8; ADR-0005 §2 |

- El aviso **no cambia** el estado de la consulta ni de la revisión (supuesto de la HU).
- La API **no** llama, envía ni contacta nada fuera del sistema: ni el 105, ni un servicio de mensajes, ni un servicio de mapas.
- Todas las respuestas llevan `X-Id-Traza` y `Cache-Control: no-store` (CONTRATO-API-JAVA §1.7).

### 2. Bitácora

- **Evento:** `AVISO_105_SIMULADO`, con `usuario`, `rol`, `ocurrido_en` (hora del servidor), `consulta_id` y `parametros = {"ubicacion_disponible": true|false, "tipo": "placa"|"rostro"}` (el `tipo` es el de la consulta; v1.3). `motivo`, `resultado`, `score` y `captura_id` van en `null`. **Nunca coordenadas** (ADR-0016 punto 5).
- **`GET /v1/bitacora`:** el filtro `tipo` acepta `AVISO_105_SIMULADO`.
- **App, BIT-01 y BIT-02** (supervisor): etiqueta "Aviso simulado al 105" (también en el filtro por tipo). En el detalle, "Ubicación disponible: sí" o "no", sin coordenadas, y **(v1.2, humano) el ID de la consulta del aviso** (`C-…` o `V-…`, como A18; el prefijo sale de `parametros.tipo`, v1.3). Si `parametros.tipo` falta o no es `placa` ni `rostro`, BIT-02 muestra el `consulta_id` completo, sin prefijo: nunca un prefijo supuesto (wireframes, "Reglas de pantalla"; etiqueta provisional como las de CONTRATO-HU-07 v7).

### 3. App (DEV-A)

| # | Caso | Lo que se ve | Origen |
|---|---|---|---|
| A1 | PLA-05 (placa con requisitoria) y VER-02 con decisión "Confirmar", del propio agente | Botón secundario (con borde, no rojo) **"Avisar al 105 (simulado)"**. La app sabe si mostrarlo por `GET …/aviso-105` (`habilitado`) | Wireframes PLA-05 y VER-02; E1, E2 |
| A2 | Cualquier otro resultado (E4), ROS-05 y el revisor (REV-02, REV-04) | **Sin botón** | E4, E7 |
| A3 | Ya hay aviso (`registrado_en` no nulo) | Botón **desactivado** con "Aviso simulado registrado · hh:mm" (hora local del teléfono de `registrado_en`), también al volver a abrir la consulta | E6 |
| A4 | Primera vez que se pulsa el botón | Android muestra su diálogo de permiso de ubicación (AVI-00). **Nunca** al abrir la app ni antes de pulsar | ADR-0016 punto 1 |
| A5 | Permiso dado | AVI-01: "Obteniendo ubicación…", con "Registrar aviso simulado" desactivado. **Una sola lectura** al pulsar, con tiempo máximo de **10 s** (provisional, ADR-0016 punto 2). Sin la última ubicación conocida. Coordenadas con 5 decimales, "± N m" y la hora de la lectura | ADR-0016 puntos 2 y 3; wireframe AVI-01 |
| A6 | Sin permiso | "Ubicación no disponible: la app no tiene permiso de ubicación." No vuelve a pedirlo en la misma consulta | E3; AVI-01 sin ubicación |
| A7 | GPS apagado o sin respuesta en 10 s | "Ubicación no disponible." Nunca una ubicación aproximada, anterior ni inventada | E3; regla 7 |
| A8 | Contenido del mensaje (AVI-01) | Arriba, la tarjeta informativa **"SIMULACIÓN"** (azul, sin rojo ni sirena): "Esto no llama ni envía nada al 105 ni a ninguna central. Solo se muestra en este celular." Debajo, "Mensaje que se enviaría": la ubicación; **placa:** "Placa: ABC-123"; **rostro:** por cada candidato, "Código de requisitoria: …" y "Persona: …", y la línea fija **"Posible coincidencia — requiere revisión"**; "ID de la consulta: …"; "Fecha y hora: dd/mm hh:mm"; **"No incluye fotos."** Ninguna imagen en la pantalla | Wireframe AVI-01; E1, E2; regla 1 |
| A9 | "Cancelar", "✕" o Atrás en AVI-01 | Vuelve al resultado. **Nada** registrado | E5 |
| A10 | "Registrar aviso simulado" → 201 | AVI-02: "Aviso simulado registrado" · "No se envió nada a ninguna central. Quedó en la bitácora." · "<ID> · hh:mm" · "Volver al resultado" | Wireframe AVI-02 |
| A11 | → 409 `AVISO_YA_REGISTRADO` | Como A3 (ya está registrado; no es un error) | E6 |
| A12 | → 503, 5xx, sin red o tiempo agotado | AVI-03 (gris): "No se pudo registrar el aviso simulado; intente nuevamente." · "Reintentar" · "Volver". **Nunca** dice que se registró; la consulta no cuenta como avisada | E8; regla 7 |
| A13 | **(v1.2)** El `GET …/aviso-105` se hace **solo** al mostrar PLA-05 (`con_requisitoria`) y VER-02 con decisión "Confirmar" del propio agente; en ningún otro resultado ni para el revisor (A2). Al volver a abrir la consulta, se repite. AVI-01 usa el `mensaje` de ese mismo `GET`, sin un segundo pedido al pulsar. **Si ese `GET` falla** (502, 503, otro 5xx, 404, sin red, tiempo agotado o cuerpo con otra forma): el resultado de la consulta se sigue viendo igual; **en lugar del botón** va el bloque gris **"No se pudo preparar el aviso simulado al 105; intente nuevamente"** con "Reintentar" (repite el `GET`), y AVI-01 no se abre. **(v1.10) Solo en VER-02** el texto es **"No se pudieron cargar los datos de la persona ni el aviso simulado al 105; intente nuevamente"**; PLA-05 no cambia. Nunca se oculta el botón en silencio ni se abre AVI-01 con datos faltantes. **Accesibilidad (UX, aprobado por el humano):** en la carga inicial, **sin** `liveRegion` (orden de lectura: título → resultado → datos → bloque); `liveRegion` solo si un "Reintentar" vuelve a fallar. Mientras reintenta, el bloque se mantiene con "Reintentar" desactivado y el anuncio "Comprobando…". Si el reintento sale bien, el foco pasa al botón "Avisar al 105 (simulado)". "Reintentar" mide al menos 48 × 48 y su etiqueta semántica es "Reintentar, aviso al 105 (simulado)" | Regla 7; hallazgo del DEV-A (ERR-01 es la pantalla del 403 de HU-02, no un error genérico); texto de CONTRATO-HU-01 "Otro error" |
| A14 | Coordenadas | **Solo en la memoria de la app** mientras AVI-01 está en pantalla. No se escriben en disco ni en logs, y no viajan en ninguna solicitud | ADR-0016 punto 4 |
| A15 | Accesibilidad | El foco va al título; la tarjeta "SIMULACIÓN" se lee antes que el mensaje; botones de al menos 48 × 48 | Wireframes |
| A16 | **(v1.2)** → 409 `AVISO_NO_HABILITADO` (la consulta dejó de estar habilitada entre la vista previa y el registro) | Vuelve al resultado, **sin botón**, y no muestra AVI-03: no es un error, es lo que dice la API. Nada registrado | E4; regla 7 |
| A17 | **(v1.2)** → 201 con un cuerpo que no tiene la forma de la §1.2 | AVI-03: la app no puede afirmar que se registró. "Reintentar" lleva a A11 si el aviso ya estaba registrado | Regla 7 |
| A18 | **(v1.2)** ID y hora en AVI-01 y AVI-02 | "ID de la consulta" es `C-` (placa) o `V-` (rostro) más los últimos 4 caracteres del `consulta_id` (como "V-0005" de CONTRATO-HU-06, decisión 11, y "C-0118" del wireframe AVI-01). "Fecha y hora" es la hora local del teléfono **al abrir AVI-01** | Wireframes AVI-01; hallazgo del DEV-A |
| A19 | **(v1.2)** Tiempo máximo de la red | El `GET` y el `POST …/aviso-105` se cortan a los **15 s**, como la consulta de rostro (CONTRATO-HU-05, decisión 5). El corte del `GET` va a A13 y el del `POST` a A12 | Hallazgo del DEV-A |

**La palabra prohibida** (regla 1) no aparece en ningún texto.

#### 3.1 Borde de la ubicación (v1.1)

Como la cámara y el OCR (CONTRATO-MIGRACION-FLUTTER §2), la ubicación entra a la app por un **borde** que las pruebas reemplazan con un doble:

```dart
// apps/movil/lib/bordes/ubicacion.dart, exportado por package:movil_buscador/bordes/bordes.dart
enum PermisoUbicacion { concedido, denegado }

class LecturaUbicacion {
  const LecturaUbicacion({required this.latitud, required this.longitud,
      required this.precisionM, required this.hora});
  final double latitud;
  final double longitud;
  final double precisionM;   // el "± N m"
  final DateTime hora;       // hora de la lectura
}

abstract class UbicacionAviso {
  /// Si nunca se pidió, lo pide al sistema (AVI-00). Si ya se pidió, devuelve el estado sin preguntar.
  Future<PermisoUbicacion> asegurarPermisoUbicacion();

  /// UNA lectura nueva, sin la última ubicación conocida. null = no disponible
  /// (GPS apagado, sin respuesta dentro de tiempoMaximo o error del sistema).
  Future<LecturaUbicacion?> leerUnaVez({required Duration tiempoMaximo});
}
```

- `Dependencias` suma `final UbicacionAviso? ubicacion;` (opcional, como `camaraRostro`). Si es `null`, AVI-01 muestra "Ubicación no disponible." sin pedir permiso.
- La app llama `asegurarPermisoUbicacion()` solo al pulsar el botón (A4), **a lo sumo una vez por consulta** (A6), y `leerUnaVez(tiempoMaximo: Duration(seconds: 10))` una vez por apertura de AVI-01 (A5). Si `leerUnaVez` lanza una excepción, cuenta como `null` (A7).
- Fuera de `apps/movil/lib/bordes/`, ningún archivo importa `package:geolocator` (se comprueba con `grep` en `apps/movil/lib/`). La implementación real (`geolocator` con `forceLocationManager: true`) va en `dispositivo.dart` y solo la usa `lib/main.dart`.
- La API se reemplaza como siempre: `Dependencias.clienteHttp` (`MockClient`) con las formas de la §1.

### 4. Teléfono y red (DEV-A, en el S23)

- **Permisos:** `ACCESS_FINE_LOCATION` y `ACCESS_COARSE_LOCATION`. **Sin** `ACCESS_BACKGROUND_LOCATION`. Comprobación: el manifiesto del APK con `aapt`/`apkanalyzer`.
- **`geolocator` con `forceLocationManager: true`** (ADR-0017): la ubicación sale del `LocationManager` de Android y no del proveedor de Google Play services. **Riesgo NO VERIFICADO del ADR-0016** (que el sistema mande datos de Wi-Fi o de antenas a Google según "Precisión de la ubicación de Google"): el DEV lo documenta en su informe y, si aplica, va a la brecha 10 (ARCH).
- **Red:** al usar el aviso, la app solo habla con la API (`GET` y `POST …/aviso-105`). Se comprueba en el S23 con PCAPdroid, como la H8 de HU-05.
- **Sesión en el S23** (DEV corre los adb, el humano mueve el teléfono): con permiso, adentro y afuera (con y sin *fix* en 10 s); sin permiso; GPS apagado; un aviso de placa y uno de rostro (con H5 de HU-06); el segundo aviso desactivado. **Equipo:** el S23 (la regla de equipos: S23 para depuración).

#### 4.1 v1.5 (2026-12-15): alcance reducido de la sesión del S23 (decisión del humano vía PM)

**Reemplaza**, solo para la verificación en el teléfono, la línea "Red" de la §4 y la parte de A13 y A15 con lector de pantalla. El comportamiento que pide el contrato **no cambia**: cambia lo que se comprueba en el S23.

1. **Sin TalkBack.** Los anuncios, el orden de lectura y el foco de A13 y A15 en el teléfono quedan **NO VERIFICADO**. Valen las pruebas de `flutter_test`. El UX da su aprobación final sin ese punto y lo dice.
2. **Red: PCAPdroid durante un solo aviso**, filtrado por la app, sin nivel 2 (sin descifrar). Esperado: ningún destino de la app fuera de la API en esa ventana. La API va por `adb reverse` y PCAPdroid probablemente no la ve.
3. **NO VERIFICADO en el veredicto:** la red de la app fuera de esa ventana, el contenido del tráfico y lo que envíe Google Play services (`com.google.android.gms`) por FUSED (ADR-0016, brecha 10).
4. **(v1.6) Toda la sesión en el puesto de la PC.** Reemplaza "adentro y afuera (con y sin *fix* en 10 s)" de la §4: el humano no puede alejarse más de 1 m. Quedan **NO VERIFICADO** en el teléfono el interior profundo y, si en ninguna lectura se agotan los 10 s, el caso de A7 "GPS encendido y sin respuesta en 10 s" (vale `flutter_test`). A7 con el GPS apagado sí se comprueba.
5. **(v1.7) Excepción de red: la telemetría de ML Kit.** Reemplaza "ningún destino de la app fuera de la API" del punto 2 y precisa la línea "Red" de la §4. Durante el aviso, la app puede conectarse además a `firebaselogging.googleapis.com` (PA #31, opción A), con la resolución DNS que haga falta. Cualquier otro destino es ROJO. Que ese envío no lleve ubicación queda **NO VERIFICADO**: el contenido va cifrado y no se miró. Va al veredicto y a lo pendiente antes de un piloto.
6. **(v1.8) Permiso "Aproximada".** Android deja elegir "Precisa" o "Aproximada" en AVI-00. Con "Aproximada" el permiso cuenta como **concedido**, sin otro aviso ni otra pregunta: AVI-01 muestra la lectura que entregue Android con su "± N m", o "Ubicación no disponible." si no entrega ninguna. No contradice la A7: lo que prohíbe la A7 es **inventar o reemplazar** una lectura que no llegó. La app no cambia. En el teléfono queda **NO VERIFICADO**; va al veredicto y a lo pendiente antes de un piloto. La exactitud que necesita el MININTER la pregunta el PM en el PRD.

Se mantiene el resto de la sesión: GPS real, permisos, un aviso de placa y uno de rostro, y el segundo aviso desactivado.

### 5. Qué se prueba dónde (TESTER)

| Dónde | Qué |
|---|---|
| `services/api/tests/` (contra Java) | §1 y §2 completos, incluidos los dos `POST` a la vez, el rechazo de cualquier campo de más, y que la bitácora no tiene coordenadas |
| `apps/movil/test/` (`flutter_test`, con el doble de `UbicacionAviso` de la §3.1 y `MockClient` con las formas de la §1) | A1 a A15. **Se escribe y se corre ya** (v1.1), sin contenedores |
| `apps/movil/integration_test/` y la sesión en el S23 | A4 a A7 con el GPS real, §4 (permisos, red). **Después** del *endpoint* real (§8 punto 3) |

### 6. `contratos/api/openapi.json` (DEV-A)

DEV-A agrega las dos operaciones de §1 (con los esquemas, códigos y errores de este contrato) y `AVISO_105_SIMULADO` en el `tipo` de `/v1/bitacora`. Es el único cambio. La app genera sus modelos desde ahí (ADR-0007). DEV-B sirve el archivo tal cual (CONTRATO-API-JAVA §1.2).

### 7. UX

El UX revisa con capturas de `flutter_test` y del S23: PLA-05 y VER-02 con el botón (y desactivado), AVI-00 a AVI-03 y BIT-01/BIT-02 con el evento nuevo. El orden del cierre es el del playbook: DEV entrega → capturas → UX → vueltas → aprobación final del UX → suite completa una sola vez.

### 8. Ramas y orden con la API en Java (DECISIÓN PROPUESTA 1)

Este *endpoint* **no** puede entrar en `api-java` antes del veredicto de la API en Java: cambia `openapi.json`, y la API en Python, que es la referencia de la equivalencia, fallaría `test_contrato_openapi.py`. Por eso:

1. **`hu-09` sale ya de `hu-05` `89c7808`** (v1.1, adelanto autorizado por el humano vía PM, 2-dic). DEV-A hace ahí la app y el cambio de `openapi.json`, contra dobles de la API (§3.1). **Nada de contenedores, compose ni `--integracion`** hasta el *endpoint* real: el compose del proyecto es el de `hu-05`. Cuando el humano mergee `hu-05` a `main`, el LEAD rebasa `hu-09` sobre `main` y los arreglos del veredicto de HU-05/06 entran ahí.
2. Cuando el humano mergee `api-java` a `main` (hacia el 19-dic), el LEAD rebasa `hu-09` sobre `main`. **DEV-B construye el *endpoint* en `services/api/` (ya en Java)**, con una M-n que le abre esa ruta para HU-09.
3. El TESTER corre §5 contra Java y la sesión en el S23 → UX → suite → veredicto de HU-09 (hacia el 23-dic) → PR.
4. **Flyway:** si DEV-B necesita una migración (por ejemplo, un índice único para "un aviso por consulta"), va como **V5**, solo en Java. El esquema no se compara con Alembic después del corte.

**Consecuencia:** si la demo al MININTER se hace antes del 23-dic, HU-09 puede no estar todavía.

#### 8.1 v1.4 (2026-12-09): adelanto en local con la rama `hu-09-java` (aprobado por el humano vía PM)

**Reemplaza los puntos 2 y 3** mientras `api-java` no esté mergeada. Los puntos 1 y 4 siguen valiendo.

1. **Rama local `hu-09-java`**, worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09java`, **sin push**. Es `hu-09` `7e939c1` más el merge local de `api-java` `1e30504` (merge `0ee7715`, sin conflictos). `api-java` no recibe nada de HU-09 y queda limpia para su propio veredicto.
2. **DEV-B construye el *endpoint* en `services/api-java/`**, su ruta de `AGENTS.md`, ya en esta rama, con la §1 y la §2 de este contrato. Java sirve el `openapi.json` de la rama, que ya trae las dos operaciones (§6). En el corte, el código se mueve a `services/api/` con el resto (CONTRATO-API-JAVA §7).
3. **Pruebas de la API (§5, primera fila):** en `services/api/tests/`, **solo con `--api-java`**. Sin la opción se omiten, como N10 de CONTRATO-API-JAVA, porque la API en Python no tiene el *endpoint*. `test_contrato_openapi.py` corre contra Java.
4. **Flyway V5 (punto 4):** si hace falta, el *override* de esta rama monta `db` en un volumen **nuevo, `datos-bd-hu09`**, y no en `datos-bd-java`. Así `datos-bd-java` sigue en V4 y los turnos de `api-java` no se rompen. Si no hace falta V5, se usa `datos-bd-java`.
5. **Orden:**
   1. DEV-B (*endpoint*), el TESTER (pruebas de la API) y DEV-A (captura `PLA-05-cargando`, `integration_test` listo y `flutter test` de la rama) trabajan en paralelo, sin el compose del proyecto.
   2. Turno de compose, pedido aparte: las pruebas de HU-09 y la suite de api `--api-java` completa.
   3. **Sesión en el S23 el lunes 14-dic**, unas 2 h, con el humano y el PM. DEV-A corre los `adb`. Nada en el S26.
   4. Aprobación final del UX.
   5. Suite completa una sola vez.
   6. Veredicto de HU-09 y PR (sin push sin el OK del humano).

   El PR de HU-09 va **después** del de `api-java`, o junto con él, según decida el humano.

#### 8.2 v1.9 (2026-12-15): corte y PR conjuntos con la API en Java (humano vía PM)

**Reemplaza** la última frase del punto 1 de la §8.1, su punto 3 y el final del punto 5.

1. El corte de la API en Java se hace en `hu-09-java` (CONTRATO-API-JAVA §7.1): una suite, dos veredictos y **un solo PR**. La API en Java ya no necesita veredicto ni merge antes que HU-09.
2. El *endpoint* pasa con el resto a `services/api/`, sin cambios.
3. Las pruebas de la API de HU-09 corren siempre, sin `--api-java`.
4. El veredicto de HU-09 (`e67daf0`) sigue valiendo y recibe una **adenda** con la suite del corte. El corte no cambia la app, así que no pide otra sesión en el S23.

## Nombres que no se negocian

`GET` / `POST /v1/consultas/{id}/aviso-105` · `UbicacionAviso` · `asegurarPermisoUbicacion` · `leerUnaVez` · `tiempoMaximo` · `PermisoUbicacion.concedido` / `.denegado` · `LecturaUbicacion` (`latitud`, `longitud`, `precisionM`, `hora`) · `Dependencias.ubicacion` · `apps/movil/lib/bordes/ubicacion.dart` · `ubicacion_disponible` · `habilitado` · `registrado_en` · `mensaje.placa` · `mensaje.candidatos[].orden`, `codigo_requisitoria`, `nombre` · `AVISO_105_SIMULADO` · `AVISO_YA_REGISTRADO` · `AVISO_NO_HABILITADO` · "Avisar al 105 (simulado)" · "Registrar aviso simulado" · "Cancelar" · "SIMULACIÓN" · "No incluye fotos." · "Posible coincidencia — requiere revisión" · "Ubicación no disponible." · "Ubicación no disponible: la app no tiene permiso de ubicación." · "Aviso simulado registrado" · "Aviso simulado registrado · hh:mm" · "No se pudo registrar el aviso simulado; intente nuevamente." · "Reintentar" · "Volver" · "Aviso simulado al 105" (etiqueta de la bitácora) · "No se pudo preparar el aviso simulado al 105; intente nuevamente" · "Reintentar, aviso al 105 (simulado)" · "Comprobando…" (A13, v1.2) · "Ubicación disponible: sí/no"

## Rutas de cada rol

| Rol | Rutas | Origen |
|---|---|---|
| DEV-A | `apps/movil/` (salvo pruebas), `contratos/api/openapi.json` | AGENTS.md |
| DEV-B | `services/api/` (salvo `tests/`), **solo para HU-09 y después del corte**, con una M-n del LEAD | DECISIÓN PROPUESTA 1 |
| TESTER | `services/api/tests/`, `apps/movil/test/`, `apps/movil/integration_test/`, `pruebas/datos/`, `informes/TESTER-HU-09.md` | AGENTS.md |

## Decisiones propuestas (no venían en la tarea)

| # | Decisión | Por qué hace falta | Estado |
|---|---|---|---|
| 1 | Ramas y orden de la §8: la app en `hu-09` desde el 7-dic; el *endpoint* después del merge de la API en Java, en `services/api/`, por DEV-B | Si el *endpoint* va antes del veredicto de Java, rompe la equivalencia con Python (`openapi.json`) | Aprobada (humano vía PM, 2-dic) |
| 2 | Dos operaciones (`GET` vista previa, `POST` registro) en `/v1/consultas/{id}/aviso-105` con los códigos de §1 | El ADR-0016 deja "el endpoint y su contrato" al LEAD. La vista previa necesita datos de la API (nombre y código) **sin** registrar (E5) | Aprobada (humano vía PM, 2-dic) |
| 3 | `POST` rechaza con 422 cualquier campo que no sea `ubicacion_disponible` | Que las coordenadas no puedan llegar a la API ni por error (ADR-0016 punto 4). Es distinto de la regla general de "campos de más se ignoran" (CONTRATO-API-JAVA V7), porque es una operación nueva | Aprobada (humano vía PM, 2-dic) |
| 4 | La vista previa no deja evento en la bitácora | E5 dice que cancelar no registra ningún aviso; un evento de "vista previa" no lo pide la HU | Aprobada (humano vía PM, 2-dic) |
| 5 | Tiempo máximo de la lectura de ubicación: 10 s (provisional) | El ADR-0016 lo propone "a fijar en el ADR-0011" | Aprobada (humano vía PM, 2-dic) |
| 6 | 409 `AVISO_YA_REGISTRADO` en la app se muestra como "ya registrado" (A3), no como error | Es verdad que hay aviso; mostrar AVI-03 mentiría al revés | Aprobada (humano vía PM, 2-dic) |

## Fuera del contrato (deciden DEV-A y DEV-B)

Cómo se garantiza "un solo aviso" en la base (índice, bloqueo), cómo se lee la fuente de personas, la estructura de los widgets y del estado en Flutter, y la versión exacta de `geolocator` (fijada, sin rangos). Siempre dentro del ADR-0016, el ADR-0017 y el ADR-0021.

## Preguntas abiertas para el humano

1. **RESUELTA (humano, 2-dic): NO, solo la placa.** **P1 (placa, PA #15):** ¿el mensaje de una placa lleva el **código de requisitoria**? **Recomendación: no**, solo la placa. La HU dice "placa **o** código de requisitoria" (E1 se cumple con la placa) y el PA #15 sigue abierto. Si lleva código, la API tendría que guardarlo al consultar (migración V5) o volver a preguntar a la fuente: más trabajo y más datos.
2. **RESUELTA (humano, 2-dic): opción A.** **P2 (rostro, varios candidatos):** el revisor confirma **la consulta**, no un candidato (HU-06), y una consulta puede tener hasta 3. ¿Qué persona va en el aviso?
   - **A.** Todos los candidatos de la consulta, en su orden, con código y nombre, bajo "Posible coincidencia — requiere revisión". Con un solo candidato es exactamente la HU. **Recomendada:** no cambia HU-06 y no supone a quién confirmó el revisor.
   - **B.** Solo el candidato 1 (el de mayor score). Puede nombrar a una persona que el revisor no confirmó.
   - **C.** El revisor elige el candidato al confirmar. Es lo más exacto, pero cambia HU-06 (API, app y pruebas) justo después de su veredicto.
3. ~~¿Aprueba las decisiones propuestas 1 a 6?~~ Aprobadas (2-dic).

## Changelog

| Versión | Fecha | Cambio | Motivo | Aprobado por |
|---|---|---|---|---|
| v1.7 | 2026-12-15 | §4.1 punto 5: `firebaselogging.googleapis.com` (telemetría de ML Kit) es la única excepción de red durante el aviso; que no lleve ubicación, NO VERIFICADO | P9 ROJO en la sesión: el contrato no nombraba esa telemetría. El humano eligió la opción A (adenda 4 M-12) | Humano vía PM (2026-12-15) |
| v1.9 | 2026-12-15 | §8.2: corte y PR conjuntos con la API en Java; las pruebas de la API corren sin `--api-java` | Evita reintegrar HU-09 y repetir la suite | Humano vía PM (2026-12-15) |
| v1.10 | 2026-12-17 | A13: en VER-02 el texto del error cambia. PLA-05 y el resto de A13, igual | CONTRATO-HU-13 v1.2 | Humano (vía PM), 2026-12-17 |
| v1.8 | 2026-12-15 | §4.1 punto 6: el permiso "Aproximada" cuenta como concedido; NO VERIFICADO en el teléfono | Observación 2 de la aprobación del UX (`61eb49b`): el contrato no lo decía. El humano eligió la opción A, dejarlo como está (adenda 1 M-13) | Humano vía PM (2026-12-15) |
| v1.6 | 2026-12-15 | §4.1 punto 4: la sesión va entera en el puesto de la PC; interior profundo y tiempo agotado con GPS encendido, NO VERIFICADO en el teléfono | El humano no puede alejarse de la PC | Humano vía PM (2026-12-15) |
| v1.5 | 2026-12-15 | §4.1 nueva: sesión del S23 sin TalkBack; red con PCAPdroid en un solo aviso, sin nivel 2; lo no cubierto va como NO VERIFICADO. El comportamiento no cambia | Decisión del humano (PM, 15-dic) | Humano vía PM (2026-12-15) |
| v1.4 | 2026-12-09 | §8.1: adelanto en local en la rama `hu-09-java` (`hu-09` + merge local de `api-java`). *Endpoint* en `services/api-java/`. Pruebas de la API solo con `--api-java`. Si hace falta Flyway V5, volumen nuevo `datos-bd-hu09`. S23 el lunes 14-dic | El humano adelanta el punto 2 (HU-09) en local, sin esperar el merge de `api-java` (PM, 9-dic) | Humano vía PM (2026-12-09) |
| v1.3 | 2026-12-02 | §2: `parametros.tipo` (`placa` o `rostro`) en `AVISO_105_SIMULADO`. BIT-02 arma el ID con él; si falta, muestra el `consulta_id` completo | Pregunta del DEV-A: el ID `C-`/`V-` de BIT-02 que pidió el humano en la v1.2 necesita el tipo, y el evento no lo traía (el supervisor no puede abrir la consulta de otro agente). El contrato no lo decía | LEAD (consecuencia directa de la v1.2 aprobada); se informa al humano vía PM |
| v1.2 | 2026-12-02 | A13: cuándo va el `GET` de la vista previa y qué se ve si falla (bloque gris con "Reintentar" en lugar del botón; no ERR-01). A16 a A19: 409 `AVISO_NO_HABILITADO`, 201 con otra forma, formato del ID y de la hora, tiempo máximo de 15 s | Hallazgos del DEV-A (`fe319e0`; informe `b7d6eba` §3): la v1 mandaba a ERR-01, que en la app es "No tiene permiso…" (403, HU-02), y no decía cuándo se pide la vista previa. El contrato no lo decía | Humano vía PM (2026-12-02), con estos agregados: el texto del bloque de A13, su accesibilidad (UX) y el ID en BIT-02 |
| v1.1 | 2026-12-02 | §8: `hu-09` sale ya de `hu-05` `89c7808`; sin contenedores hasta el *endpoint*. §3.1 nueva: borde `UbicacionAviso` (nombres fijos). §5: `flutter_test` ya; `integration_test` y S23 después | El humano autorizó adelantar HU-09 (PM, 2-dic). Sin un borde con nombre, el TESTER no puede escribir A4 a A7 y A14 sin ver el código del DEV | Humano vía PM (2026-12-02) |
| v1 | 2026-12-02 | Versión inicial | Encargo PM (2-dic) | Humano vía PM (2026-12-02): P1 no, P2 A, decisiones 1 a 6 |
