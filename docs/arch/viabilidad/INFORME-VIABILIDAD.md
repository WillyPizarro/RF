# Informe de viabilidad para una implementación productiva (brecha B4)

- **Rol / fecha:** ARCH, 2026-12-01. Encargo del PM aprobado por el humano (PRD `f4c9a16`, brecha B4).
- **Estado:** **ESQUELETO.** Las secciones marcadas `PENDIENTE` se completan después. La sección 5 (biometría) espera la recomendación final de umbrales con la sanidad (3 y 4-dic). Nada de este informe está aprobado por el humano.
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
| Stack | `PENDIENTE` | Python o Java (sección 4.2) |
| App y dispositivos | `PENDIENTE` | ML Kit y modelos de teléfono (sección 4.3) |
| Infraestructura | `PENDIENTE` | Ambiente del MININTER y residencia de datos (sección 4.4) |
| Operación y soporte | `PENDIENTE` | PA #10 |

## 1. Qué demostró el MVP y qué no

**Demostrado (con datos sintéticos y simuladores):** `PENDIENTE` de completar con los veredictos del LEAD. Base: HU-01 a HU-08 (acceso, placa manual y por OCR, rostro con revisión humana, bitácora fail-closed, simuladores con contrato).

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
- Producción: Keycloak documentado con dos variantes (del MININTER o propio), login OIDC con MFA (brecha 4). Costo estimado de construirlo: unos 3 días de DEV (evaluación PA-37-39). `PENDIENTE`: qué variante y dónde viven los roles.

### 4.2 Stack (ADR-0017 a 0019, PA #37)

- App en Flutter (hecho), NGINX (hecho), API, simuladores y motor en Python (ADR-0019, **sujeto a que el MININTER acepte Python**).
- Si el MININTER exige Java en la API: de 8 a 10 días de DEV (evaluación PA-37-39). El motor queda como servicio interno reemplazable.
- `PENDIENTE`: respuesta del MININTER.

### 4.3 App y dispositivos (ADR-0010, ADR-0017, PA #11, #12, #31, #41)

- Solo Android y solo en línea (PA #11 y #12).
- ML Kit: telemetría (sección 2). Para producción: mantener e informar, cortar el envío (B1 o MDM, con riesgo contractual frente a Google) o cambiar de motor de OCR y de detección facial (opción C de la evaluación de HU-04, ADR nuevo).
- Modelos de teléfono: cada cámara cambia los puntajes; todo cambio obliga a recalibrar (ADR-0019 punto 5, PA #41).
- MDM y borrado remoto (brecha 7).

### 4.4 Infraestructura y despliegue (ADR-0009, ADR-0018, PA #8, #42)

- MVP: VPS del proveedor con docker compose y Supabase en la nube.
- Producción: ambiente del MININTER. Lo que hay que pedir: PA #42 y su [revisión](../evaluaciones/PA-42-revision-instalacion.md).
- Llaves gestionadas por la entidad (KMS o HSM), mTLS hacia las fuentes (tabla de controles).

### 4.5 Seguridad y auditoría

- Bitácora firmada o con hash encadenado y sellado de tiempo (brecha 5).
- Circuit breaker y monitoreo de fuentes reales (brecha 9).
- `PENDIENTE`: pruebas de seguridad (escaneo de vulnerabilidades, revisión de código, pentest) que exija el MININTER (PA #42 punto e).

### 4.6 Desempeño

- `PENDIENTE` del informe de carga del TESTER (B2, `informes/TESTER-CARGA.md`, corrida del 3-dic), con los supuestos declarados (PA #4). Decir qué escala se probó y qué falta medir con la carga real.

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
| API en Java (si no se acepta Python) | 8 a 10 días de DEV | Evaluación PA-37-39 |
| Keycloak | Unos 3 días de DEV | Evaluación PA-37-39 |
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
- stack no aceptado (PA #37);
- ambiente del MININTER sin contenedores o sin salida a internet (revisión del PA #42).

## 8. Hoja de ruta propuesta `PENDIENTE`

Fases, en orden: decisiones del MININTER y Legal → convenios y contratos técnicos de las fuentes → ambiente e identidad → calibración real → piloto controlado → producción. Cada fase con su condición de entrada.

## 9. Decisiones que necesita el MININTER

Lista de los puntos abiertos que bloquean la producción: PA #2, #3, #6, #7, #10, #11, #12, #15, #16, #25, #31 (producción), #37, #38, #40, #41 y #42. `PENDIENTE`: ordenarlos por lo que bloquean.
