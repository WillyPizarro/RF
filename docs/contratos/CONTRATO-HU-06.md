# CONTRATO — HU-06 Revisar una posible coincidencia facial

**Tipo:** Feature
**Versión:** v1.4
**Estado:** v1 aprobada (humano vía PM, 2026-11-25), decisiones 1 a 12 en bloque · **v1.1**: la respuesta P5 agrega `CAPTURA_VISTA` (aprobada) · las etiquetas de la bitácora (§6, CONTRATO-HU-07 v7) quedan aprobadas como PROVISIONALES (humano vía PM, 2026-11-25; las revisa el UX) · **v1.3 aprobada (humano vía PM, 2026-12-16)** (CONTRATO-HU-12 v1) · **v1.4 aprobada (humano vía PM, 2026-12-17)** (CONTRATO-HU-13 v1)
**Origen:** `docs/hus/HU-06-revisar-coincidencia.md` (escenarios 1 a 4). El humano autorizó escribirlo el 2026-11-25 (vía PM), solo el contrato y sin código.
**Bloque:** HU-05 + HU-06. Se construye sobre CONTRATO-HU-05 **v1.4**, en la misma rama `hu-05` (decisión 1), y se prueba en el teléfono en la misma sesión (§9).
**PA #2:** opción A, un revisor separado (ADR-0003, variante A de los wireframes). Un agente nunca revisa su propia consulta.

---

## Paquete de contexto

| Fuente | Por qué entra |
|---|---|
| HU-06, escenarios 1 a 4, supuestos y puntos abiertos | La historia y sus criterios |
| CONTRATO-HU-05 v1.4 | La revisión `pendiente`, las filas de `candidato` (como máximo 3) y la captura cifrada en `captura_pendiente` los crea HU-05. El **vencimiento a las 24 h** también es de HU-05 (decisión 9): HU-06 solo lo muestra |
| CONTRATO-HU-05 P9 y CONTRATO-HU-07 v6 | El score no lo ven ni el agente ni el supervisor, y `score` va siempre en `null` en `GET /v1/bitacora` |
| TECH-DESIGN.md › Criterios › Revisión humana (HU-06) | La cola `pendiente`, las imágenes lado a lado, `MOTIVO_REQUERIDO`, `DECISION_REVISION` y `CAPTURA_ELIMINADA`, el estado "Pendiente de revisión", la vencida, y el 403 sobre la consulta propia |
| TECH-DESIGN.md › Modelo de datos | `revision` (`estado`, `revisor_id`, `decision`, `motivo_decision`, `decidida_en`, `vence_en`), `candidato`, `captura_pendiente` y `consulta.estado` |
| ADR-0003 | Tres roles, un rol por usuario; quien consulta nunca aprueba su propia coincidencia |
| ADR-0008 | La captura se borra al decidir o a las 24 h, y el borrado queda en la bitácora |
| ADR-0005 | La bitácora se escribe antes de responder (*fail-closed*) |
| ADR-0004 §5 | Nada automático antes de la decisión del revisor |
| CONTRATO-HU-02 (matriz de roles) | `GET /v1/revisiones`, `GET /v1/revisiones/{id}` y `POST /v1/revisiones/{id}/decision` solo para el revisor; `GET /v1/consultas/{id}` solo para el agente; "Mis verificaciones" en HOME-01 y "Pendientes de revisión" en el inicio del revisor |
| CONTRATO-HU-08 | La foto de referencia viene de `GET /personas/{id}/fotos/{foto_id}` del simulador |
| Wireframes REV-01 a REV-04, VER-01 y VER-02 (`docs/ux/wireframes/HU-06-revisar-coincidencia.md`) | Textos y comportamiento de las pantallas |

## Interfaz observable

1. **API, revisor:** `GET /v1/revisiones`, `GET /v1/revisiones/{id}`, `GET /v1/revisiones/{id}/captura`, `GET /v1/revisiones/{id}/referencia/{orden}` y `POST /v1/revisiones/{id}/decision`.
2. **API, agente:** `GET /v1/consultas?tipo=rostro` y `GET /v1/consultas/{id}`.
3. **Base de datos:** las tablas `revision`, `captura_pendiente`, `consulta` y `bitacora`.
4. **App:** REV-01 a REV-04 (revisor), VER-01 y VER-02 (agente), "Mis verificaciones" en HOME-01 y el botón de ROS-05.

## Comportamiento

### 1. Cola del revisor

```text
GET /v1/revisiones            (revisor)
GET /v1/revisiones/{id}       (revisor)
```

| Caso | Salida esperada | Origen |
|---|---|---|
| Cola | `200` `{"revisiones":[{"revision_id","consulta_id","creada_en","vence_en","agente":{"nombre"},"motivo":{"codigo","texto"},"candidatos":N}]}`. Solo las de estado `pendiente`, **las más antiguas primero**. Sin score | Gherkin 1 (Dado) · TDD · REV-01 · DECISIÓN PROPUESTA 2 |
| Cola vacía | `200` `{"revisiones":[]}` | REV-01 |
| La vencida no aparece | Una revisión `vencida` (HU-05 §4) no está en la cola, ni en ninguna otra parte de REV-01 | Gherkin 4 · REV-01 |
| La decidida no aparece | Una revisión `decidida` sale de la cola | REV-04 |
| Detalle | `200` `{"revision_id","consulta_id","estado","creada_en","vence_en","agente":{"nombre"},"motivo":{…},"candidatos":[{"orden":1},…]}`. **Sin score** ni datos de la persona de referencia | Gherkin 1 · REV-02 · DECISIONES PROPUESTAS 3 y 4 |
| No existe | `404 REVISION_NO_ENCONTRADA` | DECISIÓN PROPUESTA 5 |
| Consulta propia (**v1.3**) | La revisión de una consulta que hizo el mismo usuario **no aparece** en la cola. Su detalle responde `403 SIN_PERMISO` y deja `ACCESO_DENEGADO` con la `consulta_id`, también si ya está decidida o vencida | ADR-0003 · CONTRATO-HU-12 §2 |
| Otro rol | `agente` o `supervisor` → `403 SIN_PERMISO` y `ACCESO_DENEGADO` | CONTRATO-HU-02 (matriz) · ADR-0003 |

### 2. Imágenes lado a lado

```text
GET /v1/revisiones/{id}/captura               (revisor) → image/jpeg
GET /v1/revisiones/{id}/referencia/{orden}    (revisor) → image/jpeg
```

| Caso | Salida esperada | Origen |
|---|---|---|
| Captura | `200 image/jpeg`: la captura **descifrada**, con los mismos bytes que mandó el agente. Cabeceras `Cache-Control: no-store` | Gherkin 1 · ADR-0008 · DECISIÓN PROPUESTA 6 |
| Apertura registrada (**v1.1**) | **Cada** `200` de `GET /v1/revisiones/{id}/captura` deja un evento `CAPTURA_VISTA` **antes** de responder: usuario (el revisor), rol, `ocurrido_en`, `consulta_id` y `captura_id`. Sin la imagen, sin score (`null`) y sin datos de la referencia. Si la bitácora no se puede escribir, `503 SERVICIO_NO_DISPONIBLE` y **no** se entrega la imagen (*fail-closed*). Un `403`, `404` o `410` no lo registra (el `403` deja `ACCESO_DENEGADO`, como siempre) | Respuesta P5 del humano (2026-11-25): trazabilidad del acceso a un dato biométrico sensible (Ley N.º 29733, a validar por Legal) · ADR-0005 §2 · **v1.1** |
| Referencia | `200 image/jpeg` (o `image/png`): la primera foto de la persona del candidato `orden`, traída del simulador. `Cache-Control: no-store` | Gherkin 1 · CONTRATO-HU-08 |
| Orden fuera de rango | `404 CANDIDATO_NO_ENCONTRADO` | DECISIÓN PROPUESTA 5 |
| Revisión no pendiente | Si la revisión ya está `decidida` o `vencida`, `410 CAPTURA_ELIMINADA` en las dos rutas: la captura ya no existe | ADR-0008 · DECISIÓN PROPUESTA 5 |
| Consulta propia (**v1.3**) | `403 SIN_PERMISO` y `ACCESO_DENEGADO` en las dos rutas, antes de mirar el estado. Ningún byte de las fotos y sin `CAPTURA_VISTA` | ADR-0003 · CONTRATO-HU-12 §2 |
| Simulador caído | `503 FUENTE_NO_DISPONIBLE` para la referencia, con `ERROR_FUENTE` (`fuente = "requisitorias-personas"`) | ADR-0014 · CONTRATO-HU-03 |
| Otro rol | `403 SIN_PERMISO` y `ACCESO_DENEGADO` | ADR-0003 |
| Nada en los logs | Ningún log de `api` ni de `proxy` contiene la imagen ni su base64 | ADR-0014 |

### 3. Decidir

```text
POST /v1/revisiones/{id}/decision   (revisor)
{"decision": "confirmar" | "descartar" | "no_concluyente", "motivo": "<texto>"}
```

| Caso | Entrada | Salida esperada | Origen |
|---|---|---|---|
| Decisión válida | Una de las tres y un motivo de al menos 10 caracteres (recortado) | `200` `{"revision_id","decision","decidida_en"}`, y en la misma transacción:<br>• `revision`: `estado = decidida`, `revisor_id`, `decision`, `motivo_decision`, `decidida_en`;<br>• `consulta`: `estado = revisada`;<br>• la fila de `captura_pendiente` se **borra**;<br>• bitácora `DECISION_REVISION` (revisor, rol, fecha y hora, `parametros.decision`, `motivo`, `consulta_id`, `captura_id`), y `CAPTURA_ELIMINADA` con `parametros.causa = "decision"` | Gherkin 1 · TDD · ADR-0008 · ADR-0005 |
| Sin motivo | `motivo` ausente, vacío o con menos de 10 caracteres | `422 MOTIVO_REQUERIDO` "Escriba el motivo de su decisión". **No se guarda nada**, la captura sigue y no hay evento | Gherkin 2 · TDD · REV-03 · DECISIÓN PROPUESTA 7 |
| Sin decisión | `decision` ausente o con otro valor | `422 DECISION_REQUERIDA` "Elija una decisión". No se guarda nada | Gherkin 2 · REV-03 · DECISIÓN PROPUESTA 7 |
| Faltan los dos | — | `422 DECISION_REQUERIDA` (primero la decisión) | DECISIÓN PROPUESTA 7 |
| Ya decidida o vencida | La revisión no está `pendiente` (otro revisor decidió antes, o venció) | `409 REVISION_NO_PENDIENTE`. No cambia nada. Con dos decisiones a la vez, **solo una** gana | DECISIÓN PROPUESTA 8 |
| Su propia consulta | `revisor_id = agente_id` de la consulta. Hoy no puede pasar, porque un usuario tiene un solo rol, pero se comprueba igual | `403 SIN_PERMISO` y `ACCESO_DENEGADO` | ADR-0003 · TDD ("un agente no puede decidir sobre su propia consulta") |
| Otro rol | `agente` o `supervisor` | `403 SIN_PERMISO` y `ACCESO_DENEGADO` | CONTRATO-HU-02 |
| Bitácora caída | Falla la escritura de la bitácora | `503 SERVICIO_NO_DISPONIBLE`. **No** se guarda la decisión y la captura **no** se borra | ADR-0005 §2 |
| Nada automático | Después de decidir, la API no dispara ninguna alerta, notificación ni acción, y no llama a ningún servicio externo | Gherkin 3 · ADR-0004 §5 |

### 4. Lo que ve el agente

```text
GET /v1/consultas?tipo=rostro   (agente) → sus verificaciones que fueron a revisión
GET /v1/consultas/{id}          (agente) → el detalle de una propia
```

| Caso | Salida esperada | Origen |
|---|---|---|
| Lista | `200` `{"consultas":[{"consulta_id","consultado_en","estado","revision":{"estado","decision","decidida_en"} }]}` (**v1.2:** `decidida_en`, ISO 8601 UTC, en `null` mientras la revisión está pendiente o vencida; el detalle `GET /v1/consultas/{id}` tiene la misma forma). Solo las **propias** con resultado inicial `candidato`, las más nuevas primero | VER-01 · DECISIÓN PROPUESTA 9 |
| Pendiente | `estado = pendiente_revision` y `revision.estado = pendiente`, `decision = null` | Gherkin 3 · VER-01 |
| Revisada | `estado = revisada` y `revision.decision` con uno de los tres valores. **Sin** el motivo del revisor ni el nombre del revisor (PA #27) | Gherkin 1 · VER-02 · DECISIÓN PROPUESTA 10 |
| Vencida | `estado = vencida` y `revision.estado = vencida` | Gherkin 4 · HU-05 §4 |
| Ajena | `GET /v1/consultas/{id}` de otro agente → `404 CONSULTA_NO_ENCONTRADA` (no revela que existe) | ADR-0003 · DECISIÓN PROPUESTA 5 |
| Sin score ni candidato | Ninguna respuesta al agente trae score ni la captura, y `GET /v1/consultas` y `GET /v1/consultas/{id}` tampoco traen candidatos ni fotos. **Excepción (v1.4):** tras `confirmar`, el agente que consultó ve la **foto de referencia** de cada candidato por la ruta de CONTRATO-HU-13 §1. El código y el nombre ya los recibía por CONTRATO-HU-09 | CONTRATO-HU-05 P9 y decisión 2 |
| Otro rol | `revisor` o `supervisor` → `403 SIN_PERMISO` y `ACCESO_DENEGADO` | CONTRATO-HU-02 |

### 5. App: pantallas

| Pantalla | Acción o respuesta | Resultado visible | Origen |
|---|---|---|---|
| Inicio del revisor | — | "Pendientes de revisión" abre REV-01. **v1.3 (C8):** sin sonidos ni notificaciones push. El número de pendientes y los avisos de HU-12 solo informan que hay trabajo o que un caso se cerró; sigue prohibida toda alerta o acción sobre la persona | CONTRATO-HU-02 · Gherkin 3 |
| REV-01 | Con pendientes | Título "Pendientes de revisión" y una tarjeta por revisión, las más antiguas primero, con ⏳, el número corto (`V-` + los últimos 4 caracteres de `consulta_id`), "dd/mm hh:mm", "Usuario: <nombre>" y "Motivo: <texto>" | REV-01 · DECISIÓN PROPUESTA 11 |
| REV-01 vacía | — | "No hay coincidencias pendientes" | REV-01 |
| REV-02 | Abrir una tarjeta | "Revisar V-xxxx", "Motivo de la consulta:" con el motivo, el usuario y la hora. **CAPTURA** y **REFERENCIA** lado a lado, del mismo tamaño. "Candidato ‹ n de N ›" solo si hay más de 1. **Sin score ni datos de la referencia.** "Decisión *" con tres opciones **sin preselección**: "Confirmar coincidencia", "Descartar" y "No concluyente". "Motivo de la decisión *" y "Guardar decisión" | REV-02 · Gherkin 1 · decisiones 3 y 4 |
| REV-03 | Guardar sin motivo o sin opción | "Escriba el motivo de su decisión." en el campo del motivo, con borde rojo, y/o "Elija una decisión". **No se envía nada** | Gherkin 2 · REV-03 |
| REV-04 | `200` | ✓, "Decisión registrada", "V-xxxx · <Confirmar coincidencia / Descartar / No concluyente> · hh:mm" y "Volver a pendientes" | REV-04 |
| REV-02 sin imagen | `410`, `503` o error de red al traer una imagen | "No se pudo cargar la imagen; intente nuevamente", con "Reintentar" y "Volver". No se puede decidir sin las dos imágenes | DECISIÓN PROPUESTA 12 |
| `409` | Otro revisor decidió antes o venció | "Esta revisión ya no está pendiente." y "Volver a pendientes", que refresca la lista | DECISIÓN PROPUESTA 8 |
| Imágenes solo en memoria | — | Las imágenes de REV-02 se muestran desde la memoria. No quedan en la caché de imágenes, en el disco ni en el almacenamiento seguro, y se sueltan al salir de REV-02 | ADR-0008 · ADR-0013 · CONTRATO-HU-05 §5 (mismo patrón) |
| HOME-01 (agente) | — | "Mis verificaciones" se **habilita** y abre VER-01 | CONTRATO-HU-02 |
| ROS-05 | `candidato` | Se agrega "Ver en mis verificaciones", que abre VER-02 de esa consulta (variante A) | CONTRATO-HU-05 §6 ("llega con HU-06") · ROS-05 |
| VER-01 | — | Título "Mis verificaciones" y una fila por consulta: "⏳ V-xxxx · Pendiente de revisión", "● V-xxxx · Revisada" o "⌛ V-xxxx · No concluyente — verifique por otros medios" (vencida). Vacía: "No tiene verificaciones con posible coincidencia" | VER-01 · Gherkin 3 y 4 · DECISIÓN PROPUESTA 11 |
| VER-02 | Pendiente | "V-xxxx · dd/mm hh:mm", "Resultado inicial: Posible coincidencia — requiere revisión" y "Estado: Pendiente de revisión" | VER-02 · Gherkin 3 |
| VER-02 | Revisada | "Resultado inicial: …" y, según la decisión: "Posible coincidencia confirmada por el revisor. Verifique la identidad con el DNI antes de actuar." (**v1.4**, CONTRATO-HU-13 §3, con la foto de referencia), "Revisión: coincidencia descartada por el revisor" o "Revisión: no concluyente — verifique por otros medios", con la hora de la decisión. **Sin el motivo del revisor** | VER-02 · Gherkin 1 · PA #27 y #28 · DECISIÓN PROPUESTA 10 |
| VER-02 | Vencida | En lugar de la revisión: "No concluyente — verifique por otros medios" | VER-02 · Gherkin 4 |
| Errores | `403`, `503`, error de red o respuesta inesperada en cualquier pantalla de HU-06 | ERR-01 para el `403`. Para lo demás: "No se pudo completar la operación; intente nuevamente", con "Reintentar". **Nunca** muestra un estado de revisión que no vino de la API | CONTRATO-HU-02 · regla 7 |
| Palabra prohibida | En toda la app | "identificado" no aparece. "Confirmar coincidencia" y "coincidencia confirmada" no la reemplazan | Regla 1 · VER-02 (PA #28) |

### 6. Bitácora (HU-07)

| Caso | Salida esperada | Origen |
|---|---|---|
| Decisión | `DECISION_REVISION` aparece en `GET /v1/bitacora` con usuario (el revisor), rol, fecha y hora, `parametros.decision`, motivo y `consulta_id`. `score` va en `null` | Gherkin 1 · CONTRATO-HU-07 v6 |
| Borrado | `CAPTURA_ELIMINADA` con `parametros.causa = "decision"` y `captura_id` | ADR-0008 |
| Apertura | `CAPTURA_VISTA` aparece en `GET /v1/bitacora` con usuario (el revisor), rol, fecha y hora y `consulta_id`. `score` va en `null` | P5 · **v1.1** |
| Etiquetas (**v1.1**, provisionales, CONTRATO-HU-07 **v7**) | En BIT-01 y BIT-02, los eventos del bloque se muestran con su etiqueta: `CONSULTA_ROSTRO` "Verificación de rostro" · `CAPTURA_RECHAZADA` "Captura rechazada" · `DECISION_REVISION` "Decisión de revisión" · `CAPTURA_VISTA` "Captura vista por el revisor" · `CAPTURA_ELIMINADA` "Captura eliminada" · `REVISION_VENCIDA` "Revisión vencida". También en el filtro por tipo | CONTRATO-HU-07 (etiquetas de tipo, decisión 5) · aviso de contexto de CONTRATO-HU-05 · DECISIÓN PROPUESTA 13 |
| Sin imagen | Ningún registro tiene la imagen | ADR-0005 |

## 9. Pruebas en el teléfono: bloque HU-05 + HU-06

Es la **misma sesión** de CONTRATO-HU-05 §9, cuando los dos estén entregados. Para HU-06 se suma solo esto:

### 9.1 Automatizado (`integration_test`, lo corre el DEV por `adb`)

| Recorrido | Cubre |
|---|---|
| **R7** · HU-06 en el mismo teléfono | `agente1` deja un candidato con la cámara de prueba y la galería de prueba y sale. Entra `revisor1`: ve la tarjeta en REV-01, abre REV-02 con las dos imágenes, intenta guardar sin opción y sin motivo (REV-03, no se envía nada), guarda "Descartar" con motivo (REV-04) y la tarjeta desaparece. Sale. Entra `agente1`: VER-01 muestra "Revisada" y VER-02 "Revisión: coincidencia descartada por el revisor", sin el motivo del revisor |
| **R7b** · Vencida | Con `CAPTURA_RETENCION_S` corto en la API de prueba: `agente1` deja un candidato, pasa el plazo y VER-01 muestra "No concluyente — verifique por otros medios"; `revisor1` no la ve en REV-01 |
| **R8 (ampliado)** | Después de R7: ninguna imagen de REV-02 en `cache/`, en el disco de la app ni en el almacenamiento seguro |

### 9.2 Con el humano (lo mínimo, unos 10 minutos más dentro de la sesión del bloque)

| Paso | Qué hace el humano | Cubre |
|---|---|---|
| H5 (de HU-05) | Con el candidato en vivo de H1: entra como `revisor1`, compara lado a lado y decide **Confirmar coincidencia** con motivo. Después entra como `agente1` y ve VER-02 | Gherkin 1 en vivo, con una foto real con consentimiento |
| H6 (de HU-05, ampliado) | Capturas de pantalla de REV-01 a REV-04, VER-01 y VER-02 para el UX | Revisión UX |

**Fuera del teléfono** (TESTER contra la API y la base): §1 a §4 y §6, incluidas dos decisiones simultáneas (solo una gana), la bitácora caída y el borrado de la captura.

## Nombres que no se negocian

| Tipo | Valor exacto |
|---|---|
| Rutas | `GET /v1/revisiones` · `GET /v1/revisiones/{id}` · `GET /v1/revisiones/{id}/captura` · `GET /v1/revisiones/{id}/referencia/{orden}` · `POST /v1/revisiones/{id}/decision` · `GET /v1/consultas?tipo=rostro` · `GET /v1/consultas/{id}` |
| Campos | `revision_id` · `consulta_id` · `creada_en` · `vence_en` · `agente.nombre` · `motivo` · `candidatos` · `orden` · `decision` · `decidida_en` · `estado` · `revision.estado` · `revision.decision` · `consultado_en` · `revision.decidida_en` (**v1.2**) |
| Decisiones | `confirmar` · `descartar` · `no_concluyente` |
| Estados | revisión: `pendiente` · `decidida` · `vencida`; consulta: `pendiente_revision` · `revisada` · `vencida` |
| Códigos | `422 MOTIVO_REQUERIDO` · `422 DECISION_REQUERIDA` · `409 REVISION_NO_PENDIENTE` · `404 REVISION_NO_ENCONTRADA` · `404 CANDIDATO_NO_ENCONTRADO` · `404 CONSULTA_NO_ENCONTRADA` · `410 CAPTURA_ELIMINADA` · `503 FUENTE_NO_DISPONIBLE` · `503 SERVICIO_NO_DISPONIBLE` · `403 SIN_PERMISO` |
| Eventos | `DECISION_REVISION` · `CAPTURA_VISTA` (**v1.1**) · `CAPTURA_ELIMINADA` (`causa = "decision"`) · `ACCESO_DENEGADO` · `ERROR_FUENTE` |
| Textos de la app | "Pendientes de revisión" · "No hay coincidencias pendientes" · "Usuario:" · "Motivo:" · "Revisar" · "Motivo de la consulta:" · "CAPTURA" · "REFERENCIA" · "Candidato" · "Decisión *" · "Confirmar coincidencia" · "Descartar" · "No concluyente" · "Motivo de la decisión *" · "Guardar decisión" · "Escriba el motivo de su decisión." · "Elija una decisión" · "Decisión registrada" · "Volver a pendientes" · "No se pudo cargar la imagen; intente nuevamente" · "Esta revisión ya no está pendiente." · "Mis verificaciones" · "Ver en mis verificaciones" · "Pendiente de revisión" · "Revisada" · "No concluyente — verifique por otros medios" · "No tiene verificaciones con posible coincidencia" · "Resultado inicial:" · "Estado: Pendiente de revisión" · "Posible coincidencia confirmada por el revisor. Verifique la identidad con el DNI antes de actuar." (**v1.4**) · "Revisión: coincidencia descartada por el revisor" · "Revisión: no concluyente — verifique por otros medios" |

## Rutas de cada rol

Las de `AGENTS.md`, con las del motor (CONTRATO-HU-05 decisión 18). HU-06 no agrega rutas nuevas.

## Avisos de contexto

- **`GET /v1/consultas/{id}`:** la matriz de CONTRATO-HU-02 lo pone en HU-05, pero CONTRATO-HU-05 no lo construyó. Lo construye HU-06, porque es lo que usa "Mis verificaciones". La matriz se lee así.
- **Usuarios:** con un solo `revisor1`, la prueba de "solo una decisión gana" se hace con dos solicitudes simultáneas del mismo revisor. No hace falta un `revisor2`.
- **NGINX:** las rutas de imágenes salen por `/v1/` con el cuerpo máximo de siempre; no necesitan otro `location`.

## Decisiones propuestas (no venían en la tarea)

| # | Decisión | Por qué hace falta | Estado |
|---|---|---|---|
| 1 | HU-06 se construye en la **misma rama `hu-05`**, y el PR es del bloque | HU-06 usa lo que crea HU-05, y el humano agrupó las dos en el teléfono | Aprobada (humano, 2026-11-25) |
| 2 | La forma de la cola y del detalle (§1) | La HU no fija campos | Aprobada (humano, 2026-11-25) |
| 3 | El revisor **no ve el score** (PA #26) | P9 lo quitó para el agente y el supervisor, pero no dijo nada del revisor. Lo más prudente es lo mismo: compara caras, no números | Aprobada (humano, 2026-11-25) |
| 4 | El revisor **no ve datos de la persona de referencia** (PA #15): solo las dos fotos | Minimización (ADR-0008). Si el área usuaria pide el nombre o la requisitoria, se abre una versión nueva del contrato | Aprobada (humano, 2026-11-25) |
| 5 | Códigos `404`, `410` y `409` (§1 a §4) | La HU no los cubre | Aprobada (humano, 2026-11-25) |
| 6 | Las imágenes van por rutas aparte, como `image/jpeg` con `no-store`, no en base64 dentro del JSON | Menos memoria y nada de la imagen en un JSON que se pueda registrar | Aprobada (humano, 2026-11-25) |
| 7 | El motivo de la decisión exige al menos 10 caracteres, como "Otro" en ADR-0011; `DECISION_REQUERIDA` va antes que el motivo | Gherkin 2 pide motivo, pero no el mínimo | Aprobada (humano, 2026-11-25) |
| 8 | Con dos decisiones a la vez, solo una gana; la otra recibe `409 REVISION_NO_PENDIENTE` y la app muestra "Esta revisión ya no está pendiente." | Si no, quedarían dos decisiones sobre una coincidencia | Aprobada (humano, 2026-11-25) |
| 9 | `GET /v1/consultas?tipo=rostro` lista solo las consultas propias que fueron a revisión | VER-01 dice "solo las que terminaron en posible coincidencia" | Aprobada (humano, 2026-11-25) |
| 10 | El agente **no ve el motivo ni el nombre del revisor** (PA #27). Los textos de VER-02 tras la revisión son provisionales (PA #28) | Es la opción por defecto de los wireframes | Aprobada (humano, 2026-11-25) |
| 11 | El número corto `V-xxxx` sale de los últimos 4 caracteres de `consulta_id` | Los wireframes muestran `V-0007` pero no dicen de dónde sale | Aprobada (humano, 2026-11-25) |
| 12 | Sin las dos imágenes no se puede decidir | Gherkin 1 pide verlas lado a lado | Aprobada (humano, 2026-11-25) |
| 13 | Las etiquetas de BIT-01 y BIT-02 para los 6 eventos del bloque HU-05 + HU-06 (§6) | CONTRATO-HU-07 fija las etiquetas solo de los eventos de su iteración, y CONTRATO-HU-05 dejó el aviso sin textos | Aprobada como provisional (humano, 2026-11-25; el UX revisa) |

## Fuera del contrato (decide el DEV)

- La estructura interna, cómo se descifra la captura (siempre con `CAPTURA_LLAVE`), cómo se garantiza que solo una decisión gane (bloqueo de la fila o condición en el `UPDATE`) y el diseño exacto de las tarjetas.

## Respuestas del humano (2026-11-25, vía PM)

1. **P1.** El revisor tampoco ve el score (PA #26).
2. **P2.** El revisor ve **solo las dos fotos**, sin nombre ni código de requisitoria (PA #15). Si el MININTER pide más, sale una versión nueva.
3. **P3.** El agente no ve el motivo ni el nombre del revisor. Los textos de VER-02 quedan provisionales (PA #27 y #28; los revisan el UX y el MININTER).
4. **P4.** Un solo PR para el bloque HU-05 + HU-06, en la rama `hu-05`.
5. **P5, distinto a la propuesta:** **sí** se registra cada apertura de una captura por un revisor, con el evento nuevo `CAPTURA_VISTA` (§2 y §6, **v1.1**).

## Preguntas que se hicieron al humano (v1)

1. **PA #26, score para el revisor (decisión 3).** ¿Se acepta que el revisor tampoco lo vea?
2. **PA #15, datos de la referencia (decisión 4).** ¿El revisor ve solo las fotos, o también el nombre sintético o el código de la requisitoria?
3. **PA #27 y #28 (decisión 10).** ¿Se aceptan los textos provisionales de VER-02 y que el agente no vea el motivo del revisor?
4. **Rama (decisión 1).** ¿Un solo PR para el bloque HU-05 + HU-06?
5. **Registro de la apertura.** ¿Se registra en la bitácora cada vez que un revisor abre una captura (REV-02)? El TDD no tiene un evento para eso. Propuesta: no en el MVP; queda como brecha para producción.

## Changelog

| Versión | Fecha | Cambio | Motivo | Aprobado por |
|---|---|---|---|---|
| v1 | 2026-11-25 | Versión inicial: cola, imágenes, decisión, lo que ve el agente, pantallas REV y VER, y R7 en el bloque del teléfono | Autorización del humano (vía PM), 2026-11-25 | Humano (vía PM), 2026-11-25 |
| v1.1 | 2026-11-25 | §2 y §6: `CAPTURA_VISTA` en cada apertura de la captura, *fail-closed*. Respuestas P1 a P5. §6 y decisión 13: etiquetas de los eventos del bloque en la bitácora (CONTRATO-HU-07 v7), en **propuesta** | Respuesta P5 del humano; hueco de las etiquetas que se vio al agregar el evento | Humano (vía PM), 2026-11-25; etiquetas provisionales |
| v1.2 | 2026-11-26 | §4: `revision.decidida_en` en la lista y en el detalle del agente, para la hora de la decisión que muestra VER-02 | VER-02 pedía la hora y §4 no nombraba el campo (rojos de VER-02 de la M-3) | Humano (vía PM), 2026-11-26 |
| v1.3 | 2026-12-16 | §1 y §2: la consulta propia no se lista ni se entrega. §5 (C8): se admiten el número de pendientes y los avisos de HU-12 | Brecha vista en el ADR-0022; avisos en la app (HU-12) | Humano (vía PM), 2026-12-16 (con CONTRATO-HU-12 v1) |
| v1.4 | 2026-12-17 | §4: el agente que consultó ve la foto de referencia, solo tras "Confirmar coincidencia". §5: texto de VER-02 confirmada. §1 a §3 no cambian | HU-13 (conflicto C10) | Humano (vía PM), 2026-12-17 (con CONTRATO-HU-13 v1) |
