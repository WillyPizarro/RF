# CONTRATO — HU-13 Foto de referencia para el agente, y guion automático de la placa (HU-03)

**Tipo:** Feature
**Versión:** v1.3
**Estado:** **APROBADO por el humano (vía PM), 2026-12-17**, con las decisiones 1 a 5 y las respuestas de abajo · **v1.1:** textos y estados fijados por el UX (`7dfd761`), dentro de lo que permitía la v1 · **v1.2 aprobada (humano vía PM, 2026-12-17)**: texto de "sin datos" · **v1.3 (PM, 2026-12-17)**: pausa de 500 ms tras recuperar "sin datos"
**Origen:** encargo del PM del 2026-12-17 (el humano aprobó la funcionalidad, como excepción al alcance congelado) · `docs/hus/HU-13-foto-referencia-agente.md` · `docs/hus/HU-03-consultar-placa.md`, escenario 6
**Rama:** `hu-13`, desde `revisor-web` `da6aff6`. Worktree `Movil_Buscador-hu13`. **PR separado, después del despliegue de HU-12**
**Corte:** si el martes 2026-12-22 no está en verde, queda fuera de la entrega del 30

Son dos partes que no dependen entre sí: **A**, la foto, y **B**, el guion. Van en commits distintos, para poder sacar una sin la otra.

## Paquete de contexto

| Fuente | Por qué entra |
|---|---|
| HU-13, escenarios 1 a 7 · HU-03, escenario 6 | La historia |
| CONTRATO-HU-06 v1.3 §2 y §4 | Qué ve cada rol. Se ajusta en §6 |
| CONTRATO-HU-09 v1.9 §1.1 y §3 | El agente ya recibe el código y el nombre de **todos** los candidatos, solo si se confirmó |
| CONTRATO-HU-03 v5 §2, §6 y §7 | Formato de placa configurable y validación |
| CONTRATO-HU-12 §3 y §5 | El detalle se actualiza solo; qué cuenta como actividad |
| ADR-0003, ADR-0005, ADR-0008, ADR-0014 | Roles, registrar antes de responder, imágenes sin guardar, fallas de la fuente |

## Interfaz observable

Una ruta nueva de la API, un evento nuevo en la bitácora, VER-02 y PLA-01 en la app. **Sin tablas ni migraciones** y sin cambios en la pantalla del revisor.

---

# Parte A: foto de referencia

### 1. API

```text
GET /v1/consultas/{id}/referencia/{orden}   (agente) → image/jpeg o image/png
```

El código y el nombre **no** vienen en esta ruta: la app ya los recibe en `mensaje.candidatos` de `GET /v1/consultas/{id}/aviso-105`, que no cambia.

| Caso | Salida esperada | Origen |
|---|---|---|
| Consulta de rostro propia, revisión `decidida` con `confirmar` | `200` con la primera foto de la persona del candidato `orden`, la misma que vio el revisor. `Cache-Control: no-store` | E1 |
| Registro | **Cada** `200` deja **un** `REFERENCIA_VISTA` **antes** de responder (§2). Dos aperturas, dos registros | E1 · ADR-0005 |
| La bitácora no se puede escribir | `503 SERVICIO_NO_DISPONIBLE`, sin ningún byte de la foto | E4 |
| Descartada, no concluyente, pendiente o vencida; o consulta de placa | `409 REFERENCIA_NO_HABILITADA` "Esta consulta no permite ver la foto de referencia", sin registro | E2 · DECISIÓN PROPUESTA 1 |
| Consulta de otro agente, inexistente o `{id}` que no es UUID | `404 CONSULTA_NO_ENCONTRADA`, sin registro | E3 · CONTRATO-HU-06 §4 |
| `{orden}` que no es de un candidato de esa consulta | `404 CANDIDATO_NO_ENCONTRADO`, sin registro | CONTRATO-HU-06 §2 |
| `revisor` o `supervisor` | `403 SIN_PERMISO` y `ACCESO_DENEGADO` | E3 |
| La fuente falla, no tiene la foto o responde otra cosa | `503 FUENTE_NO_DISPONIBLE` y `ERROR_FUENTE` (`fuente = "requisitorias-personas"`), **sin** `REFERENCIA_VISTA` | E4 · igual que en REV-02 |
| Varios motivos de rechazo a la vez | Se mira en este orden: rol, consulta, estado, `orden` | DECISIÓN PROPUESTA 1 |
| Logs | Ningún log de `api` ni de `proxy` contiene la imagen ni el identificador de la persona | ADR-0014 |
| Lo que no cambia | La captura se borra al decidir. Ninguna ruta la entrega después. Las rutas del revisor responden igual | E5, E6 · regla 5 |

### 2. Bitácora

`REFERENCIA_VISTA` lleva usuario (el agente), rol, hora, `consulta_id` y `parametros = {"orden": N}`. `motivo`, `resultado`, `score` y `captura_id` van en `null`. Nunca lleva la foto, el código, el nombre ni el identificador de la persona.

Ver solo el código y el nombre al abrir el detalle **no** genera `REFERENCIA_VISTA` ni otro registro, como hoy en la vista previa de HU-09.

`GET /v1/bitacora?tipo=REFERENCIA_VISTA` lo filtra. En BIT-01, en su filtro y en BIT-02 la etiqueta es **"Foto de referencia vista por el agente"**.

### 3. App: VER-02

**v1.1:** los textos, estados, orden, foco y anuncios del lector son los de `docs/ux/wireframes/HU-13-foto-referencia-agente.md` (`7dfd761`). Para "sin datos" manda el texto de la v1.2, abajo. Agrega "Cargando foto de referencia…" y el rótulo "Foto de referencia", y precisa que abrir AVI-01 también suelta la foto.

| Caso | Salida esperada | Origen |
|---|---|---|
| Confirmada | En lugar de "Revisión: coincidencia confirmada por el revisor": **"Posible coincidencia confirmada por el revisor. Verifique la identidad con el DNI antes de actuar."** Se ve siempre, aunque falle todo lo demás | E1, E4 · DECISIÓN PROPUESTA 2 |
| Un candidato | Código de requisitoria, nombre y botón **"Ver foto de referencia"** | E1 |
| Tocar el botón | Pide la foto y la muestra en ese lugar. Mientras carga, el botón no se puede volver a tocar | E1 · DECISIÓN PROPUESTA 3 |
| Nadie toca | No se pide ninguna foto. Vale también si VER-02 se actualiza solo (HU-12) | DECISIÓN PROPUESTA 3 |
| Dos o tres candidatos | Todos, en su orden, con "Candidato n de N", código, nombre y su propio botón. Antes de ellos: **"Hay varias posibles coincidencias. El revisor no señaló cuál."** Ninguno destacado | E7 · respuesta 1 |
| Falla la foto: red, más de 15 s, estado distinto de `200` o imagen que no abre | "No se pudo cargar la foto de referencia; intente nuevamente" y "Reintentar", solo en ese candidato. Nunca la foto de otro ni un resultado negativo | E4 · regla 7 |
| `401` y `403` | Como en el resto de la app | CONTRATO-HU-01, HU-02 |
| Falla la carga del código y el nombre | Sin botón de foto: una foto nunca sale sin saber de quién es. Queda el bloque de HU-09 (A13) con su "Reintentar", que recupera las dos cosas. **v1.2:** en VER-02 el texto es **"No se pudieron cargar los datos de la persona ni el aviso simulado al 105; intente nuevamente"** | DECISIÓN PROPUESTA 4 |
| **(v1.3)** "Reintentar" de "sin datos" sale bien | Durante los **500 ms** siguientes a que aparecen, "Ver foto de referencia" (todos los candidatos) y "Avisar al 105 (simulado)" ignoran los toques: no piden la foto, no registran nada y no abren AVI-01. Se ven igual que siempre y no se mueven. Después funcionan normal, y un toque ignorado no se ejecuta más tarde. No rige en la primera carga, en la actualización automática de HU-12 ni en PLA-05 | UX `1f976e8`, MEJORA 1; decisión 3: cada registro es una apertura querida |
| El aviso al 105 ya se registró | La foto, el código y el nombre se siguen viendo | CONTRATO-HU-09 §1.1 |
| Sin confirmar | VER-02 igual que hoy, sin ninguna señal de que haya una persona | E2 |
| Salir de VER-02, cerrar la sesión o que venza | La foto se suelta. Vivió solo en memoria: ni en disco, ni en caché, ni en el almacén seguro | BA · ADR-0008 |
| Lector de pantalla | La foto se anuncia como "Foto de referencia", con el código | DECISIÓN PROPUESTA 2 |

La app nueva con la API anterior no se rompe: la foto da error con "Reintentar". La app anterior funciona igual con la API nueva.

---

# Parte B: guion automático de la placa

### 4. Cuándo se pone

La app usa `formato_placa.regex` de `GET /v1/motivos`, como hoy. No fija la posición en el código.

**Regla:** si el texto no tiene guion y hay **una sola** posición donde ponerlo para cumplir el formato, lo pone. Si no hay ninguna, o hay más de una, no toca nada.

**Con el formato vigente no hay ambigüedad.** Hay un solo formato, `^[A-Z0-9]{3}-[0-9]{3}$`, y el guion siempre va después del tercer carácter. Si el MININTER agrega formatos (PA #20) y un texto admite dos posiciones, la persona escribe el guion.

| Caso en PLA-01 | Resultado | Origen |
|---|---|---|
| Escribir `ABC123`, letra por letra o pegado, en mayúsculas o minúsculas | Al completar la placa, el campo muestra `ABC-123`, con el cursor en el mismo punto del texto | HU-03 E6 |
| Escribir `ABC-123` | `ABC-123`: no se duplica | HU-03 E6 |
| `ABC12`, `ABCDEF`, `ABC1234` pegado | Sin cambios. Al consultar, PLA-03 como hoy y no se envía nada | HU-03 E6 · regla 7 |
| Borrar o cambiar caracteres, también el guion | Se puede. El guion **no reaparece mientras se borra** | HU-03 E6 |
| "Consultar" con `ABC123` en el campo (por haber borrado el guion) | Se completa, el campo muestra `ABC-123` y se envía `ABC-123` | DECISIÓN PROPUESTA 5 |
| Formato que la app no puede interpretar | No pone el guion; valida la API, como hoy | CONTRATO-HU-03 §7 |
| Teclado Samsung en el S23 y el S26 | No duplica, pierde ni cambia de lugar ningún carácter | Riesgo conocido: se prueba en el teléfono |
| Escribir en el campo | Sigue contando como actividad | CONTRATO-HU-12 §5 |

### 5. Lo que no cambia

- **La API:** `POST /v1/consultas/placa` con `ABC123` sigue dando `422 PLACA_FORMATO_INVALIDO`.
- **La cámara:** la lectura, su confirmación y lo que llega al campo son iguales a CONTRATO-HU-04.

**Riesgo aceptado (BA):** si en la realidad existe la placa `AB-1234`, que hoy se rechaza, quien escriba `AB1234` verá `AB1-234`, que es otra placa. La ve en el campo antes de consultar y en el resultado.

---

## 6. Ajustes a contratos anteriores

**Aplicados el 2026-12-17.**

| Contrato | Ajuste |
|---|---|
| **HU-06 v1.4** (conflicto C10) | §4: el agente no recibe score ni captura. *Excepción: tras "Confirmar coincidencia", el agente que consultó ve la foto de referencia.* §5: texto de VER-02 confirmada. §2, las rutas del revisor, no cambia |
| **HU-07 v11** | Evento `REFERENCIA_VISTA` y su etiqueta |
| **HU-03 v6** | §6: guion automático en PLA-01 |

El ARCH anota después el evento en `TECH-DESIGN.md` y la excepción en el ADR-0008. No frena la construcción.

## Nombres que no se negocian

| Tipo | Valor exacto |
|---|---|
| Ruta | `GET /v1/consultas/{id}/referencia/{orden}`, también en `contratos/api/openapi.json` |
| Códigos | `409 REFERENCIA_NO_HABILITADA` (nuevo) · `404 CONSULTA_NO_ENCONTRADA` · `404 CANDIDATO_NO_ENCONTRADO` · `403 SIN_PERMISO` · `503 FUENTE_NO_DISPONIBLE` · `503 SERVICIO_NO_DISPONIBLE` |
| Evento | `REFERENCIA_VISTA` |
| Textos | Los entrecomillados de §2 y §3. El UX puede ajustarlos **antes** de que empiecen las pruebas |
| Palabra prohibida | "identificado" |

## Rutas de cada rol

Las de `AGENTS.md`. En la app, las pruebas van en `apps/movil/test/` (CONTRATO-MIGRACION-FLUTTER).

## Qué prueba quién y dónde

| Parte | Quién | Dónde |
|---|---|---|
| A, API y bitácora | TESTER | Compose local, con proyecto y volúmenes propios |
| A y B, app | TESTER | `flutter test`, con `MockClient`. También actualiza las pruebas que esperan el texto anterior de VER-02 |
| VER-02 y PLA-01 | UX | Capturas, antes de la suite final |
| A en un teléfono | Humano y DEV | **S23, APK de depuración, API local por cable** y caras sintéticas en el monitor |
| B en un teléfono | Humano | S23 y S26, con el APK de *release* |
| A con el APK de *release* | Humano | S26, **recién después de desplegar la API**, el miércoles 23 |

El APK de *release* solo habla con el VPS, y el VPS no tendrá la ruta nueva hasta el despliegue. Por eso el martes la foto se prueba en el S23 con la API local. En el S26 no entra nada de depuración.

## Decisiones propuestas (no venían en la tarea; **aprobadas las cinco**)

| # | Decisión | Por qué |
|---|---|---|
| 1 | `409 REFERENCIA_NO_HABILITADA` y el orden de los rechazos | Mismo criterio que `AVISO_NO_HABILITADO` |
| 2 | El texto nuevo **reemplaza** al de VER-02 confirmada (C11). Etiquetas y textos menores | Dos frases distintas para el mismo hecho confunden. El UX los revisa |
| 3 | La foto se abre **con un toque**, no sola | VER-02 se actualiza solo: sin toque habría registros de aperturas que nadie hizo. Además, la foto no queda a la vista de terceros |
| 4 | Sin código y nombre no se ofrece la foto | Se evita atribuirla a otra persona |
| 5 | "Consultar" también completa el guion | Si no, `ABC123` daría error según cómo se haya escrito |

## Respuestas del humano (2026-12-17, vía PM)

1. Sí: el agente ve a todos los candidatos, con "El revisor no señaló cuál".
2. Sí: la foto se abre con un toque.
3. Sí: el humano **confirma** que el consentimiento firmado de P2 cubre que su foto salga en el teléfono del agente, con código y nombre ficticios. `SIM-P-0020` se queda en la galería del VPS.
4. Sí: sin plazo en el prototipo.
5. Aprobado todo. El texto del DNI reemplaza al anterior.

## Preguntas que se hicieron al humano (v1)

1. **Dos o tres candidatos.** El revisor confirma la consulta, no a una persona. ¿El agente ve a todos? **Recomiendo que sí:** ya ve el código y el nombre de todos en el aviso al 105, y no cambia la pantalla del revisor. La desventaja es que verá fotos de personas que el revisor quizá no reconoció. Que el revisor señale a una cambia HU-06, la base y su pantalla, y no entra antes del 23.
2. **Un toque para ver la foto** (decisión 3). ¿Se acepta, en vez de que salga sola al abrir el detalle?
3. **Consentimiento de P2 (`SIM-P-0020`).** Su foto real saldría en el teléfono del agente, junto a un código de requisitoria y un nombre ficticios. ¿Su consentimiento firmado lo cubre? **NO VERIFICADO.** Mientras no se confirme, no se publica esta parte en el VPS con esa foto en la galería.
4. **Sin plazo.** El agente podría ver la foto de cualquier consulta suya confirmada, también de las antiguas, y cada apertura queda registrada. ¿Se acepta para el prototipo? Recomiendo que sí, y anotar el plazo y la opinión legal (C12) como brechas para producción.
5. ¿Se aprueban la HU-13, el escenario 6 de HU-03, este contrato con los ajustes de §6 y las decisiones 1 a 5?

## Plan

Las fechas son límites. Suponen que la aprobación llega **el viernes 18 antes del mediodía**.

| Día | Qué | Quién |
|---|---|---|
| **Vie 18** | Aprobación. El UX fija los textos. Pruebas en rojo y código de A (API) y de B. Aparte, sin mezclar: el OK y el despliegue de HU-12 | Humano, UX, TESTER, DEV, PM |
| **Sáb 19** | A en la app. Verde de lo tocado y capturas para el UX | DEV, TESTER |
| **Dom 20** | Reserva | — |
| **Lun 21** | Control: A y B en verde y UX conforme. Se integra en `hu-13` el `main` con HU-12. Suite completa de la API y de la app, y APK | LEAD, UX, TESTER, DEV |
| **Mar 22, corte** | Teléfonos: A en el S23 (API local) y B en el S23 y el S26. Veredicto. **Lo que no esté verde queda fuera** | Humano, DEV, LEAD |
| **Mié 23** | Con un OK aparte del humano: PR, merge sin squash, despliegue de la API, foto en el S26 con el APK de *release* y, si está bien, se publica ese mismo APK | Humano, PM |

- **Orden de recorte:** primero se quita A completa, app y API. B puede ir sola.
- **Vuelta atrás:** el commit de `main` con HU-12. Sin migraciones que deshacer.
- **Dependencia:** si HU-12 no está desplegada el lunes 21, HU-13 no se publica el 23. HU-12 tiene prioridad en todo choque de turnos.
- El miércoles 23 no queda margen: si la foto falla en el S26, no se publica el APK y la API nueva puede quedarse, porque el APK de HU-12 funciona igual con ella.

## Fuera del contrato

- Del DEV: cómo se detecta el guion, cómo se comparte la carga del código y el nombre, y el diseño interno.
- No entra: mostrar la captura, la foto antes de la decisión, descargarla o compartirla, bloquear capturas de pantalla, ni cambios en REV-01 a REV-04.

## Changelog

| Versión | Fecha | Cambio | Motivo | Aprobado por |
|---|---|---|---|---|
| v1 | 2026-12-17 | Versión inicial | Encargo del PM | Humano (vía PM), 2026-12-17 |
| v1.1 | 2026-12-17 | §3: textos, estados y accesibilidad de VER-02 fijados por el UX | La v1 lo dejaba al UX antes de las pruebas | LEAD, informado al PM |
| v1.2 | 2026-12-17 | §3: texto de "sin datos" en VER-02 | El de A13 no decía que faltaban los datos de la persona (UX, `7dfd761`) | Humano (vía PM), 2026-12-17 |
| v1.3 | 2026-12-17 | §3: los botones que aparecen tras recuperar "sin datos" ignoran los toques 500 ms | Con 2 o 3 candidatos, un doble toque dejaba un `REFERENCIA_VISTA` que nadie quiso (UX, `1f976e8`) | PM, 2026-12-17: no cambia textos ni alcance |
