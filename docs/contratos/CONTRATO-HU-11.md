# CONTRATO — HU-11 Revisor en web con alarmas

**Tipo:** Feature
**Versión:** v1
**Estado:** **POSTERGADO** (decisión del humano, 2026-12-16, PRD `f8204f4`). No se construye. Los avisos en la app pasaron a `CONTRATO-HU-12.md`, que es el que rige; este se conserva como propuesta para la web.
**Origen:** `docs/hus/HU-11-revisor-web-alarmas.md` (`874fbf6`, aprobada) · wireframes `docs/ux/wireframes/HU-11-revisor-web-alarmas.md` (`46830c6`) · ADR-0022 (`a0a288b`, **Propuesto**: se aprueba junto con este contrato)
**Rama:** `revisor-web`, worktree `Movil_Buscador-revisorweb`
**Control:** lunes 2026-12-21. **Corte:** miércoles 2026-12-23
**Decisiones que faltan y plan:** `HU-11-DECISIONES-Y-PLAN.md`

Hay **dos entregas con veredicto propio**. Si algo se recorta, B sale antes que A.

| Entrega | Contenido | Escenarios |
|---|---|---|
| **A: API y web** | Consulta automática, consulta propia, página `/revisor/` | 1, 2, 4 a 8, en la parte del revisor |
| **B: app del agente** | Alarma, VER-02 encima, teclado como actividad. Exige un APK nuevo | 3, 4 y 5, en la parte del agente |

A no depende de B: el APK ya instalado funciona igual con la API nueva, porque no manda la cabecera.

---

## Paquete de contexto

| Fuente | Por qué entra |
|---|---|
| HU-11, ocho escenarios | La historia |
| Wireframes WEB-01 a WEB-06, ALA-01 y ALA-02 | Textos, foco y comportamiento visible. **Lo que no se repite aquí es el wireframe** |
| ADR-0022 | Cabecera, página estática, seguridad del navegador, novedades y capa de VER-02 |
| CONTRATO-HU-01 v6, CONTRATO-HU-06 v1.2 | Se ajustan en §7 |
| CONTRATO-HU-02 | Roles, `403 SIN_PERMISO` y `ACCESO_DENEGADO` |
| ADR-0003, ADR-0005, ADR-0008 | Nadie revisa lo suyo, bitácora antes de responder, fotos sin guardar |
| CONTRATO-DESPLIEGUE-01 §2, ADR-0018 | NGINX, cabeceras y 404 fuera de lo publicado |

## Interfaz observable

1. **API:** las rutas que ya existen. No hay ruta, campo, evento, tabla ni variable de la API nuevos.
2. **Web:** `https://<DOMINIO>/revisor/` en un navegador de escritorio, y su tráfico hacia `/v1/*`.
3. **App:** `MovilBuscadorApp(dependencias:)`, como en CONTRATO-MIGRACION-FLUTTER §2.
4. **Base de datos:** `bitacora`, `sesion` y `revision`.

---

# Entrega A

### 1. API: la consulta automática no cuenta como actividad

La solicitud se marca con la cabecera `X-Consulta-Automatica: 1`. Vale en cualquier ruta autenticada y en `POST /v1/auth/refresh`.

| Caso | Salida esperada | Origen |
|---|---|---|
| Solo solicitudes automáticas durante más de `SESION_INACTIVIDAD_S` | `401 SESION_VENCIDA`, un evento `SESION_VENCIDA` y la sesión invalidada, como hoy | E5 · ADR-0022 §1 |
| Automáticas más una solicitud normal dentro del plazo | El plazo se cuenta desde la solicitud normal | E5 · ADR-0022 §1 |
| Renovar **con** la cabecera | `200` con un token nuevo que sirve, y **no** prolonga la inactividad | ADR-0022 §1 |
| Renovar **sin** la cabecera | Prolonga, como hoy | CONTRATO-HU-01 §3 |
| Sin la cabecera, o con un valor distinto de `1` | Igual que hoy | ADR-0022 §1 |
| La misma respuesta | Con o sin la cabecera, cambian solo el efecto en la inactividad. Permisos, errores y bitácora son los mismos | ADR-0022 §1 |

### 2. API: la consulta propia

"Propia" es una revisión cuya consulta hizo el mismo usuario que la pide. **Es una brecha actual y no se recorta.** También protege la revisión desde la app.

| Caso | Salida esperada | Origen |
|---|---|---|
| `GET /v1/revisiones` | No la incluye. Las demás siguen igual | E6 |
| `GET /v1/revisiones/{id}` | `403 SIN_PERMISO` y `ACCESO_DENEGADO` con la `consulta_id` | E6 |
| `GET …/captura` y `GET …/referencia/{orden}` | Lo mismo. Ningún byte de las fotos y **ningún** `CAPTURA_VISTA` | E6 |
| Propia y ya decidida o vencida | También `403`: se comprueba antes que el estado | DECISIÓN PROPUESTA 1 |
| `POST …/decision` | Sin cambios: ya responde `403` | CONTRATO-HU-06 §3 |
| Bitácora caída al rechazar | `503 SERVICIO_NO_DISPONIBLE`, sin datos ni fotos | ADR-0005 |
| El caso | Sigue `pendiente` para otro revisor | E6 |

### 3. NGINX: la página

| Caso | Salida esperada | Origen |
|---|---|---|
| `GET /revisor/` | `200 text/html` por HTTPS, sin credencial | ADR-0022 §2 |
| Archivo que no existe, carpeta sin índice, `/revisor` sin barra | `404`. No se listan carpetas | ADR-0022 §2 |
| Pruebas, documentos u otros archivos del repositorio | No se sirven: solo lo que está en `apps/revisor-web/publico/` | ADR-0022 §6 |
| Cabeceras de toda respuesta `200` de `/revisor/` | La CSP exacta de "Nombres" · `Referrer-Policy: no-referrer` · `Cache-Control: no-store` · `X-Content-Type-Options: nosniff` · HSTS | ADR-0022 §2 y §3 |
| El resto de rutas | Igual que hoy: `/v1/*`, el APK y `404` | CONTRATO-DESPLIEGUE-01 §2 |
| Terceros | La página no pide nada fuera de su origen | ADR-0022 §2 |

### 4. Web: entrar, revisar y salir

| Caso | Salida esperada | Origen |
|---|---|---|
| Ingreso | WEB-01, con los mensajes de CONTRATO-HU-01 §4 para campos vacíos, credenciales, bloqueo y error | E1 · WEB-01 |
| Entra un revisor | Pide `GET /v1/revisiones` y muestra WEB-02 | ADR-0022 §3 |
| Entra otro rol | La API da `403` y deja `ACCESO_DENEGADO`. Sale WEB-06 sin nombre, número ni lista, y la página cierra esa sesión con `logout` | E7 · WEB-06 |
| Lista | Las más antiguas primero, con los datos de REV-01. El número va en el título y en la pestaña | E1 · WEB-02 |
| Lista vacía | "Pendientes de revisión (0)" y "No hay coincidencias pendientes", **solo** con un `200` que lo confirme | E4 · WEB-02 |
| Comparación | WEB-03: fotos lado a lado, motivo de la consulta, sin score ni datos de la referencia, sin decisión elegida | E1 · CONTRATO-HU-06 §5 |
| Guardar | Las validaciones, textos y errores de REV-02 a REV-04. No se puede guardar sin las dos fotos. Si falla, no se pierde lo escrito | E1 · WEB-03 · WEB-04 |
| El caso deja de estar pendiente | Se quitan las fotos y sale "Esta revisión ya no está pendiente.". Solo con un `409`, un `410` o una actualización correcta; nunca por una falla | WEB-03 |
| Caso propio por otra vía | Textos de ERR-01 y "Volver a pendientes", sin fotos | E6 · WEB-06 |
| Salir | `logout` y WEB-01 sin mensaje | WEB-01 |
| Texto del agente | Un motivo con HTML se ve como texto y no se ejecuta | ADR-0022 §3 |
| Tokens | Solo en memoria: nada en `localStorage`, `sessionStorage`, IndexedDB, cookies ni URL. **Recargar obliga a ingresar de nuevo** | ADR-0022 §3 |
| Fotos | Solo en memoria (`blob:`). Se piden una vez por apertura, nunca en la consulta automática, y se sueltan al salir del caso, decidir o cerrar la sesión | ADR-0008 · ADR-0022 §3 |
| "Atrás" del navegador después de salir o vencer | No recupera casos, fotos, motivo ni número | E5 · WEB-01 |

### 5. Web: novedades y alarma

Cada 15 s la página pide `GET /v1/revisiones` con la cabecera de §1.

| Caso | Salida esperada | Origen |
|---|---|---|
| Al entrar | Cuenta los pendientes. Sin sonido ni aviso | E2, punto 3 |
| Entra un caso, o varios juntos | **Un** sonido, WEB-02a y el número nuevo, sin recargar ni mover el foco. No abre ni decide nada | E2 · WEB-02a |
| El aviso | Sin nombres, fotos ni número de caso | E2 |
| Mientras revisa otro caso | Suena y avisa. No cambia de caso ni borra lo escrito | WEB-03 |
| Falla: error de red, más de 10 s, estado distinto de 200 o cuerpo que no calza | WEB-02c desde la primera falla, con la hora de la última respuesta correcta. Se quita el número, se quedan las tarjetas y **nunca** sale cero ni "No hay coincidencias pendientes" | E4 · regla 7 |
| Se recupera | Se va WEB-02c, vuelve el número, se avisa una vez de los casos nuevos y salen de la lista los cerrados | E4 |
| `401` en cualquier solicitud | WEB-01. Con `SESION_VENCIDA`, con el mensaje de inactividad | E5 |
| Sonido bloqueado por el navegador | WEB-02b. Número y avisos visibles siguen | Punto 4 |
| Solicitudes | Nunca dos automáticas a la vez | ADR-0022 §1 |

### 6. Web: inactividad y "¿Sigue ahí?"

| Caso | Salida esperada | Origen |
|---|---|---|
| Qué cuenta | Un clic, una tecla o un toque en la página. No cuentan mover el mouse, la rueda ni volver a la pestaña | ADR-0022 §1 |
| El servidor se entera | Aunque no pida datos, la página renueva **sin** la cabecera, como máximo una vez cada 15 s | ADR-0022 §1 |
| El plazo | `inactividad_s` de la API, desde el envío de la última solicitud o renovación de la persona que salió bien. Por el tope de 15 s, el cierre puede llegar **hasta 15 s antes** de contar desde la última tecla; nunca después que el servidor | ADR-0022 §1 · DECISIÓN PROPUESTA 2 |
| Falta 1 minuto | Un sonido y WEB-05, con la hora de cierre. Mientras está visible, solo "Continuar" o Escape cuentan | E8 · WEB-05 |
| Continúa y la API responde `200` | Se cierra el cuadro, vuelve el foco, se conserva lo escrito y el plazo empieza de nuevo | E8 |
| Continúa y falla | El cuadro se queda con el error y el botón activo. A la hora indicada se cierra igual | WEB-05 |
| Vence | WEB-01 con su mensaje. No quedan tokens, casos, fotos, motivo ni número, y **no sale ninguna solicitud más** | E5 · E8 |
| El servidor | Rechaza esa sesión desde su propio plazo. `SESION_VENCIDA` queda si llega otra solicitud de esa sesión, como hoy | ADR-0022 §1 |
| Equipo suspendido | Si al volver la hora ya pasó, va directo a WEB-01 sin mostrar casos | WEB-05 |
| Pestaña oculta | El aviso, el cierre y las novedades funcionan igual | ADR-0022 §4 |

### 7. Ajustes a contratos anteriores

Se aplican con una versión nueva de cada contrato **cuando el humano apruebe este**. Hasta entonces, esos archivos no cambian.

| Contrato | Ajuste |
|---|---|
| **HU-01 §3, v7** | "Inactividad en el servidor": *una solicitud o renovación con `X-Consulta-Automatica: 1` no cuenta como actividad; todo lo demás sigue igual* |
| **HU-01 §4, v7** (solo si entra B) | "Sesión activa": *cuenta como interacción un toque que empieza dentro de `Key('app-raiz')` **y escribir o borrar en un campo de texto*** |
| **HU-06 §1 y §2, v1.3** | La consulta propia: §2 de este contrato |
| **HU-06 §5, v1.3 (C8)** | "Sin badges, sonidos ni notificaciones" vale para la revisión **en la app**. La web y el aviso al agente siguen HU-11: informan que hay trabajo o que un caso se cerró. Sigue prohibida toda alerta o acción sobre la persona. La API no avisa ni llama a nadie |
| **DESPLIEGUE-01 §2** | Lo publicado pasa a ser `/v1/*`, el APK y `/revisor/` |

---

# Entrega B

### 8. App: alarma del agente

Solo con el rol `agente`, la sesión activa y la app en primer plano. Cada 15 s pide `GET /v1/consultas?tipo=rostro` con la cabecera de §1.

| Caso | Salida esperada | Origen |
|---|---|---|
| Al entrar | Guarda los estados. Sin vibrar ni avisar | ADR-0022 §4 |
| Una pendiente pasa a revisada o vencida | Una vibración y ALA-01, en cualquier pantalla | E3 · ALA-01 |
| Una consulta nueva aparece ya cerrada | También avisa | ADR-0022 §4 |
| Varias a la vez | Una vibración. Avisos de a uno, el más antiguo primero | ALA-01 |
| El aviso | Mismo color y misma vibración siempre. Sin decisión, nombres ni fotos | E3 |
| Lo toca | VER-02 de esa consulta, **encima**. "←" y "atrás" vuelven a la pantalla anterior con la placa, el motivo o la comparación intactos, también desde el error | ALA-01 · ADR-0022 §5 |
| Con VER-02 encima | Lo de abajo no recibe toques, foco ni lector de pantalla, y la cámara se apaga. Durante una captura, el aviso no se abre hasta que termine | ADR-0022 §5 |
| Cierre de sesión o ERR-01 | Se quitan los avisos y VER-02 | ADR-0022 §5 |
| Falla, con los criterios de §5 | ALA-02 desde la primera, sin vibrar. Los estados se quedan como estaban | E4 · ALA-02 |
| Se recupera | Se va ALA-02 y se avisa de lo cerrado durante la falla | E4 |
| Vuelve del segundo plano con la sesión activa | Avisa una vez de lo que cambió. Si hay que ingresar de nuevo, no avisa | Punto 6 |
| `403` en la consulta automática | Se detiene y no cambia de pantalla. Es una excepción a ERR-01 de CONTRATO-HU-02, solo para lo que la persona no pidió | ADR-0022 §1 |

### 9. App: sesión

| Caso | Salida esperada | Origen |
|---|---|---|
| Solo consultas automáticas | La sesión se cierra a los `inactividad_s`, con AUTH-03, y la consulta se detiene | E5 |
| Agente activo que solo toca | La sesión sigue viva en la app **y en el servidor** | ADR-0022 §1 |
| Escribir sin tocar otra cosa | Cuenta como actividad en los dos lados | ADR-0022 §1 |
| La persona actúa mientras hay una renovación automática en curso | Esa actividad llega igual al servidor, sin esperar otro toque | DECISIÓN PROPUESTA 3 |

### 10. APK

- Sale de una base que **ya incluya `despliegue-01-v3`**. Sin la regla de M-19, la cámara no captura en *release*.
- Antes de publicarlo: `revisar_registradores_mlkit_apk.py` en verde, y placa y rostro probados en un teléfono con ese APK (CONTRATO-DESPLIEGUE-01 v3.12). Lo publica el PM.

---

## Nombres que no se negocian

| Tipo | Valor exacto |
|---|---|
| Cabecera | `X-Consulta-Automatica: 1` |
| Ruta de la página | `/revisor/` |
| CSP | `default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self'; img-src blob:; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'` |
| Intervalo en la web | `/revisor/config.json` → `{"intervalo_novedades_s": 15}`. Si falta o no es válido, 15 (DECISIÓN PROPUESTA 4) |
| Interfaz de la app | `Dependencias.intervaloNovedades` (`Duration?`) y `Dependencias.vibrar` (`Future<void> Function()?`). `null` = apagado, así las pruebas actuales no cambian. La app real usa 15 s (DECISIÓN PROPUESTA 4) |
| Título de la pestaña | `(N) Pendientes de revisión — Movil Buscador` · con falla o en un caso sin número confirmado, sin `(N)` · en WEB-01 y WEB-06, `Movil Buscador` |
| Textos | Los de la tabla "Textos nuevos" del wireframe, más los de CONTRATO-HU-01 y CONTRATO-HU-06 |
| Palabra prohibida | "identificado" no aparece en la página ni en los avisos |

## Rutas de cada rol (DECISIÓN PROPUESTA 5: cambio de `AGENTS.md`)

Lo aplica el LEAD cuando el humano apruebe. Texto que se agrega a cada fila:

| Rol | Se agrega |
|---|---|
| TESTER | `apps/revisor-web/tests/` |
| DEV | `apps/revisor-web/` (salvo `tests/`). NGINX sirve solo `apps/revisor-web/publico/` |

## Qué prueba quién y dónde

| Parte | Quién | Dónde |
|---|---|---|
| §1 y §2 | TESTER | Compose local, con `SESION_INACTIVIDAD_S` corto. Para la consulta propia se cambia el rol del usuario en la base de prueba |
| §3 | TESTER | Compose local |
| §4 a §6 | TESTER | Chrome del equipo con Playwright. Se interceptan respuestas para fallas, `inactividad_s` corto (más de 60) e intervalo corto. El sonido se observa reemplazando `AudioContext` |
| §8 y §9 | TESTER | `flutter test`, con `MockClient` |
| Pantallas de A y de B | UX | Capturas de pruebas, antes del veredicto de cada una |
| Sonido real y pestaña oculta más de 10 minutos | **Humano** y TESTER | El equipo y el navegador de la demo |
| Vibración y VER-02 encima | **Humano** | S23 y S26, con el APK de *release* |
| Regresión | TESTER | Una suite completa, sobre el commit final de cada entrega |

**NO VERIFICADO hasta probarlo:** que el sonido y el reloj funcionen con la pestaña oculta en el navegador de la demo, y que `HapticFeedback` vibre en el S23 y el S26.

## Revisión del ADR-0022

**No contradice el código.** Comprobé en `main` (`464ee8a`) el punto único de actividad, la brecha de la consulta propia, los tres campos de texto, la navegación de una pantalla, NGINX y los plazos. Con los contratos, los choques son los que el propio ADR declara, y están en §7.

Estos huecos del ADR los cierra el contrato:

| # | Hueco | Dónde queda |
|---|---|---|
| 1 | Con el tope de 15 s, las últimas teclas pueden no llegar al servidor | §6, "El plazo" |
| 2 | En la app, si hay una renovación en curso, `_renovar()` sale sin hacer nada (`controlador_sesion.dart:371`). Un toque durante una renovación **automática** no llegaría al servidor | §9, último caso |
| 3 | El `403` automático no muestra ERR-01, como sí pide CONTRATO-HU-02 | §8, último caso |
| 4 | No dice dónde se configura el intervalo | "Nombres" |
| 5 | No dice que el APK necesita el arreglo de M-19, que no está en `main` | §10 |

## Decisiones propuestas (no venían en la tarea)

| # | Decisión | Por qué hace falta |
|---|---|---|
| 1 | La consulta propia da `403` antes de mirar el estado | Si no, un `410` confirmaría que el caso existe |
| 2 | Se acepta que la web cierre hasta 15 s antes | Es el costo de no renovar con cada tecla |
| 3 | La actividad durante una renovación automática no se pierde | Evita cerrar la sesión de un agente activo |
| 4 | Dónde se configura el intervalo, y los dos bordes nuevos de la app | TESTER y DEV no se ven |
| 5 | Rutas de `apps/revisor-web/` | La carpeta es nueva |
| 6 | Playwright en el entorno de pruebas de la PC, con el Chrome instalado | No hay con qué probar una página. No entra en el producto |

## Fuera del contrato (decide el DEV)

La organización de los archivos de la página, el reloj, cómo se genera el sonido, los estilos dentro del wireframe y la estructura interna de la capa de VER-02. La página va sin framework, compilación ni dependencias (ADR-0022 §2).

## Changelog

| Versión | Fecha | Cambio | Motivo | Aprobado por |
|---|---|---|---|---|
| v1 (propuesta) | 2026-12-16 | Versión inicial, con dos entregas y los ajustes a HU-01, HU-06 y DESPLIEGUE-01 | Encargo del PM; HU-11 aprobada | **Pendiente** |
