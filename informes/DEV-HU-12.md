# DEV-A · HU-12 Avisos en la app

Rama `revisor-web`. CONTRATO-HU-12 v1 y adendas 1 y 2 del encargo. Entrega de M-1 y M-2.

## Implementación

- **API** · `c8c9712` aplica la cabecera `X-Consulta-Automatica: 1` en el control común de sesión, que también usa la renovación. El control de vencimiento y su registro siguen el mismo camino con cualquier valor de la cabecera.
- **API** · `68d8e48` excluye la consulta propia de la cola. El detalle y ambas rutas de imágenes registran el rechazo con la consulta antes de evaluar el estado o pedir imágenes. La decisión comparte esa comprobación después de validar el cuerpo.
- **App** · Agente y revisor consultan al entrar y cada 15 s en primer plano. La consulta y la renovación que provoca llevan la cabecera automática. La primera lista correcta sirve de referencia para los avisos posteriores. El número y el aviso de desactualización reflejan la última respuesta confirmada. Un 403 automático detiene la consulta hasta el próximo ingreso.
- **App** · Los avisos de novedad se cierran con ✕. La versión base del aviso del agente abre el detalle desde Inicio o Mis verificaciones y vuelve a VER-01. En placa, cámara, rostro y aviso al 105, queda informativo. Si VER-02 recibe una confirmación automática, la vista previa del aviso al 105 conserva el plazo de 15 s y aplica A13 ante un fallo.
- **Sesión** · Los cambios de texto cuentan como actividad en el móvil y se comunican al servidor con una renovación normal. Una interacción durante la renovación automática queda pendiente para enviarse aunque no haya otro toque. La app usa `HapticFeedback.lightImpact`.

| Configuración | Cambio |
|---|---|
| Variables de entorno nuevas | Ninguna |
| Migraciones | Ninguna |
| Permisos Android nuevos | Ninguno |
| Arnés de pruebas | `Dependencias.intervaloNovedades` y `Dependencias.vibrar` son opcionales. Para simular avisos, inyectar un intervalo, un cliente HTTP controlado y una función que cuente vibraciones. Con intervalo nulo se omite incluso la consulta inicial. |

## Verificación de DEV-A

- `mvn -B -DskipTests compile` completó la compilación de la API con Java 21. Verifiqué el parámetro automático en las operaciones autenticadas y en la renovación, y las tres respuestas 403 nuevas en OpenAPI.
- `flutter analyze --no-pub lib` terminó sin incidencias.
- Ocho escenarios pasaron en un arnés Flutter temporal con datos sintéticos. Cubrieron la referencia inicial y el intervalo nulo, los avisos de ambos roles, el fallo por cuerpo inválido o por el límite de 10 s, la recuperación, el 403 persistente, el retorno activo y vencido, el texto y foco de REV-02, la renovación humana concurrente y el tratamiento del 403 de la vista previa automática del 105.
- Si el cliente HTTP conserva una conexión después del plazo, la app muestra el aviso a los 10 s, descarta esa respuesta tardía y espera el fin del transporte antes de enviar otra consulta automática.
- La verificación integrada de la API queda para el turno de Docker coordinado por el LEAD. La vibración física y la lectura de avisos con TalkBack quedan por verificar en el dispositivo.

## Comprobación manual con datos sintéticos

1. Con la API en el entorno local asignado, abrir sesión como revisor. Comprobar el número inicial. Desde una sesión de agente preparar un nuevo pendiente y esperar un ciclo de consulta. Abrir el aviso del revisor y verificar la tarjeta en REV-01. Abrir un caso y escribir un motivo para comprobar que el siguiente aviso conserva el foco y el texto.
2. Como agente, abrir Mis verificaciones con un caso pendiente. Resolverlo desde otra sesión de revisor. Comprobar el aviso, abrirlo y verificar que «←» vuelve a VER-01. Repetir con el formulario de placa visible para comprobar que el aviso es informativo.
3. Simular un error de red y recuperar la conexión. Comprobar la hora de la última actualización, la ausencia de número durante el fallo y la actualización al recuperarse. Repetir con el móvil en segundo plano durante un cambio y volver con sesión activa.
4. Con un plazo corto de inactividad, comparar una sesión que solo consulta automáticamente con otra en la que se escribe o se borra texto. En la primera debe aparecer AUTH-03. En la segunda debe conservarse el texto.
5. Para verificar la consulta propia, usar una consulta sintética y reasignar en la base de prueba su autor al rol revisor. Comprobar que queda fuera de la cola de ese usuario y que el detalle, captura y referencia devuelven 403 con `ACCESO_DENEGADO` vinculado a la consulta. Confirmar que otro revisor sigue viendo el pendiente.

## Capturas para UX

Hay 17 PNG en `%TEMP%/movil-buscador-hu12-ux/capturas`, fuera del repositorio. El arnés usó una vista móvil de 390 × 844 dp, glifos de escritorio para los símbolos y figuras geométricas en los espacios de las imágenes de REV-02.

| Estado | Archivos |
|---|---|
| ALA-01 | `ALA-01-vencida.png`, `ALA-01-revisada-y-VER-02.png`, `ALA-01-placa-no-navegable.png` |
| ALA-02 | `ALA-02-VER-01.png` |
| ALA-03 | `ALA-03-un-caso.png`, `ALA-03-varios-casos.png`, `ALA-03-REV-02-con-motivo.png` |
| ALA-04 | `ALA-04-primera-falla.png`, `ALA-04-REV-01.png` |
| Inicio y REV-01 | `HOME-revisor-numero.png`, `REV-01-numero.png`, `REV-01-cero-confirmado.png`, `REV-01-error-primera-carga.png` |
| Otras vistas | `REV-02-antes-del-aviso.png`, `VER-01.png`, `VER-02-confirmada-A13.png`, `AUTH-03.png` |
