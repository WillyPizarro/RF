# AGENTS.md — Movil Buscador (MININTER)

Prototipo móvil (MVP, 30 a 40 días) para que personal autorizado verifique si un vehículo (por placa) o una persona (por rostro) tiene requisitoria. **Solo datos sintéticos y simuladores.**

## Documentos de referencia

| Qué | Dónde |
|---|---|
| PRD y puntos abiertos | `PRD.md` |
| Historias de Usuario | `docs/hus/` |
| Diseño de interfaz | `docs/ux/` |
| Diseño técnico y ADRs | `docs/arch/TECH-DESIGN.md`, `docs/arch/adrs/` |
| Sprint 0 | `SPRINT0.md` |

## Reglas de negocio que nadie rompe

1. La palabra "identificado" no existe en la app, la API, la bitácora ni los mensajes. Solo: "Posible coincidencia — requiere revisión", "No concluyente — verifique por otros medios", "Sin coincidencia en la lista consultada".
2. Motivo de consulta obligatorio antes de consultar una placa o un rostro.
3. Una captura de mala calidad se rechaza con su motivo y no se compara.
4. Nada automático antes de la revisión humana. Un agente nunca revisa su propia consulta (ADR-0003).
5. La captura facial se borra tras la comparación, o tras la revisión si hay candidato (máximo 24 h, ADR-0008).
6. Sin identificación masiva, video continuo ni lectura automática de placas.
7. Ningún error se convierte en un resultado negativo ("sin requisitoria" o "sin coincidencia").
8. Ningún dato real de ciudadanos, ninguna foto en el repositorio, ningún secreto versionado.

## Propiedad de rutas

| Rol | Rutas |
|---|---|
| TESTER | `services/api/tests/`, `services/simuladores/tests/`, `services/motor/tests/`, `apps/movil/test/`, `apps/movil/integration_test/`, `apps/movil/.maestro/`, `pruebas/carga/`, `pruebas/datos/`, `informes/TESTER-*.md` |
| DEV (DEV-A) | `apps/movil/` (salvo `test/`, `integration_test/` y `.maestro/`), `services/api/` (salvo `tests/`), `services/simuladores/` (salvo `tests/`), `services/motor/` (salvo `tests/`), `infra/`, `contratos/api/`, `contratos/fuentes/`, `contratos/motor/`, `scripts/`, `docs/despliegue/`, `informes/DEV-*.md` (salvo `informes/DEV-B-*.md`), `README.md` raíz, `.gitignore` (solo agregar; nunca quitar las entradas de secretos y fotos), `entregables/osigp/OSIGP-FR-05_*` |
| DEV-B (temporal, reescritura de la API en Java: ADR-0021 D4, `CONTRATO-API-JAVA.md`) | `services/api-java/` (incluido `src/test/`, solo para sus pruebas unitarias, que no cuentan para el veredicto), `informes/DEV-B-*.md`. En la ventana de corte que abra el LEAD, además `services/api/` (salvo `tests/`). La fila se quita en el corte |
| ARCH | `docs/arch/`, `entregables/osigp/OSIGP-FR-03_*`, `entregables/osigp/OSIGP-FR-04_*` |
| UX | `docs/ux/`, `entregables/osigp/OSIGP-FR-06_*` |
| BA / PM | `docs/hus/`, `PRD.md` |
| BA | `entregables/osigp/OSIGP-FR-02_*` |
| PM | `entregables/`, `entregables/osigp/OSIGP-FR-01_*`, `entregables/osigp/OSIGP-FR-07_*`, `entregables/osigp/OSIGP-FR-10_*`, `entregables/osigp/plantillas/` |
| Solo LEAD / humano | `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.agents/`, `skills-lock.json`, `settings.json`, `SPRINT0.md`, `docs/contratos/`, `informes/VEREDICTO-*.md` |

Los entregables OSIGP del MININTER se llenan a partir de `entregables/osigp/plantillas/` y se guardan en `entregables/osigp/` con el prefijo de su formato (`OSIGP-FR-0n_…`). Las plantillas no se editan: las cambia solo el PM.

Durante la reescritura de la API en Java, las pruebas que cuentan para el veredicto siguen en `services/api/tests/` (TESTER) y corren contra el servicio `api`, en Python o en Java (con `services/api-java/docker-compose.java.yml`). DEV-A no toca `services/api-java/`; DEV-B no toca `infra/` ni `services/api/` fuera de la ventana de corte.

Cada rol toca solo sus rutas. Los commits llevan el prefijo del rol (`[DEV]`, `[DEV-B]`, `[TESTER]`, …) e incluyen solo archivos de sus rutas. Nadie hace push a `main` ni mergea: eso lo decide el humano.
