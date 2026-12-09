# DEV-B — HU-09 en Java (M-10)

Rama `hu-09-java`, worktree `Movil_Buscador-hu09java`. Contrato: `docs/contratos/CONTRATO-HU-09.md` v1.4
(§1, §2, §8.1); encargo: `docs/contratos/ENCARGO-HU-09.md` M-10, puntos de DEV-B. Sin push.

**V5: no.** No hay migración nueva, y `flyway_schema_history` de devb sigue con 4 versiones.

## Qué se construyó

| Archivo | Cambio |
|---|---|
| `src/main/java/.../aviso/AvisoControlador.java` (nuevo) | `GET` y `POST /v1/consultas/{id}/aviso-105` |
| `src/main/java/.../revision/FuentePersonas.java` | `persona(id)`: `GET /personas/{id}` con validación estricta de lo que usa el aviso |
| `src/main/java/.../web/Rutas.java` | dos rutas, GET y POST, en ese orden |
| `src/main/java/.../bitacora/BitacoraControlador.java` | el filtro `tipo` admite `AVISO_105_SIMULADO` (como el enum de `openapi.json`) |
| `src/test/java/.../aviso/AvisoReglasTest.java` (nuevo) | qué consulta está habilitada; cuerpo estricto |
| `src/test/java/.../revision/FuentePersonasAvisoTest.java` (nuevo) | persona válida y nueve respuestas fuera de contrato |
| `diferencial/aviso.py` (nuevo) | prueba en vivo de §1 y §2 en devb (herramienta propia, no cuenta para el veredicto) |
| `diferencial/doble/doble.py` | el doble devuelve el esquema `Persona` completo y sintético (antes solo `foto_ids` y `persona_id`) |

`contratos/api/openapi.json` no se tocó: ya trae las dos operaciones y Java lo sirve tal cual.

## Decisiones de diseño (lo que el contrato deja a DEV-B)

1. **El aviso registrado es el evento de bitácora.**
   - "Hay aviso" significa que existe un `AVISO_105_SIMULADO` con ese `consulta_id`. `registrado_en` es su `ocurrido_en`, en segundos UTC con `Z`, igual que `consultado_en`.
   - No hay tabla nueva, así que tampoco V5.
   - Si la bitácora no se puede escribir, no queda aviso (E8). El contrato lo exige y aquí se cumple por construcción.
2. **Un aviso por consulta.**
   - El POST abre una transacción y bloquea la fila de la consulta del agente con `SELECT … FOR UPDATE`. `api_app` ya tiene UPDATE sobre `consulta`, así que no hace falta otro permiso.
   - Después mira si ya hay aviso, luego si la consulta está habilitada, y por último inserta el evento.
   - Dos POST a la vez quedan en serie: el segundo espera el commit del primero y ve su evento → 409 `AVISO_YA_REGISTRADO`.
   - El aviso no cambia el estado de la consulta ni el de la revisión: el `FOR UPDATE` solo bloquea la fila.
3. **Habilitada** (§1):
   - placa: `con_requisitoria` y `completada`;
   - rostro: revisión `decidida` con `confirmar`.
   - Con aviso ya registrado, el GET da `habilitado:false`, el `registrado_en` y el mismo `mensaje`.
4. **Fuente de personas (GET de rostro).**
   - Una llamada a `GET /personas/{persona_ref_id}` por candidato, en orden y sin reintento. Ocurre fuera de la transacción y solo en el GET; el POST no llama a nada externo.
   - Errores:
     - transporte, tiempo agotado o cualquier estado que no sea 2xx (incluido 404 `PERSONA_NO_REGISTRADA`) → 503 `FUENTE_NO_DISPONIBLE`;
     - 2xx fuera del esquema → 502 `FUENTE_RESPUESTA_INVALIDA`. Cuenta como fuera del esquema: no es JSON u objeto, `persona_id` distinto del pedido, `nombres`, `apellidos` o `requisitoria.codigo` ausentes o vacíos, o `es_sintetico` que no es `true`.
   - Nunca sale un mensaje a medias, y el GET no escribe nada en la bitácora (tampoco `ERROR_FUENTE`).
   - `nombre` = `nombres + " " + apellidos`. De la fuente no sale nada más: ni score, ni `persona_ref_id`, ni documento, ni foto.
5. **Orden de las validaciones del POST.** El contrato no lo fija; elegí el mismo de `POST /v1/consultas/placa`, que es el de FastAPI:
   1. JSON roto → 422, antes de la sesión;
   2. sesión y rol → 401/403 con `ACCESO_DENEGADO`;
   3. forma del cuerpo → 422;
   4. `{id}` → 404;
   5. 409.

   Así, un agente que manda un cuerpo inválido a una consulta ajena recibe 422, no 404. Si el LEAD o el TESTER esperan otro orden, se cambia en una línea.
6. **Cuerpo estricto.** Solo `{"ubicacion_disponible": true|false}`.
   - Cualquier otro campo (incluidas coordenadas) da 422 `SOLICITUD_INVALIDA`.
   - También dan 422: un texto, un número, null, que falte, una lista, un cuerpo vacío o la falta de `Content-Type` JSON.
7. **405.** Como en FastAPI con `@get` y `@post` sobre el mismo camino, son dos rutas: un PUT da 405 `METODO_NO_PERMITIDO` con `Allow: GET`. La API en Python de `hu-09` no tiene esta ruta, así que no hay referencia viva.
8. **El `{id}`** acepta las formas UUID de V15 (mayúsculas, sin guiones, con llaves, `urn:uuid:`) y responde con el id canónico. Lo que no es UUID da 404.

## Resultados

Docker Desktop, entorno aislado `devb` (`compose-aislado.yml` + override propio con `devb-api-py:ref`), imagen construida desde este worktree. No usé el compose del proyecto, ni `--integracion`, ni adb.

| Prueba | Resultado |
|---|---|
| `mvn test` | **18/0** (13 de antes + 5 nuevas) |
| `aviso.py` (§1 y §2 en vivo) | **50 ok / 0 fallas** |
| `aviso.py e8` (REVOKE INSERT de bitácora a `api_app` en la base aislada, luego GRANT) | **3/0**: 503 `SERVICIO_NO_DISPONIBLE`, sin aviso, y con el permiso devuelto el aviso se registra |
| escritura vs Python | **109/109 iguales** |
| rostro vs Python | **139/139 iguales** (con el doble ampliado) |
| rutas vs Python | **94/96**. Las 2 distintas son las conocidas: orden del `Allow` de `/openapi.json`, un set en Python. En una corrida anterior salió 96/96 |

Lo que cubre `aviso.py`:
- placa habilitada: GET con cuerpo exacto; el GET no registra nada;
- **dos POST a la vez → exactamente un 201 y un 409 `AVISO_YA_REGISTRADO`**, con un solo evento;
- el evento:
  - `parametros` = `{"ubicacion_disponible", "tipo"}`, sin coordenadas;
  - usuario agente1, rol agente;
  - motivo, resultado, score y captura null;
  - con traza;
- GET posterior con `habilitado:false` y el `registrado_en` del 201; tercer POST → 409;
- placa sin requisitoria → GET `mensaje:null` y POST 409 `AVISO_NO_HABILITADO`;
- los diez cuerpos inválidos → 422 sin evento; `false` registrado;
- revisor y supervisor → 403 con `ACCESO_DENEGADO`;
- agente2 sobre una consulta ajena, un id que no es UUID y un UUID inexistente → 404; las formas V15 → 200;
- sin sesión → 401; PUT → 405 con `Allow: GET`;
- rostro confirmado: candidatos en orden con código y nombre, sin score; POST con `tipo: rostro`;
- rostro descartado, no concluyente o pendiente → no habilitado;
- fuente con 500 → 503; lista o sin campos → 502, sin `ERROR_FUENTE` y sin aviso;
- `GET /v1/bitacora?tipo=AVISO_105_SIMULADO` → 200 sin coordenadas;
- `X-Id-Traza` y `Cache-Control: no-store` en las respuestas revisadas.

## Límites y avisos

- La suite que cuenta para el veredicto es la del TESTER. No la leí (`services/api/tests/`) ni leí `apps/movil/`.
- La API en Python de `hu-09` no tiene `aviso-105` (404). Correr la suite de HU-09 contra Python dará rojo por diseño; contra Java es el caso de esta rama.
- El cambio del doble (`doble.py`) solo agrega campos a `/personas/{id}`. La foto de referencia solo lee `foto_ids`, y el diferencial de rostro sigue 139/139.
- En el worktree compartido hay un cambio sin commitear en `apps/movil/test/hu09_test.dart` que no es mío. No lo toqué ni lo incluyo.
- El log de diagnóstico de 401 (M-14) sigue OFF por defecto.
- devb quedó bajado (`down` sin `-v`).
