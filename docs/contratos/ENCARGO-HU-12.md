# ENCARGO LEAD → DEV-A y TESTER — HU-12 Avisos en la app

**Spec:** `CONTRATO-HU-12.md` v1 (aprobado) · `docs/hus/HU-12-avisos-en-la-app.md` (`ed0f31e`) · `docs/ux/wireframes/HU-12-avisos-en-la-app.md` (`24f60ad`) · ADR-0022 §1, §4 y §5
**También cambian:** CONTRATO-HU-01 v7 y CONTRATO-HU-06 v1.3
**Rama:** `revisor-web`, worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-revisorweb`. Ya incluye DESPLIEGUE-01
**Control:** lunes 2026-12-21 · **Corte:** miércoles 2026-12-23

## Reglas para los dos

1. Solo tus rutas (`AGENTS.md`). Commits con archivos explícitos: `git add -- <archivos>` y `git commit -m "..." -- <archivos>`. Prefijo `[DEV]` o `[TESTER]`, sin `Co-Authored-By`, sin push y sin merge.
2. El repositorio es público: nunca IP, dominio, claves ni fotos. Solo caras sintéticas.
3. Todo es local. Nadie entra al VPS.
4. **Docker, solo con un turno del LEAD**, y siempre con un proyecto y volúmenes propios. Nunca los de `movil-buscador`.
5. Un comando por llamada: sin `;`, `&&`, `||`, tuberías ni variables delante.
6. No leas el trabajo del otro rol. Lo que el contrato no diga se pregunta: `PREGUNTA <ROL>` al LEAD.
7. **La parte 3 del contrato no se toca** hasta el control del lunes 21.

## M-1 · DEV-A, parte 1 (API) — empieza ya

- Contrato §1 y §2, en `services/api/`. Un commit para la cabecera y otro para la consulta propia.
- La actividad se actualiza en un solo lugar, `Acceso.controlarSesion`, y también al renovar: revisa los dos.
- La consulta propia se comprueba en la cola, el detalle y las dos fotos. El orden es: no existe → `404`; propia → `403`; luego el estado.
- Actualiza `contratos/api/` con la cabecera y los `403`.
- Pruebas unitarias tuyas en `services/api/src/test/`, si ayudan. No cuentan para el veredicto.
- Aviso: `ESTADO DEV: HU-12 parte 1, <commit>`. Sigue con la M-2 sin esperar respuesta.

## M-2 · DEV-A, parte 2 (app)

- Contrato §3 a §5 y los wireframes ALA-01 a ALA-04, inicio del revisor y REV-01. Versión **base** del aviso del agente.
- Con `intervaloNovedades` en `null` no hay consulta automática, ni siquiera al entrar. La app real usa 15 s.
- El límite de 10 s es solo para la consulta automática; las demás llamadas no cambian.
- Los tres campos de texto: `comunes.dart`, `pantalla_ocr.dart` y `pantalla_placa.dart`. Revisa que no falte ninguno, incluido el motivo de REV-02 y el ingreso (sin sesión no hace nada).
- No agregues permisos a Android sin avisarme. Si la vibración los necesita, es `PREGUNTA DEV`.
- Deja capturas de cada aviso y pantalla **fuera** del repositorio para el UX, con datos sintéticos.
- Informe en `informes/DEV-HU-12.md` y `ENTREGA DEV: HU-12, <commit>`.

## M-3 · TESTER, después de la C4 (M-21 de DESPLIEGUE-01)

- **Primero termina la C4.** Después, pruebas de la parte 1 y de la parte 2.
- **El rojo se demuestra contra `c13e7e8`**, en un worktree temporal tuyo (`git worktree add --detach C:\Willy\Trabajo\MININTER\Movil_Buscador-hu12-rojo c13e7e8`), porque DEV-A ya está escribiendo. Bórralo al terminar.
- Parte 1: `services/api/tests/`, con `SESION_INACTIVIDAD_S` corto, como en HU-01. Para la consulta propia, cambia el rol del usuario en la base de prueba. Déjala escrita y avísame: el turno de Docker lo doy yo.
- Parte 2: `apps/movil/test/hu12_test.dart`, con `MockClient` y el reloj de pruebas. No hace falta Docker.
- No cambies pruebas que ya existen, salvo las que contradigan CONTRATO-HU-01 v7 o CONTRATO-HU-06 v1.3. Si hay alguna, nómbrala en el informe.
- Informe en `informes/TESTER-HU-12.md`. Avisos: `ESTADO TESTER: HU-12 en rojo, <commit, rojos y verdes>` y `ENTREGA TESTER: HU-12, <commit>`.

## Cierre

Veredicto de las partes 1 y 2 el lunes 21. La suite completa corre una sola vez, con mi orden, después de que el UX apruebe las capturas.

## Adenda 1 (2026-12-16), para los dos

1. **`403` en la consulta automática** (contrato §3; pregunta de DEV-A). Valen las dos filas a la vez: sale ALA-02 o ALA-04, sin número de pendientes, y la consulta se detiene hasta un nuevo ingreso, también al volver del segundo plano. No cambia de pantalla ni muestra ERR-01. El aviso se queda, porque la información sigue sin actualizarse.
2. **Docker, parte 1.** El LEAD levanta dos proyectos aislados, uno a la vez: `hu12rojo` (worktree `Movil_Buscador-hu12-rojo`, `c13e7e8`) y `hu12verde` (worktree `Movil_Buscador-revisorweb`). Cada uno tiene su `infra/.env`, que **no se versiona**, y su nombre de proyecto va ahí. El TESTER corre sus pruebas con mi aviso. Nadie los apaga ni los recrea a mano.

## Adenda 2 (2026-12-16), para los dos: la vista previa del aviso al 105

Si VER-02 está abierta y la **consulta automática** trae la decisión "Confirmar", la app monta la sección de HU-09 y pide `GET …/aviso-105` sin que la persona haga nada. Ese pedido lleva `X-Consulta-Automatica: 1` y no cuenta como actividad, ni en la app ni en el servidor.

- Conserva su límite de 15 s (CONTRATO-HU-09, A19). Si falla, rige A13. **No** hace salir ALA-02 ni detiene la consulta automática.
- `401` cierra la sesión como hoy. `403` no muestra ERR-01.
- No pide el permiso de ubicación ni lee la ubicación (A4 y A5).
- Cuando la persona abre VER-02, el `GET` va **sin** la cabecera, como hoy. El `POST` nunca la lleva.
