# UX — Prototipo navegable Movil Buscador

Rol: UX. Fuente: `docs/hus/` (HU-01 a HU-08, aprobadas el 2026-11-18) y `PRD.md`. Fecha: 2026-11-18.
Estado: **aprobado por el usuario (vía BA) el 2026-11-18**: elementos no solicitados aprobados, inventario actualizado con HU-03 E5 y HU-05 E5, pendientes de UX convertidos en PA 25 a PA 28. Pendiente: validación con el área usuaria. Alineado con los ADR de ARCH (`docs/arch/`): ADR-0003 (roles), ADR-0008 (vencimiento, PA 23), ADR-0010 (Android, PA 12) y ADR-0011 (motivo PA 21 y formato de placa PA 20). No se generó nada en herramientas externas (PA 14 abierto).

## Proyecto / herramienta

- Herramienta de entrega: wireframes en texto estructurado (este directorio) + **prototipo navegable local** en [`prototipo/`](prototipo/README.md) (HTML sin dependencias ni servicios externos, 2026-11-19). Decisión del humano (2026-11-19): **no se usa bolt.new**; `bolt-prompt.md` queda solo como referencia.
- Canal/formato: **app móvil Android, vertical (teléfono)**. Android es la plataforma de referencia según ADR-0010 (provisional hasta el PA 12). El prototipo es web con marco de teléfono Android.
- Idioma de la interfaz: español (Perú).
- Roles (ADR-0003): **agente** (el "usuario en campo" de las HUs), **revisor** y **supervisor** (el "responsable del servicio" de HU-02/HU-07, que consulta la bitácora). Un agente nunca revisa su propia consulta.

## Contenido

| Archivo | Qué contiene |
|---|---|
| [wireframes/HU-01-iniciar-sesion.md](wireframes/HU-01-iniciar-sesion.md) | Login, credenciales inválidas, sesión vencida |
| [wireframes/HU-02-acceso-por-rol.md](wireframes/HU-02-acceso-por-rol.md) | Inicio por rol, acceso no autorizado |
| [wireframes/HU-03-consultar-placa.md](wireframes/HU-03-consultar-placa.md) | Formulario de placa, validaciones, resultados, fuente caída |
| [wireframes/HU-04-capturar-placa-ocr.md](wireframes/HU-04-capturar-placa-ocr.md) | Cámara de placa, confirmación, lectura fallida, sin permiso |
| [wireframes/HU-05-verificar-rostro.md](wireframes/HU-05-verificar-rostro.md) | Motivo, captura de rostro, calidad rechazada, tres resultados |
| [wireframes/HU-06-revisar-coincidencia.md](wireframes/HU-06-revisar-coincidencia.md) | Cola del revisor, comparación lado a lado, decisión, vista del agente |
| [wireframes/HU-07-bitacora-consultas.md](wireframes/HU-07-bitacora-consultas.md) | Bitácora de solo lectura y detalle de registro |
| [wireframes/HU-08-simuladores-fuentes.md](wireframes/HU-08-simuladores-fuentes.md) | Sin pantallas propias; dónde se ven sus errores; panel de demo |
| [wireframes/HU-05-variante-varias-personas.md](wireframes/HU-05-variante-varias-personas.md) | HU-05 E8 a E10: foto con varias personas, se elige un rostro (aprobado 2026-11-20). **Fuera de la construcción del MVP desde el 24-nov**: no está en la app ni en el prototipo; queda como referencia |
| [wireframes/HU-09-aviso-simulado-105.md](wireframes/HU-09-aviso-simulado-105.md) | HU-09: aviso simulado al 105, solo en el celular (aprobado 2026-11-20; alineado con CONTRATO-HU-09 v1, 2026-12-02) |
| [wireframes/HU-10-consultas-complementarias-placa.md](wireframes/HU-10-consultas-complementarias-placa.md) | HU-10: datos del vehículo (SUNARP) y papeletas (SAT Lima), simulados, a pedido (aprobado 2026-11-20; sin desarrollo) |
| [wireframes/HU-11-revisor-web-alarmas.md](wireframes/HU-11-revisor-web-alarmas.md) | HU-11: página web del revisor con alarmas. **Postergado por el humano (2026-12-16)**: sin desarrollo hasta nueva orden |
| [wireframes/HU-12-avisos-en-la-app.md](wireframes/HU-12-avisos-en-la-app.md) | HU-12: avisos en la app para el revisor y el agente (2026-12-16, propuesta; corte 23-dic; no está en el prototipo) |
| [wireframes/HU-13-foto-referencia-agente.md](wireframes/HU-13-foto-referencia-agente.md) | HU-13: foto de referencia para el agente en VER-02 confirmada (2026-12-17, textos fijados; corte 23-dic; no está en el prototipo) |
| [prototipo/index.html](prototipo/index.html) | Prototipo navegable local, HU-01 a HU-10, tres roles ([notas de entrega](prototipo/README.md)) |
| [prototipo/GUION-VALIDACION.md](prototipo/GUION-VALIDACION.md) | Guion de recorrido de 15 min para la validación del 1-dic-2026 |
| [bolt-prompt.md](bolt-prompt.md) | Solo referencia: no se usa bolt.new (decisión del humano, 2026-11-19) |

## Mapa de flujos

```mermaid
flowchart TD
  AUTH01[AUTH-01 Login] -->|credenciales ok| ROL{Rol}
  AUTH01 -->|error| AUTH02[AUTH-02 Usuario o clave incorrectos]
  AUTH02 --> AUTH01
  AUTH02 -->|5 intentos seguidos · PA 19| AUTH04[AUTH-04 Cuenta bloqueada temporalmente]
  AUTH04 -->|pasado el bloqueo| AUTH01
  INACT((inactividad PA 18)) --> AUTH03[AUTH-03 Sesión cerrada]
  ROL -->|Agente| HOME01[HOME-01 Inicio agente]
  ROL -->|Revisor PA 2| REV01[REV-01 Pendientes de revisión]
  ROL -->|Supervisor| BIT01[BIT-01 Bitácora]
  HOME01 -.enlace directo a función ajena.-> ERR01[ERR-01 Acceso no autorizado]

  HOME01 --> PLA01[PLA-01 Consultar placa: placa + motivo]
  PLA01 -->|sin motivo| PLA02[PLA-02 Falta motivo]
  PLA01 -->|formato inválido| PLA03[PLA-03 Formato no válido]
  PLA01 -->|Leer con cámara| OCR01[OCR-01 Visor de cámara]
  OCR01 -->|lectura ok| OCR02[OCR-02 Confirmar o corregir] -->|Usar esta placa| PLA01
  OCR01 -->|no se lee| OCR03[OCR-03 Reintentar o manual]
  OCR01 -->|sin permiso| OCR04[OCR-04 Cómo dar permiso]
  PLA01 -->|Consultar| PLA04[PLA-04 Consultando]
  PLA04 --> PLA05[PLA-05 Tiene requisitoria]
  PLA04 --> PLA06[PLA-06 Sin requisitoria registrada]
  PLA04 --> PLA07[PLA-07 No se pudo completar]
  PLA04 --> PLA08[PLA-08 Placa no registrada] -->|Volver con la placa cargada| PLA01

  HOME01 --> ROS01[ROS-01 Motivo de la verificación]
  ROS01 --> ROS02[ROS-02 Captura de rostro]
  ROS02 -->|mala calidad o más de una persona| ROS03[ROS-03 Captura rechazada + motivo] --> ROS02
  ROS02 -->|calidad ok| ROS04[ROS-04 Comparando]
  ROS04 --> ROS05[ROS-05 Posible coincidencia — requiere revisión]
  ROS04 --> ROS06[ROS-06 No concluyente]
  ROS04 --> ROS07[ROS-07 Sin coincidencia en la lista consultada]
  ROS04 --> ROS08[ROS-08 No se pudo completar]
  ROS01 -->|sin permiso de cámara| ROS09[ROS-09 Sin permiso de cámara]
  ROS05 -->|PA 2 variante A| VER01[VER-01 Mis verificaciones]
  ROS05 -->|PA 2 variante B| REV02
  HOME01 --> VER01 --> VER02[VER-02 Estado / resultado de revisión]

  PLA05 -->|Avisar al 105 simulado| AVI00[AVI-00 Permiso de ubicación, la primera vez]
  VER02 -->|decisión Confirmar · Avisar al 105 simulado| AVI00
  AVI00 --> AVI01[AVI-01 Vista previa del aviso: placa sola o todos los candidatos]
  AVI01 -->|Cancelar, ✕ o Atrás: vuelve al resultado, nada registrado| PLA05 & VER02
  AVI01 -->|Registrar aviso simulado| AVI02[AVI-02 Aviso simulado registrado]
  AVI01 -->|falla| AVI03[AVI-03 No se pudo registrar] -->|Reintentar| AVI01

  REV01 --> REV02[REV-02 Captura vs referencia + decisión]
  REV02 -->|sin motivo| REV03[REV-03 Falta motivo de la decisión]
  REV02 -->|guardar| REV04[REV-04 Decisión registrada] --> REV01
  BIT01 --> BIT02[BIT-02 Detalle de registro]
  VENC((24 h sin revisión · PA 23)) -.-> VER02
  VENC -.->|CAPTURA_ELIMINADA / revisión vencida| BIT01
```

## Inventario de pantallas y escenarios cubiertos

| ID | Pantalla / estado | HU · Escenario Gherkin |
|---|---|---|
| AUTH-01 | Login | HU-01 · E1 Usuario autorizado inicia sesión |
| AUTH-02 | Usuario o clave incorrectos | HU-01 · E2 Credenciales incorrectas |
| AUTH-03 | Sesión cerrada por inactividad | HU-01 · E3 La sesión vence por inactividad |
| AUTH-04 | Cuenta bloqueada temporalmente | HU-01 · E4 Demasiados intentos fallidos (provisional ADR-0011, PA 19) |
| HOME-01 | Inicio agente | HU-02 · E1 El usuario en campo ve solo sus funciones |
| ERR-01 | Acceso no autorizado | HU-02 · E2 Intento de usar una función de otro rol |
| PLA-01 | Formulario placa + motivo | HU-03 · E1 (When); E6 Guion automático al escribir |
| PLA-02 | Falta motivo | HU-03 · E2 El usuario no indica el motivo |
| PLA-03 | Formato no válido | HU-03 · E4 La placa no tiene un formato válido |
| PLA-04 | Consultando | Transición (sin escenario propio) |
| PLA-05 | Placa con requisitoria | HU-03 · E1 (Then) |
| PLA-06 | Sin requisitoria registrada | HU-03 · E5 La placa no tiene requisitoria en la fuente consultada |
| PLA-07 | No se pudo completar la consulta | HU-03 · E3 Fuente no disponible; HU-08 · E3 |
| PLA-08 | Placa no registrada en la fuente consultada | CONTRATO-HU-03 decisión 3 (aprobada el 2026-11-19): `placa_no_registrada`, ni negativo ni error (regla 7) |
| OCR-01 | Visor de cámara de placa | HU-04 · E1 (When) |
| OCR-02 | Confirmar o corregir lectura | HU-04 · E1 (Then) |
| OCR-03 | Lectura fallida | HU-04 · E2 La placa no se puede leer |
| OCR-04 | Sin permiso de cámara | HU-04 · E3 El usuario negó el permiso |
| ROS-01 | Motivo de la verificación | HU-05 · E1 (Dado: indicó el motivo); regla transversal de motivo |
| ROS-02 | Captura de rostro | HU-05 · E1 (When) |
| ROS-03 | Captura rechazada con motivo | HU-05 · E2 No pasa el control de calidad |
| ROS-04 | Comparando | Transición |
| ROS-05 | Posible coincidencia — requiere revisión | HU-05 · E1 (Then); HU-06 · E3 (estado Pendiente) |
| ROS-06 | No concluyente | HU-05 · E3 Banda intermedia |
| ROS-07 | Sin coincidencia en la lista consultada | HU-05 · E4 |
| ROS-08 | No se pudo completar la verificación | HU-05 · E5 El servicio de comparación no responde; HU-08 · E3 |
| ROS-09 | Sin permiso de cámara | HU-05 · E6 Permiso negado; E7 Permiso retirado antes de capturar (agregada el 2026-11-19; PA 29 y PA 30) |
| VER-01 | Mis verificaciones | HU-06 · E1 ("el usuario en campo ve el resultado") y E3 ("ve el estado Pendiente"); HU-06 · E4 Nadie revisa la coincidencia en 24 horas (provisional ADR-0008, PA 23) |
| VER-02 | Detalle de mi verificación | HU-06 · E1 / E3 / E4 (vencida, PA 23); HU-13 · E1, E2, E4 y E7 (foto de referencia tras confirmar) |
| REV-01 | Pendientes de revisión | HU-06 · E1 (Dado) y E3 (sin alertas); HU-06 · E4 (la vencida sale de la cola y no aparece en REV-01, PA 23) |
| REV-02 | Comparación lado a lado + decisión | HU-06 · E1 |
| REV-03 | Falta motivo de la decisión | HU-06 · E2 |
| REV-04 | Decisión registrada | HU-06 · E1 (Then) |
| BIT-01 | Bitácora | HU-07 · E1; HU-07 · E2 (sin controles de edición); HU-06 · E4 (eventos "Revisión vencida" y "Captura eliminada") |
| BIT-02 | Detalle de registro | HU-07 · E3 Datos sensibles (ID de captura + score, sin imagen) |
| ROS-10 | Elija un rostro (foto con varias personas) | HU-05 · E8 a E10 (PA 33). **Solo en el wireframe de la variante**: fuera de la construcción del MVP desde el 24-nov; no está en la app ni en el prototipo. Hoy, con más de una persona, la captura se rechaza en ROS-03 ("Hay más de una persona en la foto") |
| AVI-00 | Permiso de ubicación (diálogo del sistema) | HU-09 · E1 a E3, la primera vez que se pulsa el aviso |
| AVI-01 | Vista previa del aviso simulado al 105 (con o sin ubicación) | HU-09 · E1, E2, E3 y E5 (Cancelar no registra). CONTRATO-HU-09 v1: placa → solo la placa, sin código de requisitoria (P1); rostro → todos los candidatos de la consulta en su orden (hasta 3), cada uno con código y persona sintéticos, bajo "Posible coincidencia — requiere revisión" (P2 = A) |
| AVI-02 | Aviso simulado registrado | HU-09 · E1 a E3; E6 (un aviso por consulta) |
| AVI-03 | No se pudo registrar el aviso | Regla 7 (error ≠ resultado) |
| COM-01 | Consultando SUNARP o SAT Lima (simulado) | HU-10 · transición |
| COM-02 | Datos del vehículo para comparar; marcado; no registrada en SUNARP | HU-10 · E1, E5 y E7 (aprobado 2026-11-20) |
| COM-03 | Confirmar "No coincide con lo registrado" | HU-10 · E5 (aprobado 2026-11-20) |
| COM-04 | Papeletas (SAT Lima, simulado); sin papeletas en SAT Lima | HU-10 · E2 y E3 |
| COM-05 | No se pudo completar la consulta complementaria | HU-10 · E4 (regla 7) |
| WEB-01 a WEB-04 | **Postergada.** Web del revisor: ingreso, pendientes con número y avisos, comparación con decisión, decisión registrada | HU-11 · E1, E2, E4, E5 y E6 |
| WEB-05 | **Postergada.** ¿Sigue ahí? | HU-11 · E8 |
| WEB-06 | **Postergada.** Rol sin acceso a la web; caso de su propia consulta abierto por otra vía | HU-11 · E7 y E6 |
| ALA-01 / ALA-02 | App del agente: su verificación se cerró / no se está actualizando | HU-12 · E2 y E3 |
| ALA-03 / ALA-04 | App del revisor: entró un caso / no se está actualizando; número de pendientes en el inicio y en REV-01 | HU-12 · E1, E3, E5 y E6 |
| DEMO | Panel de demo (solo prototipo) | HU-08 · E1–E3 (simular respuestas); alterna variantes de PA |

## Cómo se aplican las reglas de negocio clave

| Regla | Dónde se ve en el diseño |
|---|---|
| 1. Nunca "identificado" | Solo existen tres textos de resultado facial: ROS-05, ROS-06, ROS-07. La palabra "identificado" no aparece en ninguna pantalla, ni siquiera tras la revisión (VER-02 dice "Posible coincidencia confirmada por el revisor. Verifique la identidad con el DNI antes de actuar."). ROS-05 agrega "Esto no es una identificación". |
| 2. Motivo obligatorio antes de consultar | Placa: el motivo está en el mismo formulario y "Consultar" no envía sin él (PLA-02). Rostro: el motivo es el paso 1; la cámara no se abre sin él (ROS-01). |
| 3. Mala calidad se rechaza con motivo visible | ROS-03 muestra el motivo concreto y dice "La captura no se envió a comparar". El único botón es "Repetir captura". |
| 4. Nada automático antes de la revisión | HU-12 (propuesta) agrega avisos que solo informan que hay trabajo pendiente o que un caso se cerró. Fuera de eso: ROS-05 y REV-01 no tienen alertas, sonidos, notificaciones push ni botones de acción operativa. El estado visible es "Pendiente de revisión". |
| 5. Sin identificación masiva ni lectura continua | OCR-01 y ROS-02 capturan **una** imagen solo al tocar "Capturar". No hay video continuo, ni lectura automática, ni carga desde galería, ni lote. Con más de una persona en la foto la captura se rechaza en ROS-03 y no se compara (la variante de elegir un rostro, HU-05 E8 a E10, quedó fuera de la construcción del MVP el 24-nov). |

## Decisiones de diseño aplicadas

- **Canal**: app móvil vertical. El PRD dice "dispositivo móvil"; la plataforma (PA 12) no cambia el flujo.
- **Motivo en placa vs. rostro**: en placa va en el mismo formulario, porque HU-03 E2 parte de "ingresó una placa" e intenta consultar sin motivo. En rostro va como paso previo, porque HU-05 E1 dice que el motivo se indicó antes de capturar, y así no se toma una foto de una persona sin motivo registrado.
- **Colores de resultado** (no hay regla de negocio sobre color):
  - Rojo solo para "Placa con requisitoria" (PLA-05).
  - Ámbar para "Posible coincidencia — requiere revisión" y "Pendiente de revisión".
  - Gris o azul neutro para "No concluyente", "Sin coincidencia en la lista consultada", "Sin requisitoria registrada" y los errores.
  - **No se usa verde** en ningún resultado, para que nada se lea como "persona/vehículo limpio".
- **Errores nunca parecen resultados**: PLA-07 y ROS-08 usan otro ícono y otro color, y siempre ofrecen "Reintentar".
- **Lectura OCR siempre confirmada**: OCR-02 devuelve la placa al formulario PLA-01. La consulta solo sale cuando el usuario toca "Consultar" con el motivo puesto.
- **Cámara de rostro**: por defecto usa la trasera, porque el usuario fotografía a otra persona. No se agrega botón para cambiar de cámara (la HU no lo pide).
- **Score**: no se muestra al agente (supuesto de HU-05). Al revisor no se le muestra hasta que se decida el PA 26.
- **Marcas de Punto Abierto en pantalla**: toda zona que depende de un PA lleva una etiqueta ámbar punteada "PA nn — pendiente". En el prototipo se pueden ocultar desde el panel de demo para la sesión de validación.
- **Variantes de PA en el prototipo**: el panel de demo alterna las variantes de PA 2, 7 y 15 sin asumir ninguna. El PA 21 ya tiene un diseño provisional único (ADR-0011). El área usuaria puede verlas y elegir durante la validación.

## Puntos abiertos que impactan el diseño

| PA | Pregunta | Dónde impacta | Cómo se diseñó sin asumirlo |
|---|---|---|---|
| **PA 2** | ¿Quién revisa: el mismo agente, un supervisor o una central? | ROS-05, VER-01, REV-01..04, HOME por rol | **Variante A (rol separado)**: ROS-05 → "Ver en Mis verificaciones"; el revisor tiene su propio inicio REV-01. **Variante B (fusión HU-05 + HU-06)**: ROS-05 muestra "Revisar ahora", que abre REV-02 con el mismo usuario. **Choca con ADR-0003** (quien consulta nunca aprueba su propia coincidencia): se mantiene solo para la validación, marcada "requiere reabrir ADR-0003". Por defecto, el prototipo usa la variante A. REV-02 es igual en ambas. El PRD ahora lista también las opciones **C** (autorrevisión en modo operativo con ratificación posterior) y **D** (central en tiempo real): **no se diseñan hasta que el MININTER decida**. |
| **PA 7** | ¿1:1 o lista acotada? | ROS-01, ROS-05, ROS-07, REV-02 | **Lista** (variante por defecto del prototipo, porque así están escritos los textos de HU-05): ROS-01 solo pide el motivo, REV-02 muestra un selector de candidatos. **1:1**: ROS-01 agrega el campo "Identidad declarada" (tipo de dato por definir) y REV-02 muestra una sola referencia. Los textos de ROS-05/07 quizá deban cambiar en 1:1 ("lista consultada"); se marca. |
| **PA 15** | ¿Qué datos muestra el resultado? | PLA-05, PLA-06, REV-02 (datos de la persona de referencia), ROS-05 | Se reserva un bloque "Datos adicionales" con marca PA 15 y **sin campos inventados**. Variantes: "Solo estado" / "Estado + bloque de datos (campos por definir)". |
| **PA 21** | ¿Motivo libre o lista cerrada? | PLA-01, ROS-01 (mismo componente) | Provisional según ADR-0011: **catálogo cerrado configurable más "Otro"**; "Otro" exige un texto de 10 caracteres o más. En el prototipo, las opciones se muestran como "Opción 1/2/3 (por definir)": el catálogo inicial que propone ARCH **no se muestra como decidido**. |
| PA 12 | Dispositivos | Marco del prototipo, OCR-04 | Provisional según ADR-0010: Android de referencia. Marco de teléfono Android y rutas de permisos de Android. |
| PA 18 | Tiempo de inactividad | AUTH-03 | Se diseña el estado de cierre. No se agrega aviso de cuenta regresiva. |
| PA 19 | Intentos antes de bloquear | AUTH-02, AUTH-04 | Provisional según ADR-0011 y HU-01 E4 (aprobado): 5 intentos seguidos → bloqueo de 15 min. AUTH-04 muestra cuándo se puede volver a intentar, no indica si la clave era correcta y lleva la marca PA 19. AUTH-02 no muestra intentos restantes. |
| PA 20 | Formatos de placa | PLA-03 | Validación provisional (ADR-0011, no verificada contra la normativa): 3 caracteres alfanuméricos + guion + 3 dígitos (ej. `ABC-123`). **El error muestra el formato esperado.** Se marca PA 20. |
| PA 22 | Máximo de candidatos | REV-02 | Selector de candidatos con N variable. El prototipo usa 3 (sugerencia de la skill, sin confirmar) y se marca. |
| PA 23 | ¿Qué pasa si nadie revisa? | REV-01, VER-01, VER-02, BIT-01/02 | Provisional según ADR-0008: a las 24 h sin revisión, la revisión pasa a "Vencida". El agente ve "No concluyente — verifique por otros medios" (VER-01/02). La vencida sale de la cola del revisor y no aparece en REV-01 (HU-06 E4; la captura ya se borró). El supervisor la ve en la bitácora como "Revisión vencida" y "Captura eliminada" (BIT-01/02). Todo lleva la marca PA 23. Sin estado "Escalada". |
| PA 24 | ¿Quién ve la bitácora, desde dónde, con qué filtros? | BIT-01/02 | Pantalla móvil del rol supervisor (ADR-0003). La app no muestra la marca (CONTRATO-HU-07 v8, 2026-12-15). En el prototipo solo se ve al activar las marcas de PA, apagadas por defecto. La pregunta sigue abierta. |
| PA 25 | ¿Se avisa a la persona fotografiada antes de capturar su rostro? ¿Cómo? | ROS-02 | Ni la app ni el prototipo muestran un aviso (desde el 2-dic se quitó del prototipo el bloque reservado, para que refleje la app). Sigue como pregunta al MININTER. **No se diseñó el contenido del aviso ni un paso de consentimiento.** |
| PA 26 | ¿El revisor ve el score? | REV-02 | Bloque punteado "Score — por definir" con marca PA 26. No se muestra el valor. |
| PA 27 | ¿El agente ve el motivo del revisor? | VER-02 | Bloque punteado "Motivo del revisor — por definir" con marca PA 27. Solo se ve la decisión y la fecha. |
| PA 28 | Redacción de una coincidencia confirmada | VER-02 | Se muestra provisionalmente "Posible coincidencia confirmada por el revisor. Verifique la identidad con el DNI antes de actuar." (HU-13, 2026-12-17; validar con el área legal). El prototipo todavía muestra el texto anterior, "Revisión: coincidencia confirmada por el revisor". |

## Elementos no solicitados por las HUs (aprobados por el usuario el 2026-11-18)

1. **"Mis verificaciones" (VER-01/02) en el inicio del agente**: HU-06 exige que el agente vea el estado y el resultado de la revisión, pero no dice dónde.
2. **Botón "Cerrar sesión"**: HU-01 habla de que la sesión "se cierre cuando corresponda", pero ningún escenario cubre el cierre manual.
3. **Franja persistente "DATOS SINTÉTICOS — PROTOTIPO"**: viene del enfoque MVP y del supuesto de HU-07 ("registros marcados como sintéticos"). No es un requisito de pantalla.
4. **Pantalla PLA-06 "Sin requisitoria registrada en la fuente consultada"**: ahora la cubre HU-03 E5, con la misma redacción.
5. **ROS-08 (error en la verificación facial)**: ahora la cubre HU-05 E5.
6. **Subtítulo de ROS-05** "Esto no es una identificación. Un revisor debe validar la coincidencia." y **subtítulo de ROS-07** "La comparación se hizo solo contra la lista disponible.": refuerzan la regla 1; son texto agregado.
7. **Panel de demo**: herramienta del prototipo para simular respuestas de los simuladores y alternar variantes de PA. No es parte del producto.
8. **Placas sintéticas adicionales** (`DEF-456` sin requisitoria, `GHI-789` fuente caída): solo `ABC-123` viene de la HU.

## Pendientes de negocio detectados por UX

Quedaron registrados en el PRD como PA 25 (aviso a la persona fotografiada), PA 26 (score al revisor), PA 27 (motivo del revisor visible) y PA 28 (redacción de coincidencia confirmada). Ver la tabla de Puntos Abiertos de arriba y las marcas en REV-02 y VER-02 (el PA 25 ya no tiene marca en ROS-02: ver su fila).

## Fuera de alcance respetado

- Identificación masiva: no hay búsqueda en lote, carga desde galería ni comparación de varios rostros a la vez.
- Vigilancia indiscriminada: no hay video continuo, lectura automática de placas ni captura sin motivo.
- Integración con fuentes reales: todo resultado viene de simuladores (panel de demo).
- Pantalla de administración de usuarios (conflicto C1): no se diseñó. Los usuarios y roles sintéticos vienen precargados.
- Acciones automáticas a partir de una coincidencia: ninguna.
- Políticas de seguridad avanzadas (MDM, llaves, directorio): sin UI.

## Checklist de calidad

- [x] Leí las 8 HUs completas, el índice (C1–C4) y los PA del PRD.
- [x] Cada escenario Gherkin tiene una pantalla o estado asociado (tabla de inventario).
- [x] No diseñé pantallas ni campos sin justificación; lo derivado está en "no solicitados".
- [x] No inventé reglas de negocio: motivos, campos de resultado y formatos quedan como "por definir".
- [x] Marqué en pantalla las ambigüedades (PA 2, 7, 15, 21 y demás).
- [x] Documenté las decisiones de interfaz.
- [x] Revisé los artefactos: no se ejecutó ninguna herramienta generadora. Cuando bolt.new genere el prototipo, hay que revisarlo contra la lista "no solicitados" (instrucción incluida en `bolt-prompt.md`).
- [x] Respeté el fuera de alcance.
- [x] Un archivo por HU en `docs/ux/wireframes/`.
- [x] Cada pantalla indica qué escenario cubre.
