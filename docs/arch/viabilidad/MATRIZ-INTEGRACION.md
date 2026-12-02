# Matriz de integración de fuentes (brecha B5)

- **Rol / fecha:** ARCH, 2026-12-01. Encargo del PM aprobado por el humano (PRD `f4c9a16`, sección "Cobertura de las actividades del servicio", brecha B5).
- **Estado:** PROPUESTA con supuestos marcados. Pendiente de aprobación del humano y de la respuesta del MININTER (PA #6, #15, #35, #40).
- **Actualización 2026-12-02 (API en Java, [ADR-0021](../adrs/0021-api-java-spring-boot.md) aceptado):** revisada. **Ninguna fila cambia.** Las fuentes solo las alcanza la API, y la API en Java mantiene el contrato (`contratos/api/`, `contratos/fuentes/`), los timeouts y la regla 7 (ADR-0021, puntos 2 y 6). Los adaptadores se reescriben en Java junto con la API. Solo se precisan la fila de identidad y la nota C. El ADR-0021 vive en la rama `arch-api-java` (`0b9ff16`), que se mergea antes que esta.
- **Actividad que cubre:** Componente 1, fuentes e interoperabilidad.
- **Base:** `contratos/fuentes/*.yaml` (contrato HU-08 v1), [ADR-0006](../adrs/0006-simuladores-fuentes.md), [ADR-0004](../adrs/0004-verificacion-facial.md), [ADR-0008](../adrs/0008-retencion-datos-personales.md), [evaluación HU-10](../evaluaciones/HU-10-simuladores-complementarios.md), `contratos/api/openapi.json`.

## Cómo leer esta matriz

- **Hechos del MVP** (campos, contrato, estado): salen de los archivos citados. Están verificados en `hu-05` `f4c9a16`.
- **Todo lo que dice cómo es la fuente real** (entidad, convenio, protocolo, campos reales) es un **SUPUESTO**. Nadie del MININTER lo confirmó. Lleva la marca `[S]` y el punto abierto que lo resuelve.
- El prototipo **no se conecta a ninguna fuente real** (regla 4 del encargo, PA #17). Cada fuente es un simulador con contrato OpenAPI. Pasar a la fuente real es escribir otro adaptador en la API o cambiar su URL, sin tocar la app (ADR-0006 punto 2).

## 1. Matriz

| Fuente (MVP) | Entidad responsable probable `[S]` | Campos que usa el prototipo (contrato) | Qué ve el usuario | Autorización o convenio esperado `[S]` | Protocolo `[S]` | Dependencias | Estado en el MVP | Supuestos y puntos abiertos |
|---|---|---|---|---|---|---|---|---|
| **Placas** (datos del vehículo) — `placas.yaml`, `GET /placas/{placa}` | Registro vehicular: SUNARP. Puede que el MININTER o la PNP ya tengan una réplica o un servicio propio | `placa`, `marca`, `modelo`, `color`, `tipo`, `es_sintetico` | El agente ve **solo** "con / sin requisitoria"; marca, modelo y color no se muestran (`RespuestaConsultaPlaca`: `consulta_id`, `placa`, `resultado`, `motivo`, `consultado_en`) | Convenio interinstitucional o servicio publicado en la Plataforma de Interoperabilidad del Estado (PIDE) | REST o SOAP por PIDE, o servicio interno del MININTER | Adaptador `FuentePlacas`; timeout 3 s y 1 reintento (ADR-0014); bitácora fail-closed (ADR-0005) | Simulado (`simuladores`, semilla `ZZ`). HU-03 y HU-04 construidas | PA #6 (qué fuente), PA #15 (qué datos se muestran). **Ver nota A** |
| **Requisitorias vehiculares** — hoy dentro de `placas.yaml` (`requisitoria_vigente`, `requisitoria`) | PNP (requisitorias de vehículos por orden judicial o denuncia de robo). El dato lo origina el Poder Judicial o el Ministerio Público | `requisitoria_vigente`, `requisitoria.codigo`, `.motivo`, `.autoridad`, `.fecha_emision` | Solo el resultado: "con / sin requisitoria" | Acceso interno del sector Interior (el MININTER es el titular de la PNP), con la autorización de su área de TI y la de Legal | Probablemente un servicio interno del sector, no PIDE | Ídem; **`404 PLACA_NO_REGISTRADA` ≠ "sin requisitoria"** (regla 7) | Simulado. HU-03 construida | PA #6. Que un `404` o un error nunca se vuelvan "sin requisitoria" se mantiene con cualquier fuente real. **Ver nota A** |
| **Requisitorias de personas** — `requisitorias-personas.yaml`, `GET /personas/{id}` | PNP (requisitorias de personas). Las órdenes las emite el Poder Judicial | `persona_id`, `nombres`, `apellidos`, `documento` (sintético `SIM-`), `requisitoria.*`, `foto_ids` | El agente **no** ve datos de la persona: solo "Posible coincidencia — requiere revisión", "No concluyente" o "Sin coincidencia". El revisor ve la captura y la referencia (HU-06) | Acceso interno del sector Interior; la base legal del uso para la verificación facial la confirma Legal (brecha 1 del TECH-DESIGN) | Servicio interno del sector `[S]` | Adaptador `FuenteRequisitorias`; se usa junto con la galería | Simulado. HU-05 y HU-06 construidas | PA #6, PA #7 (1:1 o lista), PA #15, PA #16 (retención) |
| **Fotos de referencia (biometría)** — `requisitorias-personas.yaml`, `GET /personas/{id}/fotos/{foto_id}`, y **galería** — `galeria.yaml`, `GET /galeria` | Varias posibles: RENIEC (foto del DNI), PNP (ficha de identificación policial), Poder Judicial (foto de la requisitoria) | Galería: `version`, `personas[].persona_id`, `personas[].foto_ids`. Foto: bytes JPEG o PNG con `Cache-Control: no-store` | El revisor ve la referencia junto a la captura. El agente nunca la ve | RENIEC: convenio con RENIEC para el uso de la foto o de su servicio de verificación biométrica. PNP: interno. En todos los casos, base legal del tratamiento biométrico (dato sensible, Ley N.º 29733) validada por Legal | RENIEC: servicio propio o PIDE `[S]`. PNP: interno `[S]` | Adaptador `FuenteGaleria`; el motor calcula los embeddings y los guarda en caché por versión de galería y de modelo (ADR-0004) | Simulado. Galería de demo con 2 personas del equipo con consentimiento y 18 SFHQ sintéticas (ADR-0008, plan de calibración de la demo) | PA #40 (qué fotos hay, cuántas, de qué antigüedad y calidad), PA #41 (teléfonos), PA #7. **Ver nota B** |
| **Registro vehicular complementario (SUNARP)** — `registro-vehicular` | SUNARP | Propuesto: `placa`, `marca`, `modelo`, `color`, `anio`, `estado_registral`. **Sin propietario** (esquema cerrado) | Solo a pedido, una por una (HU-10) | Convenio con SUNARP o servicio por PIDE `[S]` | Ídem `[S]` | Adaptador propio; URL `FUENTE_REGISTRO_VEHICULAR_URL` | **Diseñado, sin desarrollo** (HU-10 fuera de la construcción, decisión del 24-nov) | PA #35 (si el MININTER la acepta y qué campos), PA #36, PA #15 (si muestran propietario, se reabre la matriz de tratamiento) |
| **Papeletas (SAT Lima)** — `papeletas` | SAT de Lima. Fuera de Lima: municipalidades provinciales y SUTRAN | Propuesto: `placa`, `cobertura`, `cantidad`, `monto_pendiente`, `hay_grave` | Solo a pedido; "Sin papeletas pendientes registradas en SAT Lima" con la leyenda de cobertura | Convenio con el SAT `[S]`; una fuente nacional exigiría varios convenios | REST o SOAP `[S]` | Adaptador propio; URL `FUENTE_PAPELETAS_URL` | **Diseñado, sin desarrollo** | PA #35 (¿solo Lima o fuente nacional?) |
| **Identidad de los usuarios** (no es una fuente de consulta, pero es una integración) | MININTER (Keycloak institucional) o el proveedor | Usuario, clave, rol (`agente`, `revisor`, `supervisor`) | — | Interno del MININTER | OIDC | Hoy Supabase Auth (ADR-0003); Keycloak documentado (ADR-0020). Si la API verifica la clave contra Keycloak (patrón 1), el token y Spring Security no cambian; solo con login OIDC desde la app (patrón 2) se cambia la llave por su JWK Set ([KEYCLOAK.md](KEYCLOAK.md) §2) | Supabase Auth en el MVP | PA #3, PA #38 |

## 2. Notas

**A. Placas y requisitorias vehiculares pueden ser dos fuentes reales.** En el MVP vienen juntas en `placas.yaml`, porque así lo pedía HU-03. En la realidad es probable `[S]` que los datos del vehículo (SUNARP) y la requisitoria (PNP) vivan en sistemas distintos, con convenios y disponibilidad distintos. Si es así:

- la app no cambia;
- el adaptador `FuentePlacas` pasa a llamar a dos fuentes y combina las respuestas;
- hay que decidir qué responde la API si una de las dos falla. La regla 7 obliga a que una falla de la fuente de requisitorias dé `FUENTE_NO_DISPONIBLE` y nunca "sin requisitoria". Si solo falla la de datos del vehículo, el resultado de requisitoria se puede mostrar, porque el agente no ve los datos del vehículo (PA #15).

**B. La fuente biométrica real puede comparar ella misma.** Si el MININTER usa un servicio que recibe la captura y devuelve candidatos (por ejemplo, la verificación de RENIEC), se reemplaza el motor (`MotorBiometrico`, ADR-0019), no solo el adaptador de galería (ADR-0006, Consecuencias). En ese caso:

- la captura sale del sistema hacia ese tercero: cambia la matriz de tratamiento y la evaluación de impacto;
- los umbrales y las bandas ("Posible coincidencia", "No concluyente", "Sin coincidencia") hay que volver a fijarlos sobre los puntajes de ese motor. Los de la demo no sirven (PA #40, ADR-0019 punto 5);
- si RENIEC solo ofrece verificación 1:1 (confirmar un DNI declarado), no sirve para buscar en una lista. Eso choca con el ADR-0004 y depende del PA #7.

**C. Lo que no cambia con ninguna fuente real.**

- La app solo habla con la API (ADR-0001).
- Ningún error se vuelve un resultado negativo (regla 7).
- Toda consulta lleva motivo y queda en la bitácora antes de devolver el resultado (ADR-0005).
- La captura facial se borra según el ADR-0008.
- Las fuentes no se publican hacia afuera: solo las alcanza la API.
- El lenguaje de la API. Con Java (ADR-0021), los adaptadores mantienen los mismos contratos, timeouts y reintentos. Si una fuente real exige mTLS, el certificado del cliente va en el almacén de llaves de la JVM y no en el código. Es configuración del DEV en el paso 5.

## 3. Qué hace falta para pasar cada fuente de simulada a real

| Paso | Quién | Para cada fuente |
|---|---|---|
| 1. Confirmar la entidad y el sistema concretos | MININTER (PA #6) | Nombre del sistema, dueño, si ya hay convenio vigente |
| 2. Base legal y convenio | Legal del MININTER y de la entidad dueña | Finalidad, datos que se ceden, plazo, medidas de seguridad. Para la biometría, además, la evaluación de impacto (brecha 2) |
| 3. Contrato técnico real | Entidad dueña | Protocolo, autenticación (certificado, mTLS, token), campos, códigos de error, límites de uso, ventana de disponibilidad |
| 4. Comparar con el contrato simulado | ARCH y LEAD | Campos que faltan o sobran; si cambian, se ajustan el contrato y el adaptador, nunca la app (ADR-0006) |
| 5. Adaptador, pruebas de contrato y de falla | DEV y TESTER | Las mismas pruebas de HU-08 (respuesta fuera de contrato, timeout, 500) contra la fuente real o su ambiente de prueba |
| 6. Circuit breaker y monitoreo | DEV | Brecha 9 del TECH-DESIGN |

## 4. Puntos abiertos que resuelve esta matriz cuando se respondan

- **PA #6:** fuentes concretas y si alguna tiene convenio vigente. Es el que más filas cambia.
- **PA #15:** qué datos ve el agente. Hoy, solo el resultado.
- **PA #35:** si entran SUNARP y SAT, y qué campos.
- **PA #40:** fotos de referencia reales: cantidad, fuente, antigüedad, calidad y si se pueden usar para calibrar.
- **PA #7:** 1:1 o lista acotada; decide si sirve un servicio de verificación 1:1.
