# ADR 0022: Revisor en web con alarmas: consulta automática que no prolonga la sesión y página estática en el mismo origen

## Estado

**Aceptado solo en lo que usa HU-12 (2026-12-16)**, aprobado por el humano (vía PM) junto con [CONTRATO-HU-12](../../contratos/CONTRATO-HU-12.md). **La web del revisor (HU-11) sigue en Propuesto y postergada**, sin desarrollo hasta nueva orden del humano.

| Punto | Aceptado (HU-12, en la app) | Postergado (HU-11) o sin hacer |
|---|---|---|
| 1 | La cabecera `X-Consulta-Automatica`, la consulta automática de la app y que escribir en un campo cuente como actividad | La actividad en la web y "¿Sigue ahí?" |
| 2 | — | Todo: la página estática y NGINX |
| 3 | Solo "Consulta propia": la lista la excluye; el detalle y las dos fotos responden 403 | El resto: token en el navegador, CSP, fotos en la página y otros roles |
| 4 | Novedades cada 15 s con los endpoints actuales, para el agente **y para el revisor, los dos en la app**; el manejo de las fallas; la vibración, con el permiso `VIBRATE` (ver la nota) | El sonido y la pestaña en segundo plano |
| 5 | Nada de la capa. Rige la versión base de CONTRATO-HU-12 §4: desde el inicio, VER-01 y VER-02 el aviso abre VER-02; en las demás pantallas solo informa | VER-02 encima de la pantalla actual queda como mejora futura |
| 6 | — | Todo: `apps/revisor-web/` |

Si este ADR y CONTRATO-HU-12 difieren en algo de HU-12, rige el contrato. El resto del documento se conserva como se propuso el 2026-12-16.

### Nota: permiso `VIBRATE` (aprobado por el humano vía PM, 2026-12-16)

- **Por qué:** `HapticFeedback`, la primera opción del punto 4, depende del ajuste "Interacciones táctiles". En el S23 estaba apagado y no vibró ninguna vez (`informes/TESTER-HU-12.md`, M-4).
- **Qué se agrega:** `android.permission.VIBRATE`, el único permiso nuevo. Android lo concede al instalar, sin preguntar. No suma paquetes. El aviso vibra como **notificación**; la app no lee, cambia ni salta los ajustes del teléfono (CONTRATO-HU-12 §4 bis).
- **Límite:** con el teléfono **en modo silencio no vibra**; el aviso se ve igual. Visto en el S23 (2026-12-16, 0 de 5, `informes/TESTER-HU-12.md`, M-7) y en el S26 (sesión del 2026-12-17, informado por el PM).
- **NO VERIFICADO:** "No molestar", vibración de notificaciones apagada, un teléfono sin vibrador, y Android 12 o anterior, donde el silencio podría no bloquearla.

- Origen: [HU-11](../../hus/HU-11-revisor-web-alarmas.md), aprobada (`874fbf6`, ocho escenarios), y los [wireframes de UX](../../ux/wireframes/HU-11-revisor-web-alarmas.md) (`46830c6`). Corte: 2026-12-23.
- **Precisa** el [ADR-0013](0013-estado-app.md) (el sondeo de 10 s por consulta se reemplaza por el del punto 4). Si algún día se acepta la web, también precisará el [ADR-0018](0018-proxy-nginx.md) (segunda excepción a "solo `/v1/*`"). No cambia los [ADR-0003](0003-autenticacion-roles.md) y [ADR-0008](0008-retencion-datos-personales.md).
- El número 0021 es el de la API en Java, que está en la rama `arch-api-java`.

## Contexto

Comprobado en el código de `main` (`464ee8a`). `API` = `services/api/src/main/java/pe/prototipo/movilbuscador/api`.

| Hecho | Dónde |
|---|---|
| Toda solicitud autenticada y toda renovación pasan por `controlarSesion`, que primero comprueba la inactividad y después actualiza `ultima_actividad`. Es el único punto que la actualiza | `API/seguridad/Acceso.java:71`, `:96`, `:106`; `API/auth/AuthControlador.java:186` |
| Inactividad de 600 s; token de acceso de 900 s; el de renovación no cambia al renovar | `API/config/Config.java:68-69`; `AuthControlador.java:196` |
| En la app, toda llamada autenticada renueva si al token le quedan menos de 30 s y marca `ultimoContacto`, que decide cuándo renovar por un toque | `apps/movil/lib/sesion/controlador_sesion.dart:416-420`, `:458`, `:463` |
| La app cuenta como actividad solo un toque sobre su vista. Las teclas del teclado en pantalla no pasan por ella, y ningún campo de texto avisa al escribir | `apps/movil/lib/app.dart:127`; campos en `comunes.dart:325`, `pantalla_ocr.dart:284`, `pantalla_placa.dart:600` |
| La app muestra una pantalla a la vez y, al cambiar, desmonta la anterior con lo que tenía escrito | `app.dart:138-166` |
| La app hoy no consulta nada sola, y `llamar` no tiene tiempo máximo | `apps/movil/lib/api/cliente_api.dart:43-64` |
| `GET /v1/revisiones` da los pendientes y `GET /v1/consultas?tipo=rostro` el estado de las propias; una vencida se informa aunque la purga no haya corrido | `API/revision/RevisionControlador.java:59-68`; `ConsultasControlador.java:43-53`, `:75-78` |
| **Brecha con el Escenario 6:** la consulta propia solo se rechaza al decidir. La lista, el detalle y las dos fotos no lo comprueban | `RevisionControlador.java:336` frente a `:174`, `:197`, `:219`, `:255` |
| La API ya pone `Cache-Control: no-store` en todas sus respuestas, fotos incluidas | `API/web/FiltroTraza.java:52` |
| NGINX sirve solo `/v1/*` y el APK; el resto da 404 | `infra/nginx/templates/default.conf.template` |

## Decisión

### 1. C9: la consulta automática se marca y no cuenta como actividad

**API.** La cabecera `X-Consulta-Automatica: 1` hace que `controlarSesion` **no ejecute** el `UPDATE` de `ultima_actividad` (`Acceso.java:106`). Todo lo demás sigue igual: una sesión inactiva se marca vencida, deja `SESION_VENCIDA` y responde 401. Vale para cualquier ruta, incluida `/v1/auth/refresh`. Sin la cabecera, o con otro valor, rige lo de hoy. No hay migración, ruta ni variable nueva.

La cabecera solo puede acortar una sesión, nunca alargarla, así que no abre un riesgo. Tampoco defiende de un cliente modificado que no la mande: eso ya es así hoy.

**Renovación de tokens: solo la actividad de la persona renueva sin la cabecera.** Si una consulta automática necesita renovar, la renovación también lleva la cabecera: entrega un token nuevo, pero no mueve la inactividad.

**App.** La consulta automática usa una variante de `llamarAutenticado` que:
1. manda la cabecera en la consulta y en la renovación que provoque;
2. **no toca `ultimoContacto`**. Si lo tocara, la app creería que el servidor ya sabe de la actividad, no renovaría con los toques y cerraría la sesión de un agente activo;
3. corta a los 10 s y no se superpone con la anterior;
4. ante un 401 cierra la sesión como hoy; ante un 403 se detiene, sin cambiar de pantalla.

**Web.** Cada clic, tecla o toque en la página cuenta como actividad **también en el servidor, aunque no pida datos**: renueva sin la cabecera, como máximo una vez cada 15 s. Así no se cierra la sesión de quien tarda escribiendo el motivo. Mover el mouse, desplazarse con la rueda o volver a la pestaña no cuentan. El plazo se cuenta desde **el envío de la última renovación o solicitud de la persona que respondió bien**, no desde el último clic. Así la página nunca cree tener más plazo que el servidor. Como el token dura más que la inactividad (900 s frente a 600 s), la consulta automática normalmente no necesita renovar.

**"¿Sigue ahí?" (Escenario 8).** Sale 60 s antes de ese plazo. Mientras está visible, solo "Continuar" (o Escape) cuenta como actividad: renueva sin la cabecera, y **el plazo empieza de nuevo solo si la API responde 200**. Si falla, el aviso se queda, lo dice y permite reintentar hasta la hora indicada; a esa hora la sesión se cierra igual.

**La app tiene hoy parte de ese hueco.** Un toque sí llega al servidor, con hasta 60 s de atraso. Escribir con el teclado en pantalla no cuenta ni en la app ni en el servidor: quien escribe 10 minutos seguidos sin tocar otra cosa pierde la sesión y el texto. Es poco probable con los textos cortos de hoy, y afecta también al revisor que usa la app. Arreglo: llamar a `registrarInteraccion()` al cambiar el texto en los tres campos. Entra en el mismo APK de la alarma del agente; si ese APK se recorta, queda como límite conocido. El LEAD ajusta CONTRATO-HU-01 §4, que solo nombra los toques.

**Al vencer**, la página y la app borran tokens, casos, fotos y número, y detienen la consulta. El servidor rechaza la sesión por su cuenta; el evento `SESION_VENCIDA` queda cuando llega otra solicitud de esa sesión, como hoy.

### 2. Página estática en el mismo origen

HTML, CSS y JavaScript propios, sin framework, sin compilación, sin dependencias y sin nada de terceros. NGINX la sirve en `/revisor/` desde un volumen de solo lectura. Al ser el mismo origen que `/v1/*`, no hace falta CORS.

- `location ^~ /revisor/` con `autoindex off`; un archivo que no existe da 404. El resto de rutas sigue en 404.
- Un `add_header` en un `location` anula los del servidor: ahí se repiten HSTS y `nosniff`.
- Angular queda como pregunta abierta al MININTER (PA #39).

### 3. Seguridad en el navegador

- **Token:** los dos tokens viven solo en una variable de JavaScript. Nada en `localStorage`, `sessionStorage`, IndexedDB, cookies ni URL. Recargar la página obliga a iniciar sesión de nuevo. En `pagehide` se borra todo, para que "atrás" no recupere un caso.
- **CSP** de `/revisor/`: `default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self'; img-src blob:; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'`. Sin código ni estilos en línea. Además, `Referrer-Policy: no-referrer` y `Cache-Control: no-store`.
- **Texto de otros usuarios:** el motivo lo escribe el agente. Se muestra siempre con `textContent`, nunca con `innerHTML`.
- **Fotos:** se piden con `fetch` (cabecera `Authorization`, `cache: 'no-store'`) y se muestran con una URL `blob:`, que se revoca al salir del caso, decidir o cerrar la sesión. Se piden una vez por apertura, nunca en la consulta automática: cada pedido de la captura deja `CAPTURA_VISTA`.
- **Otros roles:** después del login la página pide `GET /v1/revisiones`. Con un agente o un supervisor, la API responde 403 y deja `ACCESO_DENEGADO` (ya lo hace); la página cierra esa sesión (`logout`) y dice que su rol no tiene acceso. Decide el servidor, no el `rol` de la respuesta del login.
- **Consulta propia (cierra la brecha):** la lista excluye los casos cuyo agente es el propio revisor, y el detalle y las dos fotos aplican la comprobación que ya tiene `decidir` (403 y `ACCESO_DENEGADO`). También protege la revisión en la app.

### 4. Novedades con los endpoints actuales

No se agrega ningún endpoint. Cada 15 s (configurable), con la cabecera del punto 1:

| | Revisor (web) | Agente (app en primer plano) |
|---|---|---|
| Consulta | `GET /v1/revisiones` | `GET /v1/consultas?tipo=rostro` |
| Al entrar | Cuenta los pendientes, sin sonar | Guarda el estado de cada consulta, sin avisar |
| Novedad | Un `revision_id` no visto en esta sesión: un sonido por actualización | Una consulta que pasa de pendiente a revisada o vencida, o que aparece ya cerrada: vibra y avisa |
| Memoria | Solo en la página | Solo en la app. Al volver del segundo plano, compara con lo que tenía |

- **Falla:** error de red, más de 10 s, estado distinto de 200 o un cuerpo que no calza. Sale el aviso con la hora de lo último correcto. Las tarjetas se quedan, el número se oculta (WEB-02c) y la memoria de lo conocido no se borra. Así, al recuperarse, se avisa de lo ocurrido durante la falla. Nunca se muestra cero por un error (regla 7).
- **Aviso del agente:** no abre nada solo. No lleva la decisión, aunque la respuesta de la API la traiga. Al tocarlo abre VER-02 (punto 5).
- **Sonido:** generado con Web Audio, sin archivo. Se habilita con el clic de "Ingresar"; si el navegador lo bloquea, la página lo dice y ofrece un botón.
- **Pestaña en segundo plano:** los navegadores frenan los temporizadores de una pestaña oculta, hasta uno por minuto, y se perdería el aviso de 60 s. El reloj va en un *Web Worker* propio y los plazos se calculan con la hora, no contando ticks. **NO VERIFICADO:** se prueba con la pestaña oculta más de 10 minutos en el navegador de la demo.
- **Vibración:** primero `HapticFeedback` de Flutter, sin dependencia ni permiso nuevos. **NO VERIFICADO** que vibre en el S23 y el S26 con su configuración; si no, hace falta el permiso `VIBRATE`. **Resuelto: se usa `VIBRATE`** (nota en Estado).

### 5. VER-02 encima de la pantalla actual (ALA-01)

**Es viable antes del corte con la navegación actual**, sin `Navigator` ni dependencias, siempre que la alarma del agente entre. `_Pantallas` pasa a un `Stack`: abajo, siempre montada, la pantalla actual; encima, cuando se toca el aviso, `PantallaVerificaciones` en modo "solo este detalle". Como la de abajo no se desmonta, conserva la placa, el motivo y la comparación en curso. "Atrás" ya atiende primero al último manejador registrado (`controlador_sesion.dart:153-156`).

Condiciones:
1. En ese modo, "←" y "atrás" cierran la capa, también desde el error. Hoy llevan a la lista (`pantalla_verificaciones.dart:118-125`).
2. `cerrarSesion` y `mostrar` quitan la capa: nada queda sobre el login ni sobre ERR-01.
3. La pantalla de abajo no recibe toques, foco ni lector de pantalla.
4. Con la capa abierta, el visor de la cámara se apaga: `visorCamara` ya recibe `activo`, hoy fijo en `true` (`pantalla_rostro.dart:538`, `pantalla_ocr.dart:182`). Si hay una captura en curso, el aviso espera a que termine para poder abrirse.

**Si no llega:** el aviso usa `abrirVerificacion` (`controlador_sesion.dart:124`), que ya existe y reemplaza la pantalla. Desde placa o rostro pregunta antes si quiere salir y perder lo que estaba haciendo; desde las demás abre directo. Cumple el Escenario 3 y nada se pierde sin avisar, pero se aparta de ALA-01: UX debe aprobarlo y escribir el texto.

### 6. Carpeta y dueño (propuesta; `AGENTS.md` lo cambia el LEAD)

| Ruta | Dueño |
|---|---|
| `apps/revisor-web/publico/` (lo único que se monta en NGINX) | DEV |
| `apps/revisor-web/tests/` | TESTER |

El volumen es `../apps/revisor-web/publico:/srv/revisor:ro` en `infra/docker-compose.yml`. El compose del VPS lo hereda y `scripts/desplegar.ps1` lo lleva con `git checkout`, sin pasos nuevos.

## Alternativas consideradas

- **Endpoint de novedades o rutas aparte para la consulta automática.** Daría una respuesta más liviana. Se descarta: duplica consultas y permisos, y las listas actuales ya alcanzan.
- **Marcar al revés: la actividad de la persona lleva la cabecera.** Un olvido cerraría sesiones en vez de alargarlas. Se descarta porque obliga a cambiar todas las llamadas de la app, y el APK ya instalado perdería la sesión a los 10 minutos.
- **SSE o WebSocket.** Aviso inmediato. Se descarta: conexiones largas en NGINX y la API, y reconexión, para ganar unos segundos.
- **Cookie `HttpOnly`.** JavaScript no podría leer el token y la sesión sobreviviría a una recarga. Se descarta para el corte: cambia el login de la API y obliga a agregar protección CSRF, hoy desactivada porque no hay cookies. Recomendada si la web pasa a piloto.
- **`sessionStorage`.** Sobrevive a una recarga, pero deja el token guardado en el navegador. Se descarta.
- **Angular o Flutter web.** Se descartan por el plazo: compilación y dependencias nuevas para tres pantallas.

## Consecuencias

- La API cambia en dos archivos (`Acceso`, `RevisionControlador`), sin migración. La cabecera y la consulta propia entran en los contratos de HU-01 §3 y HU-06 (LEAD).
- **Orden de despliegue:** primero la API. Con una API anterior la cabecera se ignora y la consulta automática mantendría viva la sesión en el servidor.
- **Costo:** recargar la página cierra la sesión del revisor en ese navegador.
- **Costo:** cada usuario conectado hace 4 consultas por minuto, con una línea en los logs y ninguna en la bitácora. Es aceptable con los pocos usuarios de la demo; no está medido para un piloto.
- **Costo:** la web repite en JavaScript reglas que la app ya tiene en Dart, y hay que mantener las dos.
- **Costo:** en la app, el servidor puede cerrar la sesión hasta 60 s antes que la pantalla, porque un toque renueva como máximo una vez por minuto. Ya era así, pero la consulta automática lo hace visible.
- **Límite:** si Android cierra la app, se pierde la memoria de estados y no hay aviso al volver. El estado se ve en "Mis verificaciones".
- La página de login queda pública, como ya lo está `/v1/auth/login`. La protege el bloqueo por intentos, y lleva la franja de datos sintéticos.

## Riesgos para el corte del 23-dic

| Riesgo | Qué hacer |
|---|---|
| La alarma del agente toca el controlador de sesión, exige un APK nuevo y pruebas en el teléfono | Va después de la API y la web. Es lo primero que se recorta |
| La sesión se prolonga sola, o se cierra a una persona activa | Pruebas del servidor con inactividad corta: solo automáticas vence; automáticas más una acción sigue; renovación con cabecera no prolonga |
| La pestaña oculta o el sonido bloqueado dejan al revisor sin aviso | Probarlo apenas exista la página, en el equipo de la demo |
| Compite con la foto de P2 y `despliegue-01-v3` por las mismas personas y el mismo VPS | El PM fija el orden. Control propuesto: lunes 21-dic, web y API probadas en local; si no, se recorta |

**Orden de recorte** (cada uno lo decide el humano, porque la HU está aprobada completa):
1. VER-02 encima: queda la alternativa del punto 5.
2. El aviso al volver del segundo plano (punto 6 de la HU).
3. Toda la alarma del agente: no hay APK nuevo y el agente mira "Mis verificaciones", como hoy.
4. El sonido de la web: quedan el número y los avisos en pantalla.
5. La web completa: se revisa en la app, que se mantiene como respaldo.

**No se recorta** si la web sale: la cabecera del punto 1, el rechazo de la consulta propia, el aviso de "no se está actualizando", la CSP y el manejo de las fotos.

## Decisiones que se piden al humano (vía PM)

**2026-12-16:** el humano aprobó solo las partes que usa HU-12 (ver Estado). Lo demás queda pendiente, junto con la web.

1. Aceptar los puntos 1 a 5.
2. Aceptar que recargar la página obliga a iniciar sesión de nuevo.
3. Aceptar el orden de recorte y el control del 21-dic.
