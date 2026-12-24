# ENCARGO LEAD → DEV y TESTER — HU-13 Foto de referencia y guion automático de la placa

**Spec:** `docs/contratos/CONTRATO-HU-13.md` v1 (aprobado el 2026-12-17)
**También cambian:** CONTRATO-HU-03 v6, CONTRATO-HU-06 v1.4 y CONTRATO-HU-07 v11
**Historias:** `docs/hus/HU-13-foto-referencia-agente.md` y `docs/hus/HU-03-consultar-placa.md`, escenario 6
**Rama:** `hu-13`, worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu13`
**Control:** lunes 2026-12-21 · **Corte:** martes 2026-12-22

## Reglas para los dos

1. Solo tus rutas (`AGENTS.md`). En la app, las pruebas son `apps/movil/test/` e `integration_test/`, y son del TESTER. Commits con archivos explícitos: `git add -- <archivos>` y `git commit -m "..." -- <archivos>`. Prefijo `[DEV]` o `[TESTER]`, sin `Co-Authored-By`, sin push y sin merge.
2. El repositorio es público: nunca IP, dominio, claves ni fotos. Solo caras sintéticas.
3. Todo es local. Nadie entra al VPS ni usa los teléfonos sin mi aviso.
4. **Docker, solo con un turno del LEAD**, y siempre con un proyecto y volúmenes propios. Nunca los de `movil-buscador`.
5. Un comando por llamada: sin `;`, `&&`, `||`, tuberías ni variables delante.
6. Comparten worktree. No leas el trabajo del otro rol ni toques sus archivos. Lo que el contrato no diga se pregunta: `PREGUNTA <ROL>` al LEAD.
7. Avisos: `herdr agent prompt lead-mb "<aviso>"`.
8. **Los textos de VER-02 los revisa el UX el viernes 18.** La M-3 y la M-5 esperan mi aviso "textos fijados". Lo demás empieza ya.

## M-1 · DEV, parte A en la API — empieza ya

- Contrato §1 y §2, en `services/api/`. Reusa lo que ya trae la foto para el revisor; sus rutas no cambian.
- `REFERENCIA_VISTA` se registra después de tener la foto y antes de responder. Agrega el tipo al filtro de `GET /v1/bitacora`.
- Actualiza `contratos/api/openapi.json`. La app no se toca aquí, salvo la etiqueta de la bitácora.
- Sin migraciones ni paquetes nuevos.
- Aviso: `ESTADO DEV: HU-13 parte A API, <commit>`. Sigue con la M-2 sin esperar respuesta.

## M-2 · DEV, parte B, el guion

- Contrato §4 y §5. Va en **su propio commit**, sin nada de la parte A, para poder publicarla sola.
- La posición sale de `formato_placa.regex`. No la escribas fija.
- Ojo con el teclado de Samsung: mantiene el texto en composición y puede duplicar letras si se cambia mientras se escribe. Se prueba en el teléfono el martes 22.
- Aviso: `ESTADO DEV: HU-13 parte B, <commit>`.

## M-3 · DEV, parte A en la app — con mi aviso "textos fijados"

- Contrato §3. Ten presentes dos cosas: VER-02 se puede actualizar sola y eso **no** pide fotos; y una respuesta que llega tarde no puede mostrar la foto en otro caso ni después de salir.
- Al terminar, capturas con datos sintéticos **fuera** del repositorio, en `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU-13\`: un candidato antes y después de tocar, tres candidatos, error de la foto, error del código y el nombre, y PLA-01 con el guion puesto. Una de ellas con la letra del sistema al máximo.
- Informe en `informes/DEV-HU-13.md` y `ENTREGA DEV: HU-13, <commit>`.

## M-4 · TESTER, API y guion — empieza ya

- **API:** `services/api/tests/test_hu13_referencia.py`, con todos los casos de §1 y §2. Para dos o tres candidatos, agrega las filas en la base de prueba. Incluye la bitácora caída, la fuente caída, el orden de los rechazos y que las rutas del revisor sigan igual.
- **Guion:** en `apps/movil/test/`, con todos los casos de §4 y §5. Incluye escribir letra por letra, pegar, borrar el guion, corregir en medio, y un formato de prueba que admita dos posiciones.
- **El rojo se demuestra contra `2026ca1`**, en un worktree temporal tuyo: `git worktree add --detach C:\Willy\Trabajo\MININTER\Movil_Buscador-hu13-rojo 2026ca1`. Bórralo solo con mi aviso, porque también lo uso para el rojo de la API.
- Avisos: `ESTADO TESTER: HU-13 API escrita, <commit>` (el turno de Docker lo doy yo) y `ESTADO TESTER: guion en rojo, <commit, rojos y verdes>`.

## M-5 · TESTER, VER-02 — con mi aviso "textos fijados"

- `apps/movil/test/hu13_test.dart`, con los casos de §3. Incluye: sin tocar no se pide ninguna foto, tampoco con la actualización automática; una respuesta que llega tarde; y que la foto no queda en disco, caché ni almacén.
- Actualiza las pruebas que esperan el texto anterior de VER-02 confirmada y nómbralas en el informe. No cambies ninguna otra prueba existente.
- Informe en `informes/TESTER-HU-13.md` y `ENTREGA TESTER: HU-13, <commit>`.

## Cierre

UX conforme → suite completa, una sola vez y con mi orden → teléfonos el martes 22 → veredicto.

## Adenda 1 (2026-12-17): textos fijados

**Empiezan la M-3 (DEV, después de la M-1 y la M-2) y la M-5 (TESTER, después de la M-4).** Reemplaza la espera de la regla 8.

- Spec: CONTRATO-HU-13 **v1.1** §3 y `docs/ux/wireframes/HU-13-foto-referencia-agente.md` (`7dfd761`): textos, estados, foco y lector de pantalla. PLA-01: `docs/ux/wireframes/HU-03-consultar-placa.md`, "PLA-01 · guion".
- **"Sin datos":** rige el texto A13 de HU-09 tal cual. Hay una propuesta del UX para cambiarlo, sin decidir: si se acepta, lo aviso en otra adenda. Nadie se adelanta.
- A las capturas de la M-3 se suman "cargando foto" y una foto horizontal.
- Al recuperar "sin datos", revisa que "Ver foto de referencia" no quede justo donde estaba "Reintentar". Si pasa, anótalo en el informe con una captura; no lo cambies.

## Adenda 2 (2026-12-17)

**1. Para los dos: texto de "sin datos" en VER-02** (CONTRATO-HU-13 v1.2, CONTRATO-HU-09 v1.10). Reemplaza el segundo punto de la adenda 1.

- VER-02: "No se pudieron cargar los datos de la persona ni el aviso simulado al 105; intente nuevamente".
- PLA-05 sigue con el de A13. El resto de A13 no cambia en ninguna de las dos, incluida la etiqueta "Reintentar, aviso al 105 (simulado)".
- TESTER: actualiza la prueba de HU-09 que espere el texto anterior en VER-02, si la hay, y nómbrala en el informe.

**2. M-6 · DEV, validar la foto sin decodificarla entera** (revisión de `8a2fd87`). `fotoParaAgente` lee todos los píxeles de la imagen. Dos problemas: una foto que el revisor sí vio se puede rechazar si Java no soporta su color, y una foto de cámara ocupa decenas de MB en una API con memoria limitada.

- El contrato pide entregar **la misma foto que vio el revisor**. Basta con comprobar el estado, el tipo, que no esté vacía y que los primeros bytes correspondan a JPEG o PNG. Si después no abre, la app muestra el error de §3.
- Hazlo antes de la M-3, en un commit aparte, y avisa: `ESTADO DEV: HU-13 M-6, <commit>`. El resto de `8a2fd87` no cambia.

## Adenda 3 (2026-12-17): el guion mientras el teclado compone, y al pegar

Precisión de CONTRATO-HU-13 §4, para los dos. El contrato no cambia: "al completar la placa, el campo muestra `ABC-123`".

| Caso | Salida esperada |
|---|---|
| El teclado tiene el texto en composición (`composing` activo) y se escriben minúsculas | Se ven en mayúsculas en ese momento, como antes de HU-13 |
| El teclado tiene el texto en composición y se completa `ABC123` | `ABC-123` **en ese momento**, sin esperar a salir del campo ni a que el teclado termine |
| Borrar, con o sin composición | El guion no reaparece, y tampoco cuando la composición termina después de borrar |
| Pegar `ABC123` encima de un texto más largo, como `XYZ-987` | `ABC-123`: es un reemplazo, no un borrado |

- **M-7 · DEV.** Revisión de `6b7f718`: mientras hay composición el campo devuelve el texto sin tocarlo, y un reemplazo más corto se toma como borrado. Corrígelo en un commit aparte, solo de la parte B, **antes de seguir con la M-3**. Aviso: `ESTADO DEV: HU-13 M-7, <commit>`.
- **TESTER.** Suma estos casos a tus pruebas del guion, con `TextEditingValue` y su `composing`.
- En un teclado real sigue **NO VERIFICADO** hasta el martes 22, en el S23 y el S26.

## Adenda 4 (2026-12-17): las tres mejoras del UX

CONTRATO-HU-13 v1.3. Revisión del UX: `docs/ux/revisiones/HU-13.md` (`1f976e8`). Todo antes de la suite completa.

**M-8 · DEV**

1. Pausa de 500 ms de §3 v1.3, tras un "Reintentar" de "sin datos" que sale bien. Solo en VER-02. Mídela con un `Timer`, no con la hora del reloj, para que las pruebas la puedan adelantar. Los botones no se ven ni se anuncian desactivados, y el foco de A13 no cambia.
2. El borde gris de la foto se pinta por delante (`DecorationPosition.foreground`).
3. Dos capturas sintéticas en la misma carpeta: tres candidatos con una foto abierta, y "sin datos" recuperado con tres candidatos. Rehaz `03` y `08`, donde se ve el borde. No borres las demás.

Si el punto 1 se complica, detente y avísame antes de seguir. Aviso: `ESTADO DEV: HU-13 M-8, <commit>`.

**M-9 · TESTER**, en `hu13_test.dart`:

- Con uno, dos y tres candidatos, dos toques seguidos en el centro de "Reintentar" (el segundo, apenas aparecen los datos): ninguna petición de foto y AVI-01 no se abre, ni entonces ni pasados los 500 ms.
- Un toque dentro de los 500 ms en cada "Ver foto de referencia" y en "Avisar al 105 (simulado)": no hace nada. Pasados los 500 ms, funciona con un toque.
- En la primera carga no hay pausa: el toque funciona enseguida.

Aviso: `ESTADO TESTER: HU-13 M-9, <commit>`, con el rojo contra `0f12276`.

## Adenda 5 (2026-12-17): un reintento fallido no acorta la pausa

Revisión de `820c163`. El resto de la M-8 está bien.

`_cargar` arma el `Timer` también cuando el reintento falla, y no cancela el anterior. Si el siguiente reintento sale bien antes de 500 ms, el temporizador viejo corta la pausa nueva.

- **M-10 · DEV:** la pausa empieza solo cuando el reintento sale bien, y un temporizador anterior se cancela. Commit aparte. Aviso: `ESTADO DEV: HU-13 M-10, <commit>`.
- **TESTER:** un caso más en `hu13_test.dart`. Un reintento falla, el siguiente sale bien 200 ms después, y un toque 400 ms más tarde en "Ver foto de referencia" no pide la foto; pasados los 500 ms, sí. Aviso con el commit y el rojo contra `820c163`.

**RETIRADA (2026-12-17).** El DEV mostró que `820c163` ya cumple: si el reintento falla, `_cargar` sale antes de armar el `Timer`. Fue un error de lectura del LEAD. No hay M-10 y el código queda en `820c163`. Si el TESTER ya escribió el caso, se conserva como prueba en verde, sin rojo.

## Adenda 6 (2026-12-17): arbitraje de la suite completa de la API

Suite completa sobre `13e4924`: **454 verdes, 1 roja, 24 omitidas**. La roja es `test_contrato_openapi.py::test_contrato_rutas_vigentes`: el OpenAPI declara `/v1/consultas/{id}/referencia/{orden}` y la lista de la prueba no la tiene.

**Se apartó la prueba.** CONTRATO-HU-13 §1 define esa ruta con `GET`. **M-11 · TESTER:** agregarla a `RUTAS_VIGENTES` solo con `get`, citando el contrato. La comparación exacta no se afloja. Aviso: `ESTADO TESTER: HU-13 M-11, <commit>`. El LEAD corre el archivo.
