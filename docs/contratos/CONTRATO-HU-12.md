# CONTRATO — HU-12 Avisos en la app para el revisor y el agente

**Tipo:** Feature
**Versión:** v1
**Estado:** **APROBADO por el humano (vía PM), 2026-12-16**, con los ajustes de §7, la ✕, la versión base del aviso del agente y la sesión de 10 minutos sin aviso previo
**Origen:** `docs/hus/HU-12-avisos-en-la-app.md` (`ed0f31e`, aprobada) · wireframes `docs/ux/wireframes/HU-12-avisos-en-la-app.md` (`24f60ad`) · PRD `f8204f4`. Reemplaza a `CONTRATO-HU-11.md` v1, que queda **postergado**
**Rama:** `revisor-web` · **Control:** lunes 2026-12-21 · **Corte:** miércoles 2026-12-23

**Entra:** avisos con la app abierta y la sesión activa. **No entra:** web, NGINX, sonido, push, "¿Sigue ahí?" ni avisos con la app cerrada.

Son tres partes, en este orden: **1** API · **2** avisos y sesión en la app · **3** VER-02 encima, **opcional**.

## Paquete de contexto

| Fuente | Por qué entra |
|---|---|
| HU-12, seis escenarios | La historia |
| Wireframes ALA-01 a ALA-04, inicio del revisor y REV-01 | Textos y comportamiento visible. **Lo que no se repite aquí es el wireframe** |
| ADR-0022 §1, §4 y §5 | Cabecera, novedades y capa de VER-02. Lo de la web no aplica |
| CONTRATO-HU-01 v6, HU-02 y HU-06 v1.2 | Sesión, roles y revisión. Se ajustan en §7 |
| ADR-0003, ADR-0005, ADR-0008 | Nadie revisa lo suyo, bitácora antes de responder, fotos sin guardar |

## Interfaz observable

Las rutas de la API que ya existen, la app `MovilBuscadorApp(dependencias:)` y las tablas `bitacora`, `sesion` y `revision`. No hay ruta, evento, tabla ni migración nuevos.

---

# Parte 1: API

### 1. La consulta automática no cuenta como actividad

Se marca con `X-Consulta-Automatica: 1`. Vale en toda ruta autenticada y en `POST /v1/auth/refresh`.

| Caso | Salida esperada | Origen |
|---|---|---|
| Solo solicitudes automáticas durante más de `SESION_INACTIVIDAD_S` | `401 SESION_VENCIDA`, un evento `SESION_VENCIDA` y la sesión invalidada, como hoy | E4 · ADR-0022 §1 |
| Automáticas más una solicitud normal dentro del plazo | El plazo se cuenta desde la normal | E4 |
| Renovar **con** la cabecera | `200` con un token que sirve, y **no** prolonga la inactividad | ADR-0022 §1 |
| Sin la cabecera, o con un valor distinto de `1` | Igual que hoy | ADR-0022 §1 |
| Permisos, errores, cuerpo y bitácora | Iguales con y sin la cabecera | ADR-0022 §1 |

### 2. La consulta propia

Es la revisión de una consulta que hizo el mismo usuario. **Es una brecha actual y no se recorta.**

| Caso | Salida esperada | Origen |
|---|---|---|
| `GET /v1/revisiones` | No la incluye. Las demás siguen igual | E5 |
| `GET /v1/revisiones/{id}` | `403 SIN_PERMISO` y `ACCESO_DENEGADO` con la `consulta_id` | E5 |
| `GET …/captura` y `GET …/referencia/{orden}` | Lo mismo, sin ningún byte de las fotos y **sin** `CAPTURA_VISTA` | E5 |
| `POST …/decision` | Sin cambios: ya responde `403` | CONTRATO-HU-06 §3 |
| Propia y ya decidida o vencida | También `403`: se mira antes que el estado | DECISIÓN PROPUESTA 1 |
| Bitácora caída al rechazar | `503 SERVICIO_NO_DISPONIBLE`, sin datos ni fotos | ADR-0005 |
| El caso | Sigue `pendiente` para otro revisor | E5 |

---

# Parte 2: la app

### 3. Consulta automática

Con la sesión activa y la app en primer plano, al entrar y cada 15 s. El revisor pide `GET /v1/revisiones` y el agente `GET /v1/consultas?tipo=rostro`, con la cabecera de §1. El supervisor no consulta.

| Caso | Salida esperada | Origen |
|---|---|---|
| Primera respuesta correcta desde el ingreso | Guarda el estado y el número. Sin vibrar ni avisar | HU-12, supuestos |
| Falla: error de red, más de 10 s, estado distinto de 200 o cuerpo que no calza | ALA-02 o ALA-04 desde la primera falla, sin vibrar, con la hora de la última respuesta correcta. **Nunca** sale cero, "No hay coincidencias pendientes" ni un cambio de estado sin confirmar | E3 · regla 7 |
| Se recupera | Se va ese aviso, se muestran los datos y se avisa de lo ocurrido durante la falla | E3 |
| Vuelve del segundo plano con la sesión activa | Consulta y avisa **una vez** de lo que cambió | E6 |
| Vuelve y la sesión venció | Pide ingresar. Sin aviso ni vibración | E6 |
| `401` | Cierra la sesión como hoy | CONTRATO-HU-01 §4 |
| `403` | Se detiene y no cambia de pantalla. Excepción a ERR-01, solo para lo que la persona no pidió | ADR-0022 §1 |
| Solicitudes | Nunca dos automáticas a la vez. Se detienen en segundo plano y al cerrar la sesión | ADR-0022 §1 |

### 4. Avisos

Reglas comunes, las del wireframe: una vibración corta por actualización, aunque traiga varios casos; siempre igual; sin nombres, fotos ni decisión; no abren ni deciden nada solos.

| Rol | Caso | Salida esperada | Origen |
|---|---|---|---|
| Revisor | Entran casos | Vibra y sale ALA-03, **un solo aviso** con la cantidad de casos nuevos que siguen pendientes | E1 · ALA-03 |
| Revisor | Número | En la opción del inicio y en el título de REV-01. Sin número antes de la primera respuesta y mientras falle | E1 · E3 |
| Revisor | Está en REV-01 | La lista se actualiza sola, sin "Cargando" ni mover el desplazamiento | REV-01 |
| Revisor | Está en REV-02 o REV-03 | Solo informa. El motivo, la opción y las fotos siguen igual | ALA-03 |
| Revisor | Toca el aviso con "›" | Abre REV-01 | ALA-03 |
| Agente | Una pendiente pasa a revisada o vencida, o aparece ya cerrada | Vibra y sale ALA-01. Si son varias, de a una, la más antigua primero | E2 · ALA-01 |
| Agente | Toca el aviso en el inicio, VER-01 o VER-02 | Abre VER-02 de esa consulta. "←" vuelve a VER-01 | E2 · versión base |
| Agente | Está en placa, cámara, rostro o aviso al 105 | Solo informa, sin "›". Se queda, y se puede tocar al volver al inicio | Versión base |

### 4 bis. Vibración del aviso (adenda 1, 2026-12-16)

**Aprobado por el humano vía PM, opción A.** Motivo: en el S23, las tres llamadas de `HapticFeedback` dependen de "Vibración al tocar" ("Interacciones táctiles") y ese teléfono la tenía apagada (`informes/TESTER-HU-12.md`, M-4). Es la alternativa que preveía el ADR-0022 §4.

| Caso | Salida esperada |
|---|---|
| Aviso con "Interacciones táctiles" encendida o apagada | El teléfono vibra una vez, corto |
| Teléfono en silencio, o "No molestar" que bloquee las notificaciones | No vibra. El aviso se ve igual |
| Vibración de notificaciones apagada, teléfono sin vibrador o error al vibrar | No vibra, no falla nada y el aviso se ve igual |

- **Permiso nuevo: `android.permission.VIBRATE`.** Android lo concede al instalar, sin preguntar. Es el único permiso que se agrega.
- Vibra como **notificación**, no como toque, alarma ni llamada. Así decide Android según los ajustes del usuario: la app no los lee, no los cambia y no los salta.
- Sin paquetes nuevos. No cambia `Dependencias.vibrar`, ni cuándo ni cuántas veces se vibra.
- **Si en el S23 no vibra con el ajuste apagado, se vuelve a la opción B:** se quita el permiso y este cambio, y se documenta que el ajuste tiene que estar encendido.

### 5. Sesión

| Caso | Salida esperada | Origen |
|---|---|---|
| Solo consultas automáticas | La sesión se cierra a los `inactividad_s`, con AUTH-03. No quedan casos, fotos, avisos ni número | E4 |
| Escribir o borrar en cualquier campo de texto, sin tocar otra cosa | Cuenta como actividad en la app y en el servidor. Se conserva lo escrito | E4 |
| La persona actúa durante una renovación automática | Esa actividad llega igual al servidor, sin esperar otro toque | DECISIÓN PROPUESTA 2 |

---

# Parte 3, opcional: VER-02 encima

> **No se hace en esta HU** (PM, 2026-12-16): rige la versión base que aprobó el humano y el alcance está congelado. Queda como mejora futura.

Se empieza solo si las partes 1 y 2 están en verde en el control del **lunes 21**. Va en un commit propio. El aviso del agente se puede tocar en cualquier pantalla, VER-02 se abre encima, y "←" y "atrás" vuelven a la pantalla anterior con la placa, el motivo o la comparación intactos. Lo de abajo no recibe toques, foco ni lector de pantalla, y la cámara se apaga. Durante una captura no se abre hasta que termine (ADR-0022 §5). Si no entra, queda la versión base.

---

## 6. APK

- Sale de una base que **ya incluya `despliegue-01-v3`**: sin M-19 la cámara no captura en *release*. El LEAD la integra con un merge local.
- Antes de publicarlo: `revisar_registradores_mlkit_apk.py` en verde, y placa, rostro y avisos probados en un teléfono con ese APK. La API y el APK los publica el PM.
- El APK ya instalado sigue funcionando con la API nueva.

## 7. Ajustes a contratos anteriores

**Aplicados el 2026-12-16** en CONTRATO-HU-01 v7 y CONTRATO-HU-06 v1.3.

| Contrato | Ajuste |
|---|---|
| **HU-01 §3, v7** | *Una solicitud o renovación con `X-Consulta-Automatica: 1` no cuenta como actividad; todo lo demás sigue igual* |
| **HU-01 §4, v7** | Cuenta como interacción un toque dentro de `Key('app-raiz')` *y escribir o borrar en un campo de texto* |
| **HU-06 §1 y §2, v1.3** | La consulta propia: §2 de este contrato |
| **HU-06 §5, v1.3 (C8)** | "Sin badges, sonidos ni notificaciones" pasa a: *sin sonidos ni notificaciones push; el número de pendientes y los avisos de HU-12 solo informan que hay trabajo o que un caso se cerró*. Sigue prohibida toda alerta o acción sobre la persona |

`AGENTS.md` no cambia: no hay carpetas nuevas.

## Nombres que no se negocian

| Tipo | Valor exacto |
|---|---|
| Cabecera | `X-Consulta-Automatica: 1` |
| `Dependencias.intervaloNovedades` | `Duration?`. `null` = apagado del todo, también la consulta al entrar, así las pruebas actuales no cambian. La app real usa 15 s (DECISIÓN PROPUESTA 3) |
| `Dependencias.vibrar` | `Future<void> Function()?`. `null` = no vibra (DECISIÓN PROPUESTA 3) |
| Textos | La tabla "Textos nuevos" del wireframe |
| Palabra prohibida | "identificado" |

## Qué prueba quién y dónde

| Parte | Quién | Dónde |
|---|---|---|
| 1 | TESTER | Compose local, con `SESION_INACTIVIDAD_S` corto. Para la consulta propia se cambia el rol del usuario en la base de prueba |
| 2 y 3 | TESTER | `flutter test`, con `MockClient` |
| Pantallas | UX | Capturas de pruebas, antes del veredicto |
| Vibración y flujo real | **Humano** | S23 y S26, con el APK de *release* |
| Regresión | TESTER | Una suite completa sobre el commit final |

**NO VERIFICADO hasta probarlo:** que la vibración funcione en el S23 y el S26. Hoy la app no vibra.

## Decisiones propuestas (no venían en la tarea)

| # | Decisión | Por qué |
|---|---|---|
| 1 | La consulta propia da `403` antes de mirar el estado | Si no, un `410` confirmaría que el caso existe |
| 2 | La actividad durante una renovación automática no se pierde | Hoy `_renovar()` sale sin hacer nada si ya hay otra en curso (`controlador_sesion.dart:371`). Se cerraría la sesión de alguien activo |
| 3 | Los dos bordes nuevos de la app | TESTER y DEV no se ven |

## Decisiones del humano (**aprobadas las cuatro el 2026-12-16**; la fecha en los teléfonos se reconfirma el lunes 21)

1. ¿Se aprueban juntos la HU-12, este contrato con los ajustes de §7, las partes del ADR-0022 que usa y la ✕ para cerrar los avisos?
2. ¿Se acepta la **versión base** del aviso del agente? Desde el inicio y "Mis verificaciones" abre el resultado; en placa, cámara y rostro solo informa y espera. Recomiendo aceptarla, porque evita cambiar la navegación a días del corte. La preferida de UX queda como parte 3. Si se acepta, el E2 de la HU tiene que decirlo.
3. ¿Se acepta que **quien solo espera pierda la sesión a los 10 minutos** y deje de recibir avisos? "¿Sigue ahí?" quedó postergado con la web. En la demo, el revisor tiene que tocar la pantalla de vez en cuando.
4. ¿Puede probar en los teléfonos el **martes 22**?

## Plan, con un solo DEV (DEV-A)

Las fechas son límites. Dependen de que el humano apruebe el jueves 17.

| Día | Qué | Quién |
|---|---|---|
| Jue 17 | Aprobación. Pruebas en rojo y parte 1 | Humano, TESTER, DEV-A |
| Vie 18 | Parte 2 y capturas al UX | DEV-A, TESTER, UX |
| Sáb 19 y dom 20 | Reserva | — |
| **Lun 21, control** | Partes 1 y 2 en verde. Se decide si entra la parte 3 | LEAD, PM |
| Mar 22 | APK de *release* en el S23 y el S26 | Humano, DEV-A |
| **Mié 23, corte** | Suite final y veredicto. Un solo PR a `main`, con DESPLIEGUE-01 y HU-12. Lo no probado no entra en la demo | TESTER, LEAD, PM |

Después del PR vienen el despliegue en el VPS, T4 y T5.

**Orden de recorte:** parte 3 · aviso al volver del segundo plano · aviso del agente · aviso del revisor. **No se recortan** la consulta propia ni, mientras haya consulta automática, la cabecera y el aviso de "no se está actualizando".

**Riesgo principal:** con un solo PR al final, si HU-12 se atrasa también se atrasan las correcciones de DESPLIEGUE-01. Si el lunes 21 no está en verde, se sube DESPLIEGUE-01 por separado, desde su rama (aprobado; el push se pide ese día).

## Changelog

| Versión | Fecha | Cambio | Motivo | Aprobado por |
|---|---|---|---|---|
| v1 (propuesta) | 2026-12-16 | Solo avisos en la app; recorta CONTRATO-HU-11 | PRD `f8204f4` | Humano (vía PM), 2026-12-16 |
| v1.1 | 2026-12-16 | §4 bis, vibración con el permiso `VIBRATE`, como notificación. Reemplaza a `HapticFeedback`, que dependía de "Interacciones táctiles" | En el S23 ese ajuste estaba apagado y el aviso no vibraba | Humano (vía PM), 2026-12-16 |
| v1.2 | 2026-12-16 | La parte 3 no se hace; queda como mejora futura | Alcance congelado | PM, sobre la versión base aprobada por el humano |
