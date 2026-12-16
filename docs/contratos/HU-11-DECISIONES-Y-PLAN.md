# HU-11: decisiones del humano y plan

> **POSTERGADO** (2026-12-16). Rige `CONTRATO-HU-12.md`.

**Fecha:** 2026-12-16 · **Contrato:** `CONTRATO-HU-11.md` v1, PROPUESTA · Todo va al humano por medio del PM.

## Decisiones

| # | Decisión | Recomendación del LEAD |
|---|---|---|
| 1 | ¿Se aprueban el CONTRATO-HU-11 y el ADR-0022? Incluye los ajustes a HU-01, HU-06 y DESPLIEGUE-01, y la carpeta nueva en `AGENTS.md` | Sí, juntos |
| 2 | ¿Se acepta que **recargar la página obligue a ingresar de nuevo**? | Sí: la alternativa deja el acceso guardado en el navegador |
| 3 | ¿Quién construye? DEV-B hace A (API y web) y DEV-A hace B (app), **a la vez** | Sí: casi no comparten archivos y DEV-B ya trabajó en la API en Java. Con un solo DEV, B empieza cuando termina A y es lo primero en riesgo |
| 4 | ¿Se acepta el orden de recorte del ADR? Primero VER-02 encima, después el aviso al volver del segundo plano, toda la alarma del agente, el sonido de la web y, al final, la web completa | Sí. Cada recorte se consulta en su momento |
| 5 | ¿Qué días puede estar el humano? Hace falta para el equipo de la demo y para los teléfonos | Lunes 21 y martes 22 |

## Plan

Las fechas son límites, no estimaciones de horas. Dependen de que el humano apruebe el jueves 17.

| Día | Qué | Quién |
|---|---|---|
| **Mié 16** | Cierre de DESPLIEGUE-01 (D1 a D8, T1 a T3 bis, T6). Contrato al humano | DEV-A, TESTER, LEAD |
| **Jue 17** | Aprobación. DESPLIEGUE-01 a `main`, con el OK del humano, y `main` a `revisor-web`. Empiezan las pruebas y el código | Humano, PM, LEAD, DEV, TESTER |
| **Vie 18** | Entrega A: primera vuelta del veredicto y capturas al UX. B sigue en paralelo | DEV, TESTER, UX, LEAD |
| **Sáb 19 y dom 20** | Reserva. No se cuenta con el humano | — |
| **Lun 21, control** | A probada en local: sonido y pestaña oculta en el equipo de la demo. **Se decide si B sigue** | Humano, TESTER, LEAD |
| **Mar 22** | B en el S23 y el S26 con el APK de *release*. El PM publica A en el VPS, con el OK del humano | Humano, DEV, TESTER, PM |
| **Mié 23, corte** | Suite final, veredicto y PR. Lo que no esté probado no entra en la demo | TESTER, LEAD, PM |

**Si el humano aprueba el viernes 18**, A llega justa al control y recomiendo recortar B ese mismo día.

## Disponibilidad y riesgos

- **DEV-A y TESTER** están en DESPLIEGUE-01 y quedan libres al cerrarlo. **DEV-B** no está abierto; su último trabajo fue la API en Java.
- **El TESTER es uno solo** para A, B y la foto de P2 (C4). Es el cuello de botella: si coinciden, A va primero.
- **Límite semanal de Codex:** tres agentes lo consumen a la vez. Hay que mirarlo antes de abrir a DEV-B.
- **El APK de B depende de DESPLIEGUE-01:** el arreglo de la cámara (M-19) todavía no está en `main`.
- **La web no depende de B:** el APK ya instalado sigue funcionando con la API nueva.
