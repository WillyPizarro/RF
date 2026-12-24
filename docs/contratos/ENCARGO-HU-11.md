# ENCARGO LEAD → DEV y TESTER — HU-11

> **POSTERGADO** (2026-12-16). Rige `CONTRATO-HU-12.md`.

> **BORRADOR. Nadie empieza** hasta que el humano apruebe `CONTRATO-HU-11.md` y el LEAD avise.

**Spec:** `CONTRATO-HU-11.md`, en la versión que se apruebe · wireframe de HU-11 · ADR-0022
**Rama:** `revisor-web`, worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-revisorweb`

## Reglas

1. Solo tus rutas. Commits con archivos explícitos (`git commit -m "..." -- <archivos>`), prefijo de tu rol, sin `Co-Authored-By`, sin push y sin merge.
2. El repositorio es público: nunca IP, dominio, claves ni fotos. Solo caras sintéticas de SFHQ.
3. Todo es local. Nadie entra al VPS. Docker, solo con un turno del LEAD.
4. Un comando por llamada: sin `;`, `&&`, `||`, tuberías ni variables delante.
5. TESTER y DEV no leen el trabajo del otro. Dudas: `PREGUNTA <ROL>` al LEAD.
6. Una sola suite completa por entrega, con mi orden, después de la aprobación del UX.

## M-1: Entrega A (API y web)

- **DEV:** contrato §1 a §6. Primero §1 y §2, en un commit aparte, para que el TESTER pueda probar la API sin esperar la página. Deja capturas de WEB-01 a WEB-06 **fuera** del repositorio para el UX.
- **TESTER:** pruebas de §1 y §2 en rojo primero. Después §3 a §6. La página se prueba con Playwright y el Chrome instalado, en `apps/revisor-web/tests/`.
- **Regresión a cuidar:** HU-01 (sesión), HU-02 (roles), HU-06 (revisión) y NGINX.

## M-2: Entrega B (app del agente)

- **DEV:** contrato §8 a §10. La capa de VER-02 va en un commit propio, para poder recortarla sin tocar el resto.
- **TESTER:** `flutter test` de §8 y §9. Con `intervaloNovedades` en `null`, las pruebas actuales tienen que seguir igual.
- El APK se compila solo con mi aviso, cuando la rama ya incluya `despliegue-01-v3`.

## Aviso de vuelta

`herdr agent prompt lead "ENTREGA <ROL>: HU-11 <A o B>, <resumen y commit>"`
