# Diagnóstico del proceso actual de consulta y verificación de requisitorias (propuesta)

**Rol:** BA. **Fecha:** 2026-12-01. **Estado:** **aprobado como propuesta por el humano el 2026-12-01 (vía PM); NO VERIFICADO hasta validarlo con el área usuaria del MININTER.** Las preguntas de la sección 9 están en el PRD como PA #1 a) a o) (`c07c68d`).
**Origen del encargo:** PRD › Cobertura de las actividades del servicio, brecha **B6** (C1: diagnóstico), commit `f4c9a16`. Encargo del PM del 2026-12-01, aprobado por el humano.
**Actividad del encargo:** "Diagnóstico de los procesos actuales de consulta y verificación de requisitorias de vehículos y personas; identificación de fuentes, restricciones de acceso y brechas tecnológicas" (`Empezar.txt`, Componente 1).

## 0. Cómo leer este documento

El MININTER todavía no dio ningún dato del proceso actual: el **PA #1 sigue abierto** ("¿cómo se consulta hoy una requisitoria, cuánto tarda, cuántas consultas al día, qué errores ocurren?"). No hubo entrevistas, observación en campo ni registros. Por eso **casi todo lo que sigue es una hipótesis de trabajo**, no una descripción comprobada.

| Marca | Significa |
|---|---|
| **[S]** | Supuesto de trabajo. No se verificó con el MININTER. Se mantiene hasta que el área usuaria lo confirme o lo corrija. |
| **[F: …]** | Sale de una fuente del proyecto, que se cita. |
| **NO VERIFICADO** | Nadie del MININTER lo dijo. Se incluye solo porque el encargo pide cubrir el tema. |
| **❓ P-xx** | Pregunta exacta para el negocio (sección 9). P-01 a P-15 equivalen al PRD PA #1 a) a o). |

**No se da ninguna cifra** de tiempos, volúmenes ni errores. Donde haría falta una cifra, se deja la pregunta.

Lo único que hoy tiene una fuente es esto:
- "Hoy no existe una solución hecha" [F: PRD › Problema, según el equipo; `Empezar.txt`: "no tienen nada hecho"]. Se entiende como: **no existe una app móvil de consulta por placa ni de verificación facial**. No quiere decir que hoy no se consulten requisitorias: el encargo habla de "procesos actuales de consulta y verificación" [F: `Empezar.txt`].
- Lo que busca el encargo: consultar desde un celular, por placa o por rostro, con control de calidad de la captura, revisión humana de coincidencias, bitácora con motivo y sin identificación masiva [F: `Empezar.txt`, Componente 2].

## 1. Resumen

- **Hipótesis central [S]:** hoy el personal en campo verifica una requisitoria **de forma indirecta**: pide la consulta a un tercero (central, operador de radio o dependencia policial) o la hace en un sistema que no está pensado para el celular. En el caso de las personas, la verificación depende del documento de identidad o del parecido con una foto o una descripción.
- **Riesgos que se suponen:** errores al dictar o anotar la placa, decisiones tomadas por el parecido físico, poca trazabilidad de quién consultó, por qué y qué se respondió, datos personales por canales informales y respuestas ambiguas cuando la fuente falla.
- **El prototipo cubre** la consulta directa por placa (HU-03, HU-04), la verificación facial con control de calidad y revisión humana (HU-05, HU-06), la bitácora con motivo (HU-07) y la capa de servicios con simuladores, lista para conectar fuentes reales (HU-08). El aviso al 105 (HU-09) y las consultas complementarias (HU-10) quedan definidos, como apoyo.
- **El prototipo no cubre** el acceso real a las fuentes (convenios y autorizaciones, PA #6 y #17), la calibración con fotos de referencia reales (PA #40), el modo sin conexión (PA #11) ni la organización de la revisión (PA #2). Son brechas de la institución, no de la app.

## 2. Actores del proceso actual

| Actor | Qué hace hoy (hipótesis) | Marca | Pregunta |
|---|---|---|---|
| Personal en campo (efectivo en patrullaje, control vehicular u operativo) | Detecta un vehículo o una persona y pide verificar si tiene requisitoria | [S] El actor existe [F: PRD › Actores]; su forma de trabajo actual es NO VERIFICADO | P-01, P-02 |
| Central, operador de radio o dependencia policial | Recibe el pedido, consulta el sistema y devuelve la respuesta | [S] NO VERIFICADO | P-03 |
| Sistema o sistemas de consulta de requisitorias (vehículos y personas) | Guardan las requisitorias vigentes y responden las consultas | [S] Se supone que existen, porque el encargo habla de "fuentes habilitadas" [F: `Empezar.txt`]; nombres, dueños y canales son NO VERIFICADO | P-04, P-05 |
| Entidad que emite o levanta la requisitoria | Origina la requisitoria y la da de baja | [S] NO VERIFICADO | P-06 |
| Registro vehicular y registro de identidad | Dan los datos del vehículo y de la persona y, quizá, una foto de referencia | [S] NO VERIFICADO. En el proyecto solo existen como simuladores (SUNARP en HU-10, ADR-0006) y como motor posible (RENIEC en ADR-0019) | P-07, PA #40 |
| Supervisor o jefe del operativo | Decide qué hacer ante un resultado positivo | [S] NO VERIFICADO | P-08 |

## 3. Pasos del proceso actual (hipótesis)

### 3.1 Vehículo (placa)

| # | Paso supuesto [S] | Variantes que hay que confirmar |
|---|---|---|
| V1 | El efectivo ve el vehículo y lee la placa | A simple vista, o con una foto en su teléfono personal |
| V2 | Pide la consulta | (a) por radio a una central; (b) por teléfono o mensajería a una dependencia; (c) él mismo, en un sistema web o de escritorio; (d) en un terminal del vehículo patrullero |
| V3 | Un operador escribe la placa en el sistema | Solo en las variantes (a) y (b) |
| V4 | El sistema responde | No se sabe qué responde: ¿solo "con/sin requisitoria" o también datos del vehículo y del propietario? (PA #15) |
| V5 | La respuesta vuelve al efectivo | Por el mismo canal: de voz o de texto |
| V6 | El efectivo decide (deja pasar, retiene, pide apoyo) | ¿Con qué protocolo? ¿Con qué segunda verificación (tarjeta de propiedad, número de motor)? |
| V7 | Registro | ¿Queda un registro de la consulta: quién la pidió, el motivo, la hora y la respuesta? ¿Dónde? |

### 3.2 Persona

| # | Paso supuesto [S] | Variantes que hay que confirmar |
|---|---|---|
| R1 | El efectivo intervino a una persona | ¿Por qué motivos se verifica a una persona? (PA #21) |
| R2 | Obtiene un dato para consultar | (a) documento de identidad; (b) nombre que la persona declara; (c) ningún documento |
| R3 | Pide la consulta | Mismos canales que en V2 |
| R4 | El sistema responde | ¿Devuelve una foto de referencia, la descripción física o solo los datos del documento? |
| R5 | El efectivo compara a la persona con lo que le respondieron | **Por apariencia**: parecido con la foto o la descripción. Si no hay documento o el documento es falso, la consulta por nombre puede no servir |
| R6 | Decide | ¿Con qué protocolo? ¿Puede trasladarla a una dependencia para verificarla? |
| R7 | Registro | Igual que V7 |

❓ P-01 a P-08 (sección 9).

## 4. Tiempos y volumen

No hay ninguna cifra [F: PRD PA #1 y PA #4]. Hacen falta estas para la línea base y para fijar umbrales:

| Medida | Valor | Pregunta |
|---|---|---|
| Tiempo desde el pedido hasta la respuesta, para una placa | Sin dato | P-09 |
| Ese tiempo para una persona, con y sin documento | Sin dato | P-09 |
| Consultas por día o por turno, de placa y de persona | Sin dato | P-10 |
| Proporción de consultas que no se pueden completar (canal saturado, sistema caído, sin señal) | Sin dato | P-11 |
| Errores conocidos (placa mal dictada, persona equivocada, requisitoria ya levantada) | Sin dato | P-12 |

**Propuesta para obtener la línea base (no está decidida):** una entrevista con el área usuaria y otra con el área técnica, y, si el MININTER lo permite, una muestra de registros de consultas **sin datos personales** (solo hora, tipo de consulta, canal y tiempo de respuesta). La decide el humano junto con el MININTER.

## 5. Riesgos del proceso actual (hipótesis)

| # | Riesgo [S] | Consecuencia | Marca | Pregunta |
|---|---|---|---|---|
| RI-1 | Error al leer, dictar o anotar la placa (letras parecidas, ruido en la radio) | Se consulta otro vehículo: se deja pasar uno con requisitoria o se detiene uno sin ella | NO VERIFICADO | P-12 |
| RI-2 | **Decisión por apariencia**: la persona "se parece" a la foto o a la descripción | Falsos positivos: se detiene a una persona equivocada. Sesgos (edad, iluminación, foto antigua) | NO VERIFICADO | P-12, P-13 |
| RI-3 | Falta de trazabilidad: no queda registrado quién consultó, por qué ni qué se respondió | No se puede auditar, se puede usar mal (consultas sin motivo legítimo) y no se puede reconstruir un caso | NO VERIFICADO | P-14 |
| RI-4 | Consulta sin motivo declarado | Igual que RI-3. Además va contra la finalidad del tratamiento (Ley N.º 29733) | NO VERIFICADO | P-14 |
| RI-5 | Una falla de la fuente o del canal se lee como "no tiene" | Se deja ir a alguien con requisitoria porque "no salió nada" | NO VERIFICADO | P-11 |
| RI-6 | Información desactualizada (requisitoria levantada que sigue figurando, o una nueva que todavía no figura) | Detención indebida o requisitoria pasada por alto | NO VERIFICADO | P-06 |
| RI-7 | Dependencia de la disponibilidad de la central o del operador | Esperas largas o consultas que se abandonan | NO VERIFICADO | P-09, P-11 |
| RI-8 | Datos personales por canales no seguros (radio abierta, mensajería personal, fotos en teléfonos personales) | Fuga de datos sensibles. Fotos de ciudadanos guardadas sin control | NO VERIFICADO | P-15 |

## 6. Fuentes y restricciones de acceso (vista del proceso)

La matriz de integración con responsables, campos, autorización y dependencias es la **brecha B5, a cargo del ARCH** (PA #6). Aquí solo se anota lo que importa para el proceso.

| Tipo de fuente | Para qué se usa en el proceso | Quién la administra | Acceso actual | Restricción supuesta [S] | En el prototipo |
|---|---|---|---|---|---|
| Requisitorias de vehículos | V4 | ❓ P-04 | ❓ P-05 | Acceso solo por la red institucional o por intermediario | Simulador (HU-08, ADR-0006) |
| Requisitorias de personas | R4 | ❓ P-04 | ❓ P-05 | Igual | Simulador y galería sintética (HU-05, HU-08) |
| Fotos de referencia de las personas con requisitoria | R5 | ❓ PA #40 | ❓ PA #40 | Calidad y antigüedad variables; base legal del uso biométrico | Galería del demo con consentimiento (ADR-0004); no sirve para calibrar en producción |
| Registro vehicular (marca, modelo, color, estado) | V6, segunda verificación | ❓ P-07 | ❓ P-07 | Convenio; sin datos del propietario para campo (supuesto de HU-10) | Simulador SUNARP, sin desarrollo (HU-10) |
| Papeletas | Contexto del vehículo | ❓ PA #35 | ❓ PA #35 | Cobertura solo de Lima en el supuesto | Simulador SAT Lima, sin desarrollo (HU-10) |

Restricción de todo el MVP: **ningún dato real**, solo simuladores y datos sintéticos [F: `AGENTS.md` regla 8; PRD › No incluye; PA #17].

## 7. Brechas

| # | Brecha [S] | Tipo | Viene de |
|---|---|---|---|
| BR-1 | No hay un canal directo desde el celular para consultar una placa | Tecnológica | V2, RI-7 |
| BR-2 | La placa se transcribe a mano (dictado o tecleo) | Tecnológica / proceso | RI-1 |
| BR-3 | No hay verificación facial asistida: la persona se compara a simple vista | Tecnológica | R5, RI-2 |
| BR-4 | No hay control de calidad de la imagen con la que se compara | Tecnológica | RI-2 |
| BR-5 | No hay una revisión humana formal de una posible coincidencia antes de actuar | Proceso | RI-2 |
| BR-6 | No hay registro uniforme de la consulta (usuario, hora, motivo, resultado) | Proceso / tecnológica | RI-3, RI-4 |
| BR-7 | No se distingue "sin coincidencia" de "no se pudo consultar" | Proceso / tecnológica | RI-5 |
| BR-8 | Las fuentes no están expuestas como servicios autorizados para una app | Institucional / tecnológica | Sección 6, PA #6 |
| BR-9 | No hay fotos de referencia aptas ni una calibración para la comparación facial | Institucional / datos | PA #40, PA #41 |
| BR-10 | Los datos personales no tienen controles de retención ni de canal | Proceso / legal | RI-8, PA #16 |
| BR-11 | El aviso a la central después de un resultado positivo es por voz y no queda vinculado a la consulta | Proceso | P-08 |
| BR-12 | La operación sin señal no está resuelta | Tecnológica | PA #11 |

## 8. Cómo el prototipo cubre cada brecha

"Cubre" quiere decir que **lo demuestra con datos sintéticos**. El efecto en el proceso real depende de que se resuelvan los puntos abiertos que se indican.

| Brecha | Cómo la cubre el prototipo | HU y escenarios | Límite o lo que depende del MININTER |
|---|---|---|---|
| BR-1 | Consulta de placa desde la app contra la fuente o el simulador, con un resultado claro | [HU-03](HU-03-consultar-placa.md) E1, E5; [HU-01](HU-01-iniciar-sesion.md), [HU-02](HU-02-acceso-por-rol.md) | Fuente simulada (PA #6, #17) |
| BR-2 | Lectura de la placa con la cámara **confirmada por el usuario**; nada de lectura automática ni continua | [HU-04](HU-04-capturar-placa-ocr.md) E1, E2; [HU-03](HU-03-consultar-placa.md) E4 (formato inválido) | Formatos de placa (PA #20); precisión del OCR (PA #4) |
| BR-3 | Verificación facial de **una** persona contra la lista consultada, con los resultados "Posible coincidencia — requiere revisión", "No concluyente — verifique por otros medios" y "Sin coincidencia en la lista consultada" | [HU-05](HU-05-verificar-rostro.md) E1, E3, E4 (E8 a E10 definidos, fuera de la construcción del MVP) | 1:1 o lista (PA #7); umbrales provisionales (PA #4, #40, #41) |
| BR-4 | Si la captura es de mala calidad, se rechaza con el motivo y no se compara | [HU-05](HU-05-verificar-rostro.md) E2 | Calidad mínima (PA #4) |
| BR-5 | Nada pasa automáticamente antes de la revisión humana; el revisor decide con un motivo; la revisión vence a las 24 h | [HU-06](HU-06-revisar-coincidencia.md) E1 a E4 | Quién revisa y en cuánto tiempo (PA #2, opciones A a E; PA #23) |
| BR-6 | Bitácora inalterable con usuario, fecha, hora, motivo obligatorio y resultado | [HU-07](HU-07-bitacora-consultas.md) E1 a E3; motivo en [HU-03](HU-03-consultar-placa.md) E2 y [HU-05](HU-05-verificar-rostro.md) | Quién la consulta y cuánto se conserva (PA #16, #24); catálogo de motivos (PA #21) |
| BR-7 | Un error nunca se muestra como "sin requisitoria" ni como "sin coincidencia" | [HU-03](HU-03-consultar-placa.md) E3; [HU-05](HU-05-verificar-rostro.md) E5; [HU-08](HU-08-simuladores-fuentes.md) E3 | — |
| BR-8 | Servicios con contrato y simuladores que se pueden reemplazar por la fuente real | [HU-08](HU-08-simuladores-fuentes.md) E1, E2 | Convenios y autorizaciones (PA #6); matriz B5 (ARCH) |
| BR-9 | Motor aislado y reemplazable; galería del demo con consentimiento; evaluación biométrica documentada | [HU-05](HU-05-verificar-rostro.md); ADR-0004, ADR-0019; brecha B3 del PRD | **No se cubre en el MVP**: requiere fotos de referencia y una calibración en el ambiente del MININTER (PA #40, #41) |
| BR-10 | La captura facial se borra tras la comparación o la revisión (máximo 24 h); la bitácora no guarda la imagen | [HU-05](HU-05-verificar-rostro.md), [HU-07](HU-07-bitacora-consultas.md) E3; ADR-0008 | Plazos de conservación (PA #16); aviso a la persona fotografiada (PA #25) |
| BR-11 | Vista previa del aviso al 105, vinculado a la consulta y registrado, nunca automático ni real | [HU-09](HU-09-aviso-simulado-105.md) E1 a E8 | Aceptación y redacción (PA #32, #34) |
| BR-2 / RI-6 (apoyo) | Datos del vehículo y papeletas a pedido para comparar con el vehículo; la app nunca concluye "placa clonada" | [HU-10](HU-10-consultas-complementarias-placa.md) E1 a E7 (definida, fuera de la construcción del MVP) | PA #35, #36 |
| BR-12 | **No se cubre** | — | PA #11 |

### Conflictos que hay que vigilar (documentados, no resueltos)

- **CD-1.** Si hoy el efectivo decide en el momento (pasos R5 y R6), la revisión por otro usuario (ADR-0003, PA #2 opción A) **agrega espera** respecto del proceso actual. La propuesta E del PA #2 nace de esa tensión. Para decidir hace falta P-08 y el tiempo de la sección 4.
- **CD-2.** Si hoy la consulta de personas se hace **por documento**, la verificación facial no lo reemplaza: lo complementa cuando no hay documento o hay dudas. El PRD no dice en qué casos se usa cada uno (PA #7). Hace falta P-02.

## 9. Preguntas para el MININTER (PRD PA #1 a) a o))

Desde el 2026-12-01 estas preguntas están en el PRD como PA #1 a) a o), en el mismo orden (P-01 = a), P-02 = b), … P-15 = o)). **La fuente vigente es el PRD**; esta tabla se mantiene como referencia de los códigos P-xx que usa este documento.

| # | Pregunta exacta |
|---|---|
| P-01 | ¿Qué unidades y qué tipo de personal verifican hoy requisitorias en la calle (patrullaje, control de carreteras, operativos, otros)? |
| P-02 | ¿Cómo se verifica hoy a una persona: con su documento de identidad, con el nombre que declara o con una foto? ¿Qué se hace si no tiene documento? |
| P-03 | ¿Por qué canal pide hoy el efectivo la consulta (radio a una central, teléfono, mensajería, un sistema que él mismo usa, un terminal en el patrullero)? ¿Hay más de un canal según la unidad? |
| P-04 | ¿Qué sistemas guardan hoy las requisitorias de vehículos y de personas, y qué área los administra? |
| P-05 | ¿Quién puede consultarlos y desde dónde (red institucional, VPN, terminal)? ¿Qué autorización hace falta para que lo consulte otra aplicación? |
| P-06 | ¿Quién registra y quién da de baja una requisitoria, y cuánto tarda en reflejarse en el sistema de consulta? |
| P-07 | ¿Qué datos del vehículo y de la persona recibe hoy el efectivo en la respuesta, y cuáles no debería recibir? (relacionado con el PA #15) |
| P-08 | Ante un resultado positivo, ¿qué protocolo se sigue hoy, quién decide y a quién se avisa (central, 105, supervisor)? |
| P-09 | ¿Cuánto tarda hoy, de punta a punta, una consulta de placa y una de persona? ¿Existe alguna medición? |
| P-10 | ¿Cuántas consultas de placa y de persona se hacen por día o por turno, de forma aproximada? |
| P-11 | ¿Con qué frecuencia no se puede completar una consulta (canal saturado, sistema caído, sin señal), y qué hace el efectivo en ese caso? |
| P-12 | ¿Hay casos conocidos de errores (placa mal transcrita, persona retenida por error, requisitoria ya levantada)? ¿Se registran? |
| P-13 | ¿Qué foto de referencia o descripción recibe hoy el efectivo para comparar a una persona? (amplía el PA #40) |
| P-14 | ¿Queda hoy registrado quién pidió cada consulta, por qué motivo, cuándo y con qué respuesta? ¿Quién lo revisa? |
| P-15 | ¿Se usan hoy teléfonos personales o mensajería para enviar placas, fotos o datos de personas? ¿Existe una norma interna al respecto? |

**Decidido (PM, 2026-12-01):** reemplazan al PA #1 en el PRD como sus subpuntos a) a o) (`c07c68d`).

## 10. Fuera de alcance (se mantiene)

- Identificación masiva, vigilancia indiscriminada, video continuo y lectura automática de placas [F: PRD › No incluye; `AGENTS.md` regla 6].
- Integración con fuentes reales y uso de datos reales [F: PRD; PA #17].
- Rediseñar el proceso institucional (protocolos de intervención, organización de la central): este documento describe el proceso y propone cómo lo apoya el prototipo, no lo redefine.

## 11. Próximo paso

1. ~~Aprobación humana de esta propuesta (vía PM)~~ (hecho, 2026-12-01).
2. Validar las hipótesis de las secciones 2, 3 y 5 con el área usuaria (PA #1 a) a o)). Con las respuestas, se quitan las marcas [S] y se ajustan las brechas y su cobertura.
3. Coordinar con el ARCH para que la sección 6 y la matriz B5 usen los mismos tipos de fuente.
