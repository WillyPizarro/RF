# Guion K3 — verificación en el S26 Ultra antes de la demo (HU-05)

**Fuente:** `docs/contratos/ENCARGO-HU-05.md`, **M-29** (decisión del humano, opción A), y la evaluación del ARCH `f83956d`, sección (c). **Contrato:** CONTRATO-HU-05 v1.8 (con HU-04 v9 y HU-06 v1.2).
**Cuándo:** **lunes 8-dic**, medio día, con el **Samsung S26 Ultra** y **P1 y P2 presentes**. Va **después** de la sanidad (K1, 2-dic) y de la sesión del bloque (K2 = H10, viernes 4-dic). El informe del TESTER sale el **martes 9-dic**.
**Quién:** el **DEV** corre los `adb` y avisa al LEAD antes de cada paso del humano (el LEAD se lo pasa al PM). El **humano** opera el teléfono. El **TESTER** saca y repone las fotos de galería (paso 4) y pasa los resultados a la plantilla `pruebas/datos/PLANTILLA-RESULTADOS-K1-K2-K3.md` y al informe.
**Sin K3, los umbrales de la demo no se usan frente al MININTER** (ADR-0019, punto 5).

## Reglas

- **Ninguna imagen** sale del teléfono ni de `SIM_FOTOS_ORIGEN`, ni al repositorio, ni al chat, ni al correo. Ninguna captura de pantalla con un rostro.
- **Sin claves a la vista:** nada de `flutter test -v`, ni volcados con la clave de los usuarios. La clave la toma el DEV de su entorno.
- **Registro** fuera del repositorio, en `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\K3-S26\resultados-k3.md`, con `OK`, `ROJO: <qué>` o `NO HECHO: <por qué>`. Un `ROJO` se avisa al LEAD en el momento y no se arregla en la sesión.
- **Solo P1 y P2** en el registro y en el informe, nunca nombres. Los códigos de galería (`SIM-P-0019` y `SIM-P-0020`) los usa el TESTER en el paso 4 y no se escriben junto a P1/P2.
- **Datos, no tasas:** todo va con el encabezado "Umbrales de demo NO CALIBRADOS". Un genuino en la banda no es una falla. Nadie toca los umbrales en la sesión.
- **Compose:** uno solo, desde `-hu05`, con `motor` y la galería de 20. El TESTER no lo levanta ni lo recrea.

## Antes del 8-dic (preparación)

| Paso | Quién | Qué | Esperado | Resultado |
|---|---|---|---|---|
| P.1 | DEV → LEAD → PM | Pasos para el humano, en español simple, a más tardar el **sábado 6-dic**: opciones de desarrollador y depuración USB en el S26 Ultra, autorizar la PC, instalar la CA de NGINX (huella `14:74:99:F3…98:D2`) como certificado de usuario, y cómo se deshace cada cosa | Enviados | |
| P.2 | DEV | Dos APK **del mismo commit** (el definitivo del bloque, después del 4-dic) en `Movil_Buscador_apk\HU-05\K3\`, con `SHA256SUMS`: **release** (firmado con la llave de fuera del repositorio) y **depuración** | SHA-256 anotados | |
| P.3 | TESTER | Consultar la galería desde el contenedor del motor. `docker exec movil-buscador-motor-1 python -c "from urllib.request import urlopen; print(urlopen('http://localhost:8002/salud', timeout=10).read().decode())"` | `personas: 20`, `version_umbral` anotado y `version_galeria` anotada | |
| P.4 | TESTER | Carpeta fuera del repositorio para sacar una foto de galería durante el paso 4: `C:\Willy\Trabajo\MININTER\pruebas-rostros\galeria-fuera-k3\`, vacía | Existe y está vacía | |

## El 8-dic

### 0 · Armado del S26 Ultra

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| 0.1 | El humano activa la depuración USB y autoriza la PC (P.1). `adb devices` | El S26 como `device` (anotar solo el modelo, no el número de serie) | |
| 0.2 | El humano confirma que la CA de NGINX está en Usuario (huella `14:74:99:F3…98:D2`) | Está | |
| 0.3 | Compose arriba desde `-hu05`: `curl.exe -k -s https://localhost:8443/v1/salud` y P.3 | `200`; `personas: 20` | |

### 1 · APK de release, sin red (variante empaquetada)

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| 1.1 | `adb install <release de P.2>` (instalación limpia). El humano activa el **modo avión** (sin Wi-Fi ni datos) **antes** de abrir la app por primera vez | `Success`; sin red | |
| 1.2 | El humano abre la app y llega a ROS-02 y a OCR-01. **Sin API, el login no funciona**: el paso se mira desde lo que la app deja hacer sin sesión, o con la variante que el DEV describa en P.1. Lo que no se pueda ver sin sesión va como `NO HECHO` con el motivo | Lo que se vea, anotado | |
| 1.3 | ROS-02 con un rostro de frente (P1 o P2) | ML Kit detecta el rostro sin red (no ROS-03 "No se detectó un rostro" con un rostro de frente) | |
| 1.4 | OCR-01 con una placa `ZZ…` impresa | Lee la placa sin red | |
| 1.5 | Una consulta sin API | El error de red de siempre (ROS-08 o el de HU-03), **nunca** un resultado negativo ("Sin coincidencia" o "sin requisitoria") | |
| 1.6 | El humano desactiva el modo avión. `adb uninstall pe.prototipo.movilbuscador` (la firma del release es otra) | Desinstalado | |

### Entre 1 y 2 · APK de depuración

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| D.1 | `adb install <depuración de P.2>`; `adb shell pm grant pe.prototipo.movilbuscador android.permission.CAMERA` | `Success` | |
| D.2 | `adb reverse tcp:8443 tcp:8443` y el chequeo **0.10** del guion del bloque: `mWakefulness=Awake`, `isKeyguardShowing=false` y `adb reverse --list` con `tcp:8443 tcp:8443`. Se repite **antes de cada paso** de 2 a 4 | Todo así; si no, no se sigue | |

### 2 · Resolución real de la captura en el S26

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| 2.1 | (DEV) Con el visor de ROS-02 abierto, la resolución del stream JPEG de la cámara trasera, como la midió en el S23 (M-8, `dumpsys media.camera`). **Solo el ancho y el alto**, nunca una imagen | Anotado. Si **no** es 1280 × 720, se anota: cambia el recorte de la app y el procesado de la PC | |
| 2.2 | (DEV) Si puede, el ancho y el alto del recorte que llega a la API en una consulta (por el tamaño de la captura en la base, sin la imagen) | Anotado o `NO HECHO` | |

### 3 · Genuinos en vivo por la app (galería de 20)

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| 3.1 | Hora del servidor (cabecera `Date` de `/v1/salud`) | Anotada | |
| 3.2 | El humano, como `agente1` y con el motivo "Operativo", captura en vivo a **P1 unas 10 veces**, con la luz y el encuadre del lugar de la demo si se conoce | Cada una termina en ROS-03, ROS-05, ROS-06 o ROS-07; **ninguna en ROS-08** | |
| 3.3 | Lo mismo con **P2, unas 10 veces** | Igual | |
| 3.4 | (DEV) Desde la base, **solo lectura**, con la consulta de H10.0 del bloque: por cada consulta desde 3.1, el orden, P1 o P2 (por el orden de captura), el `score_max` y la banda o el rechazo. Nada de imagen | Una fila por captura en el registro | |
| 3.5 | Los candidatos quedan con su revisión **pendiente**, que vence sola. No se decide nada | Anotado cuántos | |

### 4 · Impostores reales: cada persona contra una galería sin ella

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| 4.1 | (TESTER) Avisa al DEV. **Mueve** el archivo de galería de P1 de `SIM_FOTOS_ORIGEN` a `galeria-fuera-k3\` (no se borra). El DEV recarga el motor si hace falta. P.3 otra vez | `personas: 19`; `version_galeria` nueva, anotada | |
| 4.2 | Hora del servidor. El humano captura a **P1 unas 5 veces** | Cada una termina en ROS-03, ROS-06 o ROS-07 (ROS-05 es un candidato falso: se anota, no es un `ROJO` de la app) | |
| 4.3 | (DEV) `score_max` y banda de cada una, como en 3.4 | Anotados. **Un impostor real en 0,363 o más vuelve al humano** | |
| 4.4 | (TESTER) **Repone** el archivo de P1 en `SIM_FOTOS_ORIGEN`, avisa al DEV, P.3 | `personas: 20` y la `version_galeria` de P.3 | |
| 4.5 | Lo mismo con el archivo de P2 y con **P2 unas 5 veces** (4.1 a 4.4) | Igual; al final `personas: 20` | |
| 4.6 | (TESTER) `galeria-fuera-k3\` vacía | Vacía | |

### 5 y 6 · Resultados y etiqueta del umbral

| Paso | Quién | Qué | Resultado |
|---|---|---|---|
| 5 | TESTER (9-dic) | Llena `PLANTILLA-RESULTADOS-K1-K2-K3.md` en el informe (`informes/TESTER-HU-05.md`), con K3 al lado de K1 y K2, **NO CALIBRADOS**. Si los genuinos de K3 bajan mucho frente a K1/K2, o algún impostor de 4 llega a 0,363, **vuelve al humano antes de la demo** | |
| 6 | Humano | La etiqueta del umbral: sigue `demo-nocal-2026-11-26` o una versión que nombre al S26 (ADR-0019, punto 5) | |

## Limpieza del S26 Ultra (siempre, aunque la sesión se corte), con registro

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| L.1 | Si hubo carpeta de pruebas: `adb shell run-as pe.prototipo.movilbuscador rm -r files/rostros-prueba`. Después, `adb shell run-as pe.prototipo.movilbuscador find . -name '*.jpg' -o -name '*.jpeg' -o -name '*.png'` | **Cero** imágenes en la app (como R8.b) | |
| L.2 | `adb uninstall pe.prototipo.movilbuscador` | `Success` | |
| L.3 | El humano **quita la CA de NGINX** de las credenciales de usuario | Ya no está | |
| L.4 | `adb reverse --remove-all`; `adb reverse --list`. El humano **desactiva la depuración USB** (y las opciones de desarrollador, si quiere) | Vacío; depuración desactivada | |
| L.5 | El TESTER confirma `SIM_FOTOS_ORIGEN` con las 20 fotos y `galeria-fuera-k3\` vacía (P.3) | `personas: 20` | |
| L.6 | Al informe, sección "Registro de borrado: teléfonos": fecha y hora, quién y qué se quitó (L.1 a L.4) | Anotado | |

El S26 queda listo para el APK descargable de la demo.

**No incluido:** la corrida opcional de PCAPdroid en el S26 (ARCH (c), "Opcional"). Si el humano la pide, sale otra M-n.
