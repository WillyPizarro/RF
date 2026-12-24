# DEV · HU-13 Foto de referencia y guion de placa

Rama `hu-13`. Contrato HU-13 v1.3 y adendas 1 a 4 del encargo.

| Entrega | Commit | Alcance |
|---|---|---|
| M-1 | `8a2fd87` | Foto para el agente dueño de la consulta de rostro confirmada. Registro `REFERENCIA_VISTA` antes de entregar la foto, filtro, etiqueta de bitácora y OpenAPI. |
| M-6 | `44ded39` | Validación del estado HTTP, tipo, tamaño mínimo y firma JPEG/PNG. La app decodifica la imagen. |
| M-2 | `6b7f718` | Guion por posición única según el formato del catálogo, al editar y al pulsar «Consultar». |
| M-7 | `05ee9a7` | Mayúsculas y guion durante la composición del teclado. El pegado sobre una selección se distingue del borrado. |
| M-3 | `0f12276` | Foto por candidato en VER-02, textos aprobados, estados de carga y error, foco y anuncios del lector. |
| M-8 | Commit que actualiza este informe | VER-02 ignora durante 500 ms los toques de foto y del aviso al 105 tras recuperar «sin datos». El borde gris se pinta por delante de la foto. |

La API registra cada apertura de la foto por separado. VER-02 comparte el GET de datos del aviso al 105 y guarda solo la imagen decodificada en memoria del widget. La libera al salir del detalle, abrir AVI-01 o cerrar la sesión. La lectura de los códigos y nombres puede actualizarse sin pedir fotos.

## Comprobación DEV

- Maven ejecutó 18 pruebas unitarias de `services/api/src/test/`, sin fallas. Verifiqué también que el OpenAPI se puede leer como JSON y contiene la ruta nueva.
- El analizador de Dart terminó sin incidencias en los cinco archivos Flutter tocados por el guion y VER-02.
- Compilé la app Flutter Web con respuestas sintéticas inyectadas en el cliente HTTP. En Chrome comprobé que AVI-01 libera la foto, que el botón del 105 se alcanza al desplazar con letra al 200 % y que escribir `abc123` muestra `ABC-123`.
- En M-8, Dart analizó los dos archivos modificados sin incidencias. En Chrome, con uno, dos y tres candidatos, comprobé que un segundo toque en el centro de «Reintentar» y los toques sobre las acciones recuperadas no abren AVI-01 ni piden fotos durante la pausa. Un toque nuevo después de la pausa abre la foto. También comprobé que la foto se puede abrir desde la primera carga.

## Capturas

Los 13 PNG están en `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU-13\`. Incluyen un candidato antes, durante y después de abrir la foto, tres candidatos con letra normal y al 200 %, el error de foto, el error y la recuperación de los datos de la persona, la foto horizontal y el guion en PLA-01. M-8 rehace `03` y `08` para mostrar el borde y agrega `10` (tres candidatos, una foto abierta) y `11` (tres candidatos después de recuperar los datos).

En `07a-ver02-sin-datos.png` y `07b-ver02-datos-recuperados.png`, «Ver foto de referencia» queda por encima de la zona de «Reintentar». En ese tamaño de pantalla, la zona del reintento coincide con el botón del aviso al 105 después de recuperar los datos. Con tres candidatos coincide con el botón de foto del primer candidato. La pausa empieza al presentar los botones recuperados y descarta los toques durante ese intervalo. La apariencia, los anuncios y el foco de A13 se conservan.

## Cómo verificar en el prototipo

1. Con una consulta facial sintética confirmada por otro usuario, entrar al detalle como agente dueño. Comprobar el aviso sobre el DNI, el código y el nombre. Tocar «Ver foto de referencia» y comprobar que la foto se abre debajo de esos datos.
2. Abrir AVI-01 y regresar. Volver a tocar «Ver foto de referencia». Como supervisor, filtrar `REFERENCIA_VISTA` y comprobar que hay un registro por apertura con el orden del candidato.
3. En una consulta de varios candidatos, abrir uno y comprobar que los demás conservan sus botones. Simular el fallo en la carga de una foto y reintentar en ese candidato. Simular el fallo del aviso al 105 y comprobar que el reintento recupera los datos de las personas y el aviso.
4. En PLA-01, escribir `abc123`, pegarlo sobre otro valor y corregir en medio. Borrar el guion y comprobar que se completa al tocar «Consultar» con un motivo válido.

El contrato de VER-02 actualiza el texto de la confirmación y el error A13 para rostro. En PLA-05 sigue el texto A13 de placa. No se agregaron variables de entorno, dependencias ni migraciones.

La verificación en Android con TalkBack y el teclado Samsung del S23 y S26 corresponde al turno en teléfonos del encargo. La suite de aceptación y la prueba con Compose quedan a cargo del TESTER.

## Traspaso DEV

- **Estado.** Implementación DEV entregada, capturas revisadas por UX y M-10 retirada. La única suite pendiente es la API completa, a cargo del humano.
- **Último commit de implementación DEV.** `820c163` (M-8). La rama estaba en `13e4924` antes de este traspaso, con la prueba de regresión de la pausa incorporada por TESTER.
- **Martes 22.** En S23, probar la foto con el APK de depuración, la API local por cable y caras sintéticas. Comprobar varios candidatos, reintentos, pausa, bitácora y foco con TalkBack. En S23 y S26, comprobar el guion con el APK de release y el teclado Samsung. LEAD emite el veredicto del corte. La foto en S26 con release se verifica el miércoles 23 tras desplegar la API.
- **Temporales.** DEV dejó el arnés Flutter Web y los perfiles de Chrome en `apps/movil/build/hu13-dev-web/`, y la caché Maven en `services/api/target/m2-dev/`. DEV no creó worktrees. Conservar los del TESTER `hu13-rojo`, `hu13-m9-rojo` y `hu13-m10-rojo`.
