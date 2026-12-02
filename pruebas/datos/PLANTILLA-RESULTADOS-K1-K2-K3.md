# Plantilla de resultados K1 · K2 · K3 (HU-05, M-29)

Se copia al informe del TESTER (`informes/TESTER-HU-05.md`) el **martes 9-dic** y se llena con los números de cada etapa. **Sin imágenes, solo P1 y P2, sin nombres ni códigos de galería.**

> **Umbrales de demo NO CALIBRADOS: el alto es la referencia de OpenCV y el bajo es arbitrario. Sanidad con 2 personas: no es una tasa de error ni vale fuera de esta demo.** Umbral de las tres etapas: `<version_umbral>` (0,28 y 0,363). Un genuino en la banda no es una falla. Sin FMR ni FNMR.

## Qué es cada etapa

| Etapa | Teléfono y captura | Resolución | Recorte | Fecha | Fuente |
|---|---|---|---|---|---|
| **K1. Sanidad** | S26 Ultra, cámara nativa (fotos del humano) | 4000 × 2252 llevada a 721 × 1280 en la PC | El de la PC (`procesar_fotos_consentidas.py`, regla de la app medida en el S23; caja de YuNet) | 30-nov y 2-dic | `sanidad_personas.py` |
| **K2. Bloque (H10)** | **S23**, captura en vivo por la app | 1280 × 720 (medida en el S23) | El de la app, con ML Kit | 4-dic | Registro de la sesión, `score_max` de la base |
| **K3. Demo** | **S26 Ultra**, captura en vivo por la app | `<la del paso 2 de K3>` | El de la app, con ML Kit en el S26 | 8-dic | Registro de K3, `score_max` de la base |

## Genuinos (la persona contra una galería que la tiene)

| Persona | Etapa | n | Mín | Mediana | Máx | < 0,28 | En la banda | ≥ 0,363 | Bandas del motor: candidato / no concluyente / sin coincidencia / rechazo |
|---|---|---|---|---|---|---|---|---|---|
| P1 | K1 día 1 | | | | | | | | |
| P1 | K1 día 2 | | | | | | | | |
| P1 | K1 juntos | | | | | | | | |
| P1 | K2 | | | | | | | | |
| P1 | K3 | | | | | | | | |
| P2 | K1 día 1 | | | | | | | | |
| P2 | K1 día 2 | | | | | | | | |
| P2 | K1 juntos | | | | | | | | |
| P2 | K2 | | | | | | | | |
| P2 | K3 | | | | | | | | |

(En K1 el score es la comparación con la propia foto de galería, calculada en la PC. En K2 y K3 es el `score_max` de la búsqueda en el motor real.)

## Impostores reales (una persona contra una galería sin ella)

| Persona | Etapa | n | Mín | Mediana | Máx | En la banda | ≥ 0,363 | Bandas del motor |
|---|---|---|---|---|---|---|---|---|
| P1 sin P1 | K1 (PC) | | | | | | | — |
| P1 sin P1 | K3 (motor real, paso 4) | | | | | | | |
| P2 sin P2 | K1 (PC) | | | | | | | — |
| P2 sin P2 | K3 (motor real, paso 4) | | | | | | | |
| P1 contra P2 (máximo) | K1 | — | — | — | | | | — |

## Personas reales contra SFHQ (M-18 y M-26)

| | Comparaciones sueltas | ≥ 0,363 | En la banda | Máximo |
|---|---|---|---|---|
| P1 contra las 18 SFHQ, día 1 (M-26) | 216 | 0 | 4 | 0,2938 |
| P2 contra las 18 SFHQ, día 1 (M-26) | 180 | 0 | 0 | 0,2692 |
| P1 contra las 18 SFHQ, K1 completo | | | | |
| P2 contra las 18 SFHQ, K1 completo | | | | |
| *SFHQ contra SFHQ (M-15): 60 de fuera, 70 de sanidad y pares de la galería* | *1 080 / 1 260 / 153* | *41 / 51 / 7* | *103 / 95 / 11* | *0,5324 / 0,5085 / 0,4710* |

## Lo que vuelve al humano antes de la demo (M-29, paso 5)

| Condición | ¿Se cumple? | Dato |
|---|---|---|
| Los genuinos de K3 bajan mucho frente a K1 y K2 | | |
| Algún impostor real de K3 (paso 4) llega a 0,363 | | |
| La resolución de K3 no es 1280 × 720 (cambia el recorte) | | |

**Sin conclusión sobre los umbrales:** la lee el ARCH y la decide el humano (paso 6).
