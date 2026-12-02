# ENCARGO — HU-09 Aviso simulado al 105 (DEV-A y TESTER), parte app

**Contrato:** `docs/contratos/CONTRATO-HU-09.md` **v1.1 (PROPUESTA, pendiente del humano vía PM)**. La v1 está aprobada. **Nadie codea antes de que la v1.1 esté aprobada.**
**Rama:** `hu-09`, desde `hu-05` `89c7808`. Worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09`. Sin push ni merge.
**LEAD:** herdr `w5:pA`, nombre `lead` (confírmalo con `herdr agent list`). **PM:** `w5:p1`.

## Reglas

1. Cada uno toca solo sus rutas (`AGENTS.md` y contrato, "Rutas de cada rol"). Commits con `git add` de archivos explícitos y `git commit -- <rutas>`, con el prefijo `[DEV]` o `[TESTER]`, sin `Co-Authored-By`. El worktree es compartido.
2. **DEV-A y el TESTER no ven el trabajo del otro.** El TESTER no lee `apps/movil/lib/` fuera de `bordes/` y `api/` (las interfaces). El DEV-A no lee `apps/movil/test/` ni `integration_test/`. Lo que no dice el contrato se me pregunta a mí.
3. **Nada de contenedores, compose, `--integracion`, adb ni APK** en este encargo. El compose del proyecto es el de `hu-05` y lo usa el bloque. Solo `flutter analyze`, `flutter test` y, para las capturas, `flutter_test`. SDK: `C:\Programas_Portables\flutter_3.50.1\flutter`.
4. **Calendario (condición del humano):**
   - **Jueves 3-dic:** la prioridad del DEV-A es revisar el guion del bloque con el humano (`ENCARGO-HU-05.md`, M-36). Retoma HU-09 solo después de mandar su ESTADO DEV del guion, y lo suelta si el humano o el PM lo necesitan.
   - **Viernes 4-dic:** HU-09 en pausa para los dos, sin `flutter test` ni builds, hasta mi aviso de fin de la sesión.
   - **Desde el sábado 5-dic:** los arreglos del bloque (HU-05/06) van antes que HU-09.
5. La palabra prohibida de la regla 1 no aparece en ningún lado.

## Qué entrega cada uno (en esta etapa)

**DEV-A** (`informes/DEV-HU-09.md`):
- El borde `UbicacionAviso` de la §3.1, con los nombres exactos, y la implementación real con `geolocator` (versión fijada, `forceLocationManager: true`) en `dispositivo.dart`.
- La app: A1 a A15 (§3) y las etiquetas de la bitácora (§2: "Aviso simulado al 105", "Ubicación disponible: sí/no").
- `contratos/api/openapi.json` (§6). La app genera sus modelos desde ahí.
- Capturas para el UX desde `flutter_test` (PLA-05 y VER-02 con el botón y desactivado, AVI-01 a AVI-03, BIT-01/BIT-02), fuera del repo, en `C:\Willy\Trabajo\MININTER\flutter-capturas\hu09\`.
- En el informe: la versión de `geolocator`, el `grep` de la §3.1 y el riesgo NO VERIFICADO del ADR-0016 (§4), que se cierra en el S23 más adelante.

**TESTER** (`informes/TESTER-HU-09.md`):
- `apps/movil/test/`: A1 a A15 con el doble de `UbicacionAviso` y `MockClient` con las formas de la §1 (incluidos 201, 409 de los dos tipos, 503, 502, sin red y tiempo agotado), y el `grep` de la §3.1 y la palabra prohibida.
- **No** en esta etapa: `services/api/tests/` (va contra Java, después del merge de `api-java`) ni `integration_test/` (después del *endpoint*). Llegan con otra M-n.

## Lo que queda para después (contrato §8)

Endpoint de DEV-B en Java (20 al 23-dic, después del merge de `api-java`) → rebase de `hu-09` → pruebas de API del TESTER contra Java, `integration_test` y sesión en el S23 → UX → suite completa una sola vez → veredicto de HU-09 → PR.

## Aviso de vuelta

`herdr agent prompt lead "ENTREGA <ROL>: <resumen + commit + informe>"`, o `ESTADO <ROL>: …` para un avance.

## Instrucciones del ciclo (M-n)

### M-1 (2026-12-02): arranque, en cuanto se apruebe la v1.1

- **DEV-A:** lees el contrato v1.1 y empiezas por el borde de la §3.1 y `openapi.json`. Me avisas con `ESTADO DEV: borde + openapi <commit>` antes de las pantallas.
- **TESTER:** lees el contrato v1.1 y escribes A1 a A15 contra las interfaces de la §3.1 y la §1. Mientras el DEV-A no tenga el borde, tus pruebas pueden no compilar: no inventes la implementación, me avisas.
- Los dos: el calendario de la regla 4.
