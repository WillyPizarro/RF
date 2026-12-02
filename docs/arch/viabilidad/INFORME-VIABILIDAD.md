# Informe de viabilidad para una implementación productiva (brecha B4)

- **Rol / fecha:** ARCH, 2026-12-01. Encargo del PM aprobado por el humano (PRD `f4c9a16`, brecha B4).
- **Estado:** **ESQUELETO.** Las secciones marcadas `PENDIENTE` se completan después. La sección 5 (biometría) espera la recomendación final de umbrales con la sanidad (3 y 4-dic). Nada de este informe está aprobado por el humano.
- **Actualización 2026-12-02 (encargo del PM):** se aplican los cambios por la API en Java, con el [ADR-0021](../adrs/0021-api-java-spring-boot.md) **aceptado** (D1 a D4 y adenda del PM). Es la tabla §5.4 de la [evaluación PA #37](../evaluaciones/PA-37-api-java-reestimacion.md). La §5 (biometría) sigue sin tocar hasta después del bloque del 4-dic.
- **Dependencia de merge:** el ADR-0021 y la evaluación PA #37 viven en la rama `arch-api-java` (`0b9ff16`). Esta rama los enlaza sin copiarlos, así que **`arch-api-java` se mergea antes que `arch-viabilidad`**. Si se mergea al revés, los dos enlaces quedan rotos hasta el merge siguiente.
- **Actividad que cubre:** Componente 2, entrega.
- **Qué no es:** no es asesoría legal (las citas a la Ley N.º 29733 son a validar por Legal del MININTER). No es un presupuesto: los costos son órdenes de magnitud con supuestos.

## 0. Conclusión `PENDIENTE`

Se escribe al final, con una de tres respuestas por eje: **viable**, **viable con condiciones** o **no viable sin una decisión del MININTER**. Borrador de la estructura:

| Eje | Veredicto | Condición principal |
|---|---|---|
| Legal y datos personales | `PENDIENTE` | Base legal del tratamiento biométrico (sección 2) |
| Fuentes e integración | `PENDIENTE` | Convenios (sección 3, matriz B5) |
| Biometría | `PENDIENTE` (después del 4-dic) | Recalibración con fotos de referencia reales (sección 5) |
| Identidad y acceso | `PENDIENTE` | Keycloak del MININTER (sección 4.1) |
| Stack | `PENDIENTE` | Decidido: API en Java 21 con Spring Boot 4.1.x ([ADR-0021](../adrs/0021-api-java-spring-boot.md)); motor y simuladores en Python, el motor reemplazable por uno certificado (sección 4.2) |
| App y dispositivos | `PENDIENTE` | ML Kit y modelos de teléfono (sección 4.3) |
| Infraestructura | `PENDIENTE` | Ambiente del MININTER y residencia de datos (sección 4.4) |
| Operación y soporte | `PENDIENTE` | PA #10 |

## 1. Qué demostró el MVP y qué no

**Demostrado (con datos sintéticos y simuladores):** `PENDIENTE` de completar con los veredictos del LEAD. Base: HU-01 a HU-08 (acceso, placa manual y por OCR, rostro con revisión humana, bitácora fail-closed, simuladores con contrato). Las historias se construyeron con la API en Python. La API en Java las cubre si pasa la misma suite del TESTER, con el veredicto del LEAD antes del corte. La demo va con Java (adenda del PM, 2026-12-02). Hay que decir aquí con qué versión de la API se dio cada veredicto.

**No demostrado, por diseño del MVP:**

- conexión a fuentes reales (PA #6, #17);
- calibración biométrica (la demo NO ESTÁ CALIBRADA: plan de calibración de la demo, ADR-0004 §3);
- desempeño con la carga real (B2 mide con supuestos, PA #4);
- operación en el ambiente del MININTER (B1, PA #8 y #42);
- políticas de seguridad avanzadas (documentadas, no construidas; PA #17).

## 2. Legal y datos personales (Ley N.º 29733)

Base: TECH-DESIGN, "Protección de datos personales" (matriz de tratamiento, controles, brechas 1, 2, 5, 8 y 10); ADR-0008. `PENDIENTE` de redactar. Puntos a cubrir:

- **Base legal** del tratamiento biométrico (dato sensible) y de la consulta de requisitorias: brecha 1. Decide Legal.
- **Evaluación de impacto** formal, con la retención de capturas de candidatos (hasta 24 h) como riesgo principal: brecha 2.
- **Retención** de la bitácora y de las capturas: PA #16.
- **Residencia de datos:** en el MVP, Postgres en Supabase fuera del Perú (brecha 8). En producción, ambiente del MININTER.
- **Telemetría de ML Kit:** flujo transfronterizo a `firebaselogging.googleapis.com` con un identificador de instalación (brecha 10). Decisión del MVP: se mantiene y se informa (botón "i" y texto por escrito; PA #31). Evaluación del bloqueo: `docs/arch/evaluaciones/PA-31-bloqueo-telemetria-mlkit.md`, en la rama `arch-mlkit-bloqueo` (`5212af5`, pendiente de merge). Pregunta abierta para Legal y para producción.
- **Aviso a la persona fotografiada:** PA #25.
- **Inscripción del banco de datos** y procedimiento ARCO: tabla de controles del TECH-DESIGN.

## 3. Fuentes e integración

Base: [matriz de integración (B5)](MATRIZ-INTEGRACION.md). `PENDIENTE` de resumir aquí: qué fuente exige convenio, cuál es interna del sector, y el riesgo de que los contratos reales obliguen a reescribir adaptadores (nunca la app). Nota: una fuente biométrica que compare por su cuenta (por ejemplo, RENIEC) reemplaza el motor y mueve la captura a un tercero (matriz, nota B).

## 4. Brechas técnicas

### 4.1 Identidad y acceso (ADR-0003, ADR-0020, PA #3, #38)

- MVP: Supabase Auth, 3 roles, usuarios por script.
- Producción: Keycloak documentado con dos variantes (del MININTER o propio) y dos patrones en [KEYCLOAK.md](KEYCLOAK.md) (2026-12-02). Se recomienda el login OIDC con MFA (brecha 4). `PENDIENTE`: qué variante, dónde viven los roles y si el *realm* del MININTER exige MFA (KEYCLOAK.md §8).
- **Patrón 1** (el del ADR-0020: la API verifica la clave contra Keycloak): Spring Security, el token de la app, la app y el contrato **no cambian**; cambia la verificación de la clave y el alta de usuarios. Unos 2 a 3 días de DEV con Keycloak propio; con el del MININTER, de 1 a 1,5 más la espera de su acceso (KEYCLOAK.md §4).
- **Patrón 2** (login OIDC desde la app): ahí sí Spring Security pasa a validar el token de Keycloak con su JWK Set ([ADR-0021](../adrs/0021-api-java-spring-boot.md), punto 3, que lo dice sin separar los patrones). Suma unos 3 a 4 días. Corrige la versión anterior de este punto, que daba el JWK Set como el cambio general. **NO VERIFICADO:** las cifras son del ARCH, el DEV no las reestimó con Java.

### 4.2 Stack (ADR-0017 a 0019 y 0021, PA #37)

- **App** en Flutter y **NGINX**: hechos.
- **API en Java 21 con Spring Boot 4.1.x**, dentro del MVP ([ADR-0021](../adrs/0021-api-java-spring-boot.md), aceptado el 2026-12-02). El MININTER la exigió sin excepción (PA #37). El contrato no cambia. Usa Spring Security, JDBC con el SQL explícito de hoy (sin JPA) y Flyway. La reescritura la hace un segundo DEV, en `services/api-java/` hasta el corte (D3 y D4). El corte va antes de la demo.
- **Motor biométrico y simuladores en Python** (ADR-0019, puntos 2 y 3, vigentes). El motor es la pieza que se reemplaza por un motor certificado o de un tercero en producción (ADR-0019, punto 3; matriz B5, nota B). Los simuladores no van a producción: se reemplazan por las fuentes reales.
- **No se pidió** la aceptación escrita del MININTER de que el motor y los simuladores sigan en Python (adenda del PM, 2026-12-02). Queda como riesgo (sección 7).
- **Brecha para producción:** la API no comprueba la versión del esquema al arrancar. Con un esquema más viejo falla en la primera consulta, con un 5xx y nunca con un resultado negativo. En producción debería negarse a arrancar ([ADR-0021](../adrs/0021-api-java-spring-boot.md), punto 4).
- Detalle del costo, el cronograma y el riesgo de equivalencia: [evaluación PA #37](../evaluaciones/PA-37-api-java-reestimacion.md).

### 4.3 App y dispositivos (ADR-0010, ADR-0017, PA #11, #12, #31, #41)

- Solo Android y solo en línea (PA #11 y #12).
- ML Kit: telemetría (sección 2). Para producción: mantener e informar, cortar el envío (B1 o MDM, con riesgo contractual frente a Google) o cambiar de motor de OCR y de detección facial (opción C de la evaluación de HU-04, ADR nuevo).
- Modelos de teléfono: cada cámara cambia los puntajes; todo cambio obliga a recalibrar (ADR-0019 punto 5, PA #41).
- MDM y borrado remoto (brecha 7).

### 4.4 Infraestructura y despliegue (ADR-0009, ADR-0018, PA #8, #42)

- MVP: VPS del proveedor con docker compose y Supabase en la nube.
- Producción: ambiente del MININTER. Lo que hay que pedir: PA #42 y su [revisión](../evaluaciones/PA-42-revision-instalacion.md).
- Llaves gestionadas por la entidad (KMS o HSM), mTLS hacia las fuentes (tabla de controles).
- **Con la API en Java** ([evaluación PA #37](../evaluaciones/PA-37-api-java-reestimacion.md), §5.1 y §5.2), el servidor corre **dos runtimes**: la JVM (imagen Temurin 21 para `api` y `herramientas`) y Python (motor y simuladores). La JVM lleva un tope de memoria de unos 512 MB. La construcción baja dependencias también de Maven Central, además de Docker Hub, PyPI y GitHub. Esto suma al pedido de salida a internet del PA #42 (i) ([revisión del PA #42](../evaluaciones/PA-42-revision-instalacion.md), actualización del 2026-12-02).

### 4.5 Seguridad y auditoría

- Bitácora firmada o con hash encadenado y sellado de tiempo (brecha 5).
- Circuit breaker y monitoreo de fuentes reales (brecha 9).
- `PENDIENTE`: pruebas de seguridad (escaneo de vulnerabilidades, revisión de código, pentest) que exija el MININTER (PA #42 punto e).

### 4.6 Desempeño

- `PENDIENTE`. Base: informe de carga del TESTER (B2, `informes/TESTER-CARGA.md`), con los supuestos declarados (PA #4). Decir qué escala se probó y qué falta medir con la carga real.
- La corrida medida de B2 (TESTER `934124b`, 2026-12-02) se hizo **con la API en Python**, en la PC, con 10 agentes: 0 errores y 0 violaciones de la regla 7. Como la demo y la entrega van con Java, **el número que va en este informe sale de repetir B2 con la API en Java**, con el mismo perfil, antes de cerrar el informe ([ADR-0021](../adrs/0021-api-java-spring-boot.md), Consecuencias). Los dos resultados se muestran juntos y no se mezclan. Propuesta: en esa corrida, medir también la memoria y la CPU con `docker stats` ([revisión del PA #42](../evaluaciones/PA-42-revision-instalacion.md), punto 6).

## 5. Biometría `PENDIENTE` (después del 4-dic)

Se completa con la recomendación final de umbrales (rama `arch-sanidad-sfhq`) y el informe de evaluación biométrica (B3). Debe decir:

- la demo **no está calibrada**: umbral alto 0,363 (referencia de OpenCV) y bajo 0,28 (arbitrario);
- qué mostró la sanidad (tasas observadas en 2 personas, plan §6.1) y por qué no se extrapola;
- qué exige una calibración real (ADR-0004 §3; brecha 6): fotos de referencia reales con su cantidad, antigüedad y calidad (PA #40), los modelos de teléfono reales (PA #41), una población representativa y la evaluación por subgrupo;
- prueba de vida y anti-suplantación (brecha 6);
- 1:1 o lista acotada (PA #7), y el motor (SFace o uno certificado).

## 6. Costos `PENDIENTE`

Órdenes de magnitud, con supuestos. Categorías a estimar (sin cifras todavía, salvo las ya documentadas):

| Concepto | Dato disponible hoy | Fuente |
|---|---|---|
| Infraestructura del MVP | VPS de US$ 6 a 12 al mes; Supabase gratis, con la sugerencia de un mes del plan Pro | `MANUAL-DESPLIEGUE.md` §1; TECH-DESIGN, riesgos |
| API en Java (hecha dentro del MVP; no es un costo de producción) | Unos 14 días de un segundo DEV (12 a 17), de 3,5 a 5 del TESTER y unos 3 del LEAD | [Evaluación PA #37](../evaluaciones/PA-37-api-java-reestimacion.md), §1; ADR-0021 |
| Keycloak | Patrón 1: unos 2 a 3 días de DEV (propio) o 1 a 1,5 (del MININTER, más la espera); patrón 2: 3 a 4 días más | [KEYCLOAK.md](KEYCLOAK.md) §4; evaluación PA-37-39 |
| Infraestructura productiva | `PENDIENTE`: depende del ambiente del MININTER | PA #42 |
| Integración de cada fuente real | `PENDIENTE`: depende de cada convenio y contrato técnico | Matriz B5 |
| Calibración y evaluación biométrica real | `PENDIENTE`: personas, fotos, sesiones, por modelo de teléfono | PA #40, #41 |
| Motor biométrico certificado o de un tercero | `PENDIENTE` | Matriz B5, nota B |
| Licencias (MDM, HSM, certificados) | `PENDIENTE` | Tabla de controles |
| Operación y soporte | `PENDIENTE` | PA #10 |

## 7. Riesgos `PENDIENTE`

Base: TECH-DESIGN, "Riesgos técnicos abiertos". Matriz probabilidad × impacto a completar. Riesgos que no pueden faltar:

- convenios de fuentes que no llegan o que entregan otros campos (PA #6);
- base legal del tratamiento biométrico no confirmada (brecha 1);
- umbrales usados sin recalibrar en otra población u otros teléfonos (PA #40, #41);
- telemetría de terceros sin decisión para producción (PA #31);
- revisor no disponible (PA #2) o el agente se revisa a sí mismo (ADR-0003);
- **dos runtimes en operación** (JVM en la API y Python en el motor y los simuladores): más memoria, dos cadenas de parches y dos ecosistemas de dependencias que escanear ([ADR-0021](../adrs/0021-api-java-spring-boot.md), Consecuencias);
- **equivalencia de la API en Java:** la validación de Jackson y Bean Validation no es la de Pydantic. Donde la suite no cubre un caso borde, Java puede responder distinto sin que se vea. Se mitiga con la tabla de reglas de validación del contrato de la reescritura y con pruebas nuevas del TESTER ([evaluación PA #37](../evaluaciones/PA-37-api-java-reestimacion.md), §2.3);
- **motor y simuladores en Python sin aceptación escrita del MININTER** (adenda del PM): si lo objeta para producción, el motor se reemplaza por uno certificado (ADR-0019, punto 3) y los simuladores salen con las fuentes reales;
- ambiente del MININTER sin contenedores o sin salida a internet (revisión del PA #42).

## 8. Hoja de ruta propuesta `PENDIENTE`

Fases, en orden: decisiones del MININTER y Legal → convenios y contratos técnicos de las fuentes → ambiente e identidad → calibración real → piloto controlado → producción. Cada fase con su condición de entrada.

## 9. Decisiones que necesita el MININTER

Lista de los puntos abiertos que bloquean la producción: PA #2, #3, #6, #7, #10, #11, #12, #15, #16, #25, #31 (producción), #38, #40, #41 y #42. `PENDIENTE`: ordenarlos por lo que bloquean.

El PA #37 ya no está en la lista: la API en Java está decidida ([ADR-0021](../adrs/0021-api-java-spring-boot.md)). Por la adenda del PM (2026-12-02), **no se pide** la aceptación escrita del motor y los simuladores en Python.
