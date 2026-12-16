# VEREDICTO PARCIAL — DESPLIEGUE-01, M-20 (trabajo local)

**Veredicto: VERDE en local** para D1 a D8, T1, T2 (guion), T3 bis y T6. Nada se ejecutó contra el VPS: T3, T4 y T5 siguen **NO VERIFICADOS**.
**Fecha:** 2026-12-16 · **LEAD**
**Contrato:** `CONTRATO-DESPLIEGUE-01.md` **v3.15**, con las adendas 1 a 3 de M-20. Los dos roles usaron la misma versión.
**Rama:** `despliegue-01-v3`, local. Código en `11ec589`, pruebas en `69bb77c`.

## Entregas

| Rol | Commits |
|---|---|
| DEV | `9f1022c` (D4, D5, D6, D8) · `11ec589` (D1, D2, D3, D7) |
| TESTER | `def74ac` (pruebas en rojo) · `69bb77c` (T2, T3, T3 bis (b), T6) |

## Resultado por punto

| Punto | Evidencia | Resultado |
|---|---|---|
| D1 sin correo, sin dominio | `test_desplegar_local.py` | 🟢 |
| D2 la entrada no se consume | `test_docker_puede_consumir_stdin_sin_cortar_el_despliegue` | 🟢 |
| D3 SSH con salida 0 sin ejecutar | `test_ssh_exitoso_sin_ejecutar_el_remoto_no_es_un_despliegue` | 🟢 |
| D4 y D5 manual | Lectura del LEAD. Los pasos del VPS no se ejecutaron | Escrito · ejecución NO VERIFICADA |
| D6 llaves de rostro | `test_llaves_rostro_despliegue.py` (4) | 🟢 |
| D6 los otros ayudantes | Lectura del LEAD y `bash -n` del DEV | Escrito · ejecución NO VERIFICADA |
| D7 origen vacío | `test_vps_conserva_galeria_sin_directorio_de_origen` y la corrida propia del LEAD | 🟢 |
| D8 carga y borrado (manual §6.5) | Corrida propia del LEAD | 🟢 con caras sintéticas |
| T2 guion del VPS | Revisado. Se ejecuta en T5 | Escrito |
| T3 aviso 201 y 409 | Solo compila | NO VERIFICADO |
| T3 bis (b) la galería persiste | Corrida del TESTER y la propia del LEAD | 🟢 |
| T6 18 → 19 → 18 | Corrida del TESTER y la propia del LEAD | 🟢 con una cara sintética |

## Corridas del LEAD

1. **Pruebas locales sobre `11ec589`:** 23 pasan y 1 se omite. Sobre `def74ac`, antes del código de D1 a D3 y D7, eran 5 rojos, 18 verdes y 1 omitida.
2. **Comandos del manual §6.5**, en un proyecto de Docker temporal con caras sintéticas de SFHQ:

| Paso | Personas | Versión de la galería | Motor |
|---|---|---|---|
| Carga base y arranque sin origen | 18 | A | `listo`, 18 |
| Carga de 19 y recreación | 19 | B | `listo`, 19 |
| Borrado del archivo y reinicio | 18 | **A otra vez** | `listo`, 18 |

En el primer intento el motor quedó en `sin_galeria`. Fue un error de mi archivo de entorno, que tenía un valor falso en `FUENTE_GALERIA_URL`. Con esa variable vacía, como en `.env.example`, pasó.

No repetí las dos pruebas de Docker del TESTER (2 verdes en 67,75 s, según su informe): comprobé lo mismo con los comandos del manual.

3. **Limpieza:** contenedores, volúmenes, redes e imágenes quedaron iguales que antes del turno. Docker quedó apagado.
4. **Dominio e IP reales en el repositorio:** 0 archivos.

## Hallazgos

- **Rutas:** cada commit toca solo archivos de su rol y ninguno lleva coautor. `docs/despliegue/` y `pruebas/despliegue/` no están en el mapa de `AGENTS.md`; las asigna el contrato o el encargo.
- **Trampas:** ninguna. Las pruebas de `def74ac` no cambiaron para pasar.
- **Arbitrajes:** ninguno. No quedó ningún rojo.

## Foto de P2: lo que falta

- **C1** queda cumplida con este veredicto. **C2**, cumplida según el humano. **C3** (la foto nueva), **C4** (procesarla) y **C5** (sin copias ni *snapshots*) están pendientes.
- La carpeta local `hu08-fotos-origen` tiene también la foto real de P1, que no está autorizada. **No se copia entera al VPS.** La carpeta de carga lleva exactamente las 18 sintéticas y la foto nueva de P2.
- El origen es un espejo: cargar solo la foto de P2 borraría las 18 sintéticas.

## NO VERIFICADO

- Todo lo que se ejecuta en el VPS (T3, T4 y T5), incluido el certificado por IP.
- La cámara de rostro en el APK de *release*.
