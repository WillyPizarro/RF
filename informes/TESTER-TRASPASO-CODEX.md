# TRASPASO TESTER → CODEX (10-dic-2026)

Decisión del humano, comunicada por el LEAD el 10-dic: desde ahora el rol TESTER lo asume CODEX. Este archivo es lo único que hace falta leer, además de `AGENTS.md`, el playbook del TESTER (`.claude/skills/init-agent/references/PLAYBOOK-TESTER.md`), `docs/contratos/CONTRATO-HU-09.md` v1.4, `docs/contratos/ENCARGO-HU-09.md` (M-10 y M-11 con sus adendas) y el guion `informes/DEV-HU-09-SESION-S23.md`. **No tiene secretos ni claves, y no debe tenerlos.**

## ESTADO 15-dic-2026 (cierre de HU-09)

- **Commits TESTER en `hu-09-java`.** `d74f597` valida `ocurrido_en` por separado en `unAviso`, `f38d7bd` corrige la precondición de permiso de IT.1d, `fa92157` verifica la ausencia de «PA 24», `b7f39ef` registra la sesión del S23, `3bc96e3` cubre las etiquetas de resultados de rostro y `d002df0` verifica los cinco motivos del catálogo en BIT-02.
- **HU-09 cerrada.** Veredicto del LEAD en `e67daf0`, verde con puntos **NO VERIFICADO**. El LEAD ejecutó una vez la suite sobre `2060596` y obtuvo **806 verdes, 0 rojos y 34 omitidas**, con análisis de Flutter limpio. [Veredicto de HU-09](VEREDICTO-HU-09.md)
- **Nada a medias y sin encargo activo.** El siguiente trabajo es el corte de la API Java en `hu-09-java`, según CONTRATO-API-JAVA v1.12 §7.1 y ENCARGO-API-JAVA M-18 paso 3. El TESTER empieza solo con el aviso del LEAD. [Contrato](../docs/contratos/CONTRATO-API-JAVA.md) · [Encargo](../docs/contratos/ENCARGO-API-JAVA.md)

## 1. A medias

**Nada.** Todo lo entregado está commiteado y aceptado por el LEAD. El árbol de `hu-09-java` quedó limpio. No hay compose arriba que sea del TESTER.

## 2. Ramas y worktrees

| Worktree | Rama | Para qué |
|---|---|---|
| `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09java` | `hu-09-java` (= `hu-09` + merge local de `api-java`; **sin push**) | HU-09 en Java. Es el trabajo actual |
| `C:\Willy\Trabajo\MININTER\Movil_Buscador-java` | `api-java` | Reescritura de la API en Java (ENCARGO-API-JAVA, M-10 a M-17). Cerrado y aceptado; sin encargo abierto |

Reglas:
- Commits con `[TESTER]`, solo con archivos de las rutas del TESTER (`AGENTS.md`).
- `git add` y `git commit -- <archivos>` siempre con los archivos explícitos: los worktrees se comparten con DEV-A, DEV-B y el LEAD.
- Nunca push ni merge: eso lo decide el humano.

## 3. Últimos commits del TESTER y su estado

| Commit | Rama | Qué | Estado |
|---|---|---|---|
| `238e338` | hu-09-java | M-11: verificación del guion `900e1a1`. BLOQUEA por la falta de `--no-uninstall` en IT.1a a IT.1d; plan B de R1.4 | Aceptado (adenda 4). DEV-A lo corrigió en `e95b6d9`, y se verificó: guion OK (adenda 5) |
| `6a9232b` | hu-09-java | `RUTAS_VIGENTES` con `/v1/consultas/{id}/aviso-105` get/post, más el informe del turno | Aceptado. El rojo se arbitró como "se apartó la prueba" (adenda 5 M-10) |
| `b7b0eb7` | hu-09-java | Verificación del guion M-10; 3 avisos de analyze limpios en `test/hu09_test.dart` | Aceptado |
| `c1bc8c9` | hu-09-java | `test_hu09_aviso_105.py` (35 pruebas, solo con `--api-java`), `integration_test` A4 a A7 y `soporte_hu09.dart`, informe | Aceptado |
| `5573068` y anteriores | api-java | API-JAVA M-11 a M-17: `test_aislamiento`, carga T3, N10, suites `--api-java` | Aceptados. El último: 358/0/23 |

**Resultados vigentes de HU-09** (turno del 9-dic, compose de `-hu09java` con Java):
- `test_hu09_aviso_105.py`: 35/35.
- Suite api `--api-java --integracion`: 416 recogidas, 392/1/23. El rojo ya está arreglado en `6a9232b`, y `test_contrato_openapi.py` dio 4/4.
- `flutter test`: 241/241.
- Control previo de A13: con `error_500`, 503 inmediato; con `latencia` de 5000 ms, 503 en ~3 s (`FUENTE_TIMEOUT_S`).

Todo está en `informes/TESTER-HU-09.md`.

## 4. NO VERIFICADO abierto

- **HU-09, `integration_test` A4 a A7:** escritas y sin correr nunca. Se corren en el S23 el sábado.
- **`pm set-permission-flags` y `clear-permission-flags` en el S23** (IT.1d, A6). Si el teléfono los rechaza, IT.1d queda NO HECHO y lo cubren P3 y P4 a mano.
- **Plan B:** la caja del rostro sale de YuNet, no de ML Kit, así que el recorte puede no ser idéntico al de la app y el motor puede no dar `candidato`.
- **"La API no contacta nada fuera del sistema"** (§1.2): no tiene prueba de caja negra. Se mira con PCAPdroid en el S23, como P9.
- **FUSED_PROVIDER** y si la ubicación pasa por Google (ADR-0016): va al ARCH. Se mide en F1 y F2 del guion.
- **TalkBack** en A13 y A15, el foco de ⓘ y ←: se mira en el S23 (UX).
- **0.6 del guion:** si aparecen `FOREGROUND_SERVICE` o `GeolocatorLocationService`, se anota. Solo `ACCESS_BACKGROUND_LOCATION` es ROJO del contrato.
- **Suite api completa `--api-java`:** se repite **una sola vez después del S23 y de UX**, con el aviso del LEAD. Se espera 393/0/23.
- **API-JAVA:** la causa de los 3×401 originales sigue NO VERIFICADA. Se mitigó con V27 (5 s de margen en iat/nbf) y la prueba N10.
- **Hallazgo pendiente:** `pruebas/carga/estado_carga.py` usa python dentro del contenedor `api`, y la imagen Java no lo tiene. Hay que adaptarlo antes del corte, no ahora. Lo dice `informes/TESTER-CARGA.md`.

## 5. Rutas fuera del repo (solo referencia; no copiar nada de ahí al repositorio)

| Ruta | Qué hay |
|---|---|
| `C:\Willy\Trabajo\MININTER\venv-pruebas` | venv de las pruebas: pytest 9.2.0, locust 2.47, Pillow, OpenCV |
| `C:\Programas_Portables\flutter_3.50.1\flutter\bin\flutter.bat` | SDK de Flutter. Desde Git Bash, con `cmd //c "…flutter.bat …"` |
| `C:\Willy\Trabajo\MININTER\pruebas-rostros\dispositivo\` | Imágenes sintéticas SFHQ de los recorridos (`r1_*`, `r2_*`, `r3_*`). Ninguna es de una persona real |
| `C:\Willy\Trabajo\MININTER\pruebas-rostros\modelos\` | Modelo YuNet `face_detection_yunet_2026may.onnx` |
| `C:\Willy\Trabajo\MININTER\pruebas-rostros\carga\medida-java-2026-12-09\` | Resultados de la carga T3 contra Java |
| `C:\Users\Willy\AppData\Local\Temp\claude\s\586177247286\scratchpad\` | Scratchpad de la sesión de Claude: `m10\`, `m11\` (API-JAVA), `hu09\` (logs y junitxml del turno del 9-dic) y **`planb\`** (§6.3). **Un reinicio o una limpieza lo puede borrar**: si `planb\` ya no está, se rehace con §6.3 |
| `C:\Willy\Trabajo\MININTER\Movil_Buscador_apk\HU-09\`, `Movil_Buscador_capturas\HU09\`, `flutter-capturas\red\hu09\` | Del DEV-A en la sesión: el APK, el registro y el pcap. El TESTER los lee, no los escribe |

## 6. Entorno y comandos clave

- **Compose:** lo levanta, recrea, restaura y detiene **solo el LEAD**. Uno solo arriba a la vez. Para HU-09 es el de `-hu09java` con el *override* `services/api-java/docker-compose.java.yml`, `db` sobre `datos-bd-java` y `docker-compose.fotos.yml` para el motor real. El archivo `infra/.env` lo pone y lo quita el LEAD en cada turno. **El TESTER no lo lee a mano ni lo imprime**: el arnés lo lee solo. Nunca `down`, `down -v`, `volume rm` ni `prune`.
- **Sin turno, nada de contenedores ni `--integracion`.** Nunca `-l`/`--showlocals` en pytest, para que no salga un secreto en un traceback. Nunca `flutter test -v`.
- **Desde Git Bash, `MSYS_NO_PATHCONV=1`** y rutas `C:/…` para python.

### 6.1 Suite api contra Java (siempre en segundo plano; tarda ~26 min; no cortarla, porque deja la api con una config de prueba)
```
cd C:/Willy/Trabajo/MININTER/Movil_Buscador-hu09java
MSYS_NO_PATHCONV=1 PROXY_DISPONIBLE=1 C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -m pytest \
  services/api/tests --integracion --api-java --url-base https://localhost:8443 \
  -p no:cacheprovider -q -rfEs --junitxml=<ruta fuera del repo>.xml > <ruta fuera del repo>.log 2>&1
```
`--collect-only` sin contenedores debe dar 416 en los dos modos: sin `--api-java`, las 35 de HU-09 y las 6 de N10 se omiten.

### 6.2 Flutter
```
cd C:/Willy/Trabajo/MININTER/Movil_Buscador-hu09java/apps/movil
cmd //c "C:\Programas_Portables\flutter_3.50.1\flutter\bin\flutter.bat test"            (241/241)
cmd //c "C:\Programas_Portables\flutter_3.50.1\flutter\bin\flutter.bat analyze test integration_test"   (sin avisos)
```

### 6.3 Plan B de R1.4 (aceptado en la adenda 5 M-11; **el script nunca se commitea**)
Solo en la sesión, en el turno del LEAD y solo si R1.2 no deja la consulta con candidato.
1. El recorte ya está hecho en `scratchpad\planb\consentidas\procesadas\r2_candidato.jpg`: 606×720, sin EXIF. Si se borró:
   - copiar `pruebas-rostros\dispositivo\r2_candidato.jpg` a una carpeta `…\planb\consentidas\crudas\` fuera del repo;
   - correr `python -I pruebas/datos/procesar_fotos_consentidas.py --entrada …\consentidas\crudas --salida …\consentidas\procesadas --modelos C:\Willy\Trabajo\MININTER\pruebas-rostros\modelos`.
2. El script está en `scratchpad\planb\_tmp_planb_r1.py`. Si se borró, se rehace con esta lógica:
   - una prueba pytest con la fixture `sistema` del conftest: motor real, **nunca** `con_doble` ni `api` de `test_hu05_rostro.py`, porque esas cambian el motor por el doble;
   - token de `agente1` con `s.token("agente1")`;
   - `s.lote([pedido_rostro(tk, <bytes del recorte>, "operativo")])`, con `pedido_rostro` de `ayudas_rostro.py`;
   - imprime solo el estado, `resultado`, `V-` + los últimos 4 caracteres de `consulta_id` y la cabecera `date`;
   - falla si `resultado != "candidato"`.
3. Se copia a `services/api/tests/`, se corre una vez con `--integracion --api-java -s -q -p no:cacheprovider`, se le da el `V-xxxx` al LEAD y **se borra la copia**. Hay que comprobar con `git status` que no quedó nada.

### 6.4 `V-xxxx` desde la API (R1.3, si DEV-A no lo distingue en VER-01)
Con el mismo arnés: `GET /v1/consultas` con el token de `agente1`. Se filtra por la hora de R1.2 y el resultado `candidato`. El `V-xxxx` son `V-` y los últimos 4 caracteres de `consulta_id`. Se da solo el ID.

## 7. Qué toca en la sesión del S23 (sábado 12-dic, domingo 13 de reserva; hora por confirmar)

El guion vigente es `informes/DEV-HU-09-SESION-S23.md` (`900e1a1` + `3fc909b` + `e95b6d9`). Se trabaja con ENCARGO-HU-09 M-11, adendas 1 a 6. **Nada de HU-09 hasta el aviso del LEAD ese día.**

- **El TESTER no toca el teléfono.** DEV-A corre los `adb` y los `flutter test`, y el humano mueve el teléfono y escribe las claves. Nada en el S26.
- **IT.1a a IT.1d** (mis archivos, en este orden, con `--no-uninstall`, sin `-v`):
  - `hu09_a4_a5_permiso_y_lectura_test.dart`: junto a la ventana; el humano acepta AVI-00.
  - `hu09_a5_a7_interior_test.dart`.
  - `hu09_a7_gps_apagado_test.dart`.
  - `hu09_a6_sin_permiso_test.dart`.

  Cada uno comprueba su precondición con `Geolocator`. "precondición del guion: …" es **NO HECHO**, no ROJO. Si IT.1a no logra lectura, es "ROJO de entorno" y se cubre con P7.
- **R1.2:** el caso `R2 · tres resultados con el recorte y el motor reales` de `hu05_rostro_test.dart`, sin cambios. Deja para `agente1` una consulta con candidato pendiente de revisión y una sin coincidencia (más una no concluyente, si está la imagen).
- **Tareas del TESTER:**
  1. Leer el resultado de cada archivo y las líneas `[HU-09 interior] …` que pase DEV-A.
  2. Si hace falta, dar el `V-xxxx` (§6.4).
  3. Si R1 falla, plan B (§6.3) en el turno del LEAD.
  4. Pasar todo a `informes/TESTER-HU-09.md`. Nunca coordenadas ni valores de ubicación: solo sí/no, ± N m sí/no, horas y conteos.
- **Después del S23 y de UX**, con el aviso del LEAD: la suite api completa `--api-java` (§6.1), una vez.
- **Avisos al LEAD** (herdr `w9:p2`): `herdr agent prompt w9:p2 "ESTADO TESTER: …"`. El LEAD reporta al PM. **Cualquier rojo o diferencia: se para y se avisa.** No se arregla solo.

## ESTADO 10-dic (cierre)

- Tras el relanzamiento de Codex, cargué el rol TESTER con `init-agent` en `hu-09-java` y releí `AGENTS.md`, el playbook, el traspaso `26d3efd` y las adendas de la M-11. Con las reglas nuevas, dentro del sandbox y con un comando por llamada, el Python del venv devolvió `pytest 9.2.0` y `--collect-only -q services/api/tests/test_hu09_aviso_105.py` recogió 35 pruebas sin ejecutarlas. Ambos comandos terminaron con código 0. Avisé al LEAD en `w9:p2`. La adenda 8 registra el resultado en `ab6d8c1`.
- Últimos commits del TESTER antes de este cierre: `26d3efd` (traspaso), `238e338` (revisión del guion M-11, con la corrección del DEV-A verificada en `e95b6d9`) y `6a9232b` (prueba del contrato OpenAPI, 4/4 contra Java).
- Nada a medias. Las pruebas de integración A4 a A7 siguen pendientes de la sesión del S23. La suite completa de API contra Java se correrá una sola vez después de la aprobación final del UX, con el aviso del LEAD.
- **Sábado 12-dic, hora por confirmar por el PM** (domingo 13 de reserva). Tras el aviso del LEAD, revisar los resultados de IT.1a a IT.1d y las líneas `[HU-09 interior]` que pase DEV-A. Dar el `V-xxxx` desde la API si hace falta. Si R1 no deja la consulta con candidato, ejecutar el plan B (§6.3) dentro del turno del LEAD y retirar la copia temporal del script. Registrar en `informes/TESTER-HU-09.md` los resultados y desvíos sin coordenadas ni secretos. Ante cualquier rojo o diferencia, parar y avisar al LEAD. DEV-A opera el teléfono y el LEAD maneja el turno de compose.
