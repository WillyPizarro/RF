# Movil Buscador — Guía para probadores

Esta es una **app de prueba** (prototipo). Las placas, las personas y las requisitorias del demo
son ficticias. Si permite la ubicación al abrir un aviso simulado, esa lectura es la ubicación
real de su celular.

Necesita un **celular Android** con internet (datos o Wi-Fi). En iPhone no funciona.

## 1. Si ya tiene una versión anterior, desinstálela primero

Si en su celular ya está **Movil Buscador** (por ejemplo, la versión de una prueba anterior),
desinstálela **antes** de instalar la nueva: la versión nueva no se instala encima de la anterior.

1. Mantenga presionado el ícono de **Movil Buscador**.
2. Toque **Desinstalar** y confirme.

## 2. Descargar la app

1. En el celular, abra el navegador (por ejemplo, Chrome) y entre a:

   `https://<DOMINIO>/descargas/movil-buscador.apk`

   El responsable del demo le dice la dirección exacta.
2. El navegador pide un **usuario y una clave de la descarga**. Se los da el responsable del demo
   **por otro canal** (no vienen junto con la dirección). Escríbalos y toque **Iniciar sesión** o
   **Aceptar**. No los comparta.
3. Se descarga un archivo llamado `movil-buscador.apk`. Si el navegador avisa que el archivo puede
   ser dañino, toque **Descargar de todas formas**.

## 3. Permitir la instalación e instalar

Android pide permiso porque la app no viene de Play Store. Es normal.

- **Samsung (Android 16):** abra el archivo descargado (desde el aviso de la descarga o desde
  **Mis archivos › Descargas**). Cuando aparezca el aviso, toque **Ajustes**, active
  **Permitir de esta fuente** para la app con la que lo abrió (Chrome o Mis archivos) y vuelva
  atrás. Si aparece **Auto Blocker** y bloquea la instalación, desactívelo un momento en
  **Ajustes › Seguridad y privacidad › Auto Blocker**, instale la app y vuelva a activarlo.
- **Otros Android:** busque en **Ajustes** la opción **Instalar apps desconocidas** (o **Fuentes
  desconocidas**) y permítala para el navegador o el gestor de archivos que usó.

Toque **Instalar**. Si Play Protect avisa que la app es desconocida, toque **Más detalles ›
Instalar de todas formas**.

## 4. Abrir la app

Abra **Movil Buscador**. Arriba verá la franja amarilla "DATOS SINTÉTICOS · PROTOTIPO".

## 5. Usuarios de prueba

| Usuario | Qué puede hacer |
|---|---|
| `agente1` | Consultar placas, escribiéndolas o leyéndolas con la cámara |
| `revisor1` | Ver su pantalla de inicio (la revisión llega más adelante) |
| `supervisor1` | Ver la bitácora de todo lo que se hizo |

**La clave de estos usuarios se la da el responsable del demo**, por un canal privado. Es distinta
del usuario y la clave de la descarga. No la anote en grupos ni la comparta.

Varias personas pueden usar el mismo usuario. Si alguien escribe mal la clave **5 veces seguidas**,
ese usuario queda bloqueado unos minutos **para todos**. Escriba la clave con cuidado.

## 6. Qué probar

**Con `agente1`, escribiendo la placa:**

1. Toque **Consultar placa**.
2. Escriba la placa y elija un **motivo** (es obligatorio).
3. Toque **Consultar**.

| Placa | Qué debería ver |
|---|---|
| `ZZA-101` | Recuadro rojo: **TIENE REQUISITORIA** |
| `ZZB-201` | Recuadro gris: **Sin requisitoria registrada en la fuente consultada** |
| `ZZZ-999` | Recuadro gris azulado: **Placa no registrada en la fuente consultada. Verifique la placa.** |

También puede probar una placa mal escrita (por ejemplo `HOLA`) o consultar sin motivo: la app le
avisa y no consulta.

**Con `agente1`, leyendo la placa con la cámara:**

1. En **Consultar placa**, toque el botón 📷. La primera vez, la app pide permiso para usar la
   cámara. La explicación sobre ML Kit está en el botón **ⓘ**, a la izquierda de **Capturar**
   (vea la sección 8).
2. Apunte a una **placa impresa de prueba** (se la da el responsable del demo), de frente y con
   buena luz, y toque **Capturar**.
3. Revise la placa leída, corríjala si hace falta y toque **Usar esta placa**. Elija un motivo y
   toque **Consultar**.

La app no guarda la foto: solo usa el texto que usted confirma.

**Con `supervisor1`:**

1. Toque **Bitácora**.
2. Verá cada consulta y cada inicio de sesión, del más reciente al más antiguo. Puede filtrar por
   fecha (`dd/mm/aaaa`), usuario y tipo.
3. Toque un registro para ver su detalle. La bitácora **no se puede editar ni borrar**.

Para cambiar de usuario, toque **Salir**. Si deja la app sin usar unos minutos, la sesión se cierra
sola y tiene que volver a entrar.

Si ve "No se pudo completar la consulta; intente nuevamente", espere unos segundos y toque
**Reintentar**. Si sigue igual, avise al responsable del demo.

### Avisar al 105 (simulado)

Este aviso es una prueba. **No llama al 105 ni avisa a nadie.**

- La primera vez que toque **Avisar al 105 (simulado)**, Android le pedirá permiso de ubicación.
  Elija **Precisa** y **Mientras la app está en uso**.
- Con **Aproximada**, el aviso también funciona y la lectura es menos exacta. Mire el margen
  que aparece junto a la lectura, como **± N m**.
- Si no concede el permiso o si la ubicación del celular está apagada, verá
  **Ubicación no disponible.** Aun así puede tocar **Registrar aviso simulado**.
- Para cambiar el permiso, vaya a **Ajustes › Aplicaciones › Movil Buscador › Permisos › Ubicación**.
  Permita el acceso mientras usa la app y active la ubicación precisa. Si Android deja de pedir
  permiso, tendrá que cambiarlo desde Ajustes. Los nombres de los menús pueden variar según el
  celular. Esta ruta de Ajustes queda por comprobar en el S23.

El responsable del demo prepara los ajustes de ubicación. Bajo techo, la lectura puede tardar o
no llegar. Si la pantalla muestra una lectura, es la ubicación real del celular. **No comparta
capturas de esa pantalla.** El servidor del proyecto solo registra si la ubicación estaba
disponible.

## 7. Lo que trae esta versión

- **Verificar un rostro** (HU-05), **Revisión** (revisor) y **Mis verificaciones** (agente)
  (HU-06) ya vienen en esta versión (bloque HU-05 + HU-06).

## 8. Uso de ML Kit (Google): datos técnicos que se envían a Google

Uso de ML Kit (Google) en la app. Para leer la placa y revisar la calidad de la foto del rostro, la app usa ML Kit, una herramienta de Google que funciona en este teléfono. ML Kit no envía a Google las fotos, las placas ni los datos del rostro. Sí le envía datos técnicos del teléfono y de uso, y un código de esta instalación, a servidores fuera del Perú. Puede volver a leer esta explicación en la app con el botón "i", a la izquierda de "Capturar".

### El botón ⓘ

La app no muestra esta explicación sola. En **Leer placa** (la cámara de la placa) y en **Verificar rostro**, paso 2 de 2 (la cámara del rostro), hay un botón **ⓘ** a la izquierda de **Capturar**. Si lo deja presionado, muestra "Datos que usa ML Kit". Al tocarlo, aparece una tarjeta con la explicación:

- Para la placa: **Antes de leer la placa**.
- Para el rostro: **Antes de capturar el rostro**.

Mientras la tarjeta está abierta, **Capturar** no funciona. Para cerrarla, toque **Entendido** o el botón "atrás" del teléfono: la app se queda en la misma pantalla. Puede abrirla las veces que quiera. Abrirla no cambia nada en la app ni se registra en ningún lado. Si la app no tiene permiso para usar la cámara, no aparece el botón.

### Datos técnicos que la app envía a Google

**Qué es.** Para leer la placa y para revisar la calidad de la foto del rostro, la app usa **Google ML Kit** (reconocimiento de texto y detección de rostros). Viene dentro de la app y trabaja en el teléfono. La comparación del rostro **no** la hace ML Kit: la hace el servidor del proyecto.

**Qué no se envía a Google, según Google.**
- La foto de la placa y el texto que se lee (la placa).
- La foto del rostro y los datos de la detección.

Fuente: términos de ML Kit, <https://developers.google.com/ml-kit/terms> (modificados el 14-may-2025): *"processing of the input data (e.g. images, video, text) fully happens on-device"* y *"ML Kit does not send that data and the resultant outputs to Google servers"*.

Aparte de eso, la app no guarda la foto de la placa ni la envía al servidor del proyecto (HU-04, CONTRATO-HU-04 §6). La placa que usted **confirma y consulta** sí va al servidor del proyecto, como en el ingreso manual (HU-03). En **Verificar rostro**, el recorte del rostro sí va al servidor del proyecto (no a Google) para compararlo, y se borra después (HU-05, ADR-0008).

**Qué se envía a Google, según Google.** Son datos técnicos de uso y rendimiento:
- Marca y modelo del teléfono, versión del sistema y aceleradores de ML disponibles.
- Nombre y versión de la app.
- Un **código de esta instalación** de la app (Google lo llama *per-installation identifier*). Según Google, ese código "no está pensado para" reconocer a un usuario ni a un teléfono concreto.
- Tiempos de respuesta y configuración de la lectura (por ejemplo, el formato y la resolución de la imagen).
- Tamaño de la entrada y de la salida, y versión de la herramienta.
- Tipo de evento (inicio, lectura, cierre) y códigos de error.

Según Google, estos datos sirven para medir el rendimiento, corregir fallas, mantener y mejorar la herramienta y detectar mal uso. Google dice que viajan cifrados (HTTPS) a sus servidores, que están fuera del Perú, y que no los pasa a terceros. ML Kit también puede conectarse a Google de vez en cuando para recibir correcciones y modelos actualizados.

Fuentes: <https://developers.google.com/ml-kit/android-data-disclosure> (modificada el 14-may-2025) y <https://developers.google.com/ml-kit/ios-data-disclosure> (sin fecha visible).

**¿Se puede apagar?** No. Google no ofrece ninguna opción oficial para desactivar el envío. La placa se puede ingresar siempre a mano, pero **no está verificado** que, si no se usa la lectura por cámara, la app deje de enviar estos datos.

**Qué no verificó el equipo.**
- Todo lo anterior lo **afirma Google**. En la sesión 1 de DESPLIEGUE-01, el equipo capturó el tráfico de red del teléfono (niveles 1 y 2): solo se vio `firebaselogging`, sin imagen ni placa.
- En el teléfono hay una cola local de eventos (`com.google.android.datatransport.events`). Su contenido se está revisando (encargo M-11). Si aparece la foto o el texto leído, la decisión se reabre.

**En este prototipo (MVP).** Se usan solo datos sintéticos y teléfonos de prueba. No hay ciudadanos reales. Para producción queda como brecha abierta: bloqueo de red por MDM o firewall, o cambio de OCR. El área legal define la base legal, el flujo de datos fuera del país y cómo se informa al usuario.

**Si nota algo raro** (por ejemplo, que la app pide subir fotos o muestra la placa en otro lugar), anótelo en su informe de prueba con la fecha y la hora.

## 9. Datos ficticios y ubicación real

Las placas (`ZZ…`), las personas, las requisitorias y los usuarios son de prueba. Use solo los
datos que le dé el responsable del demo. La ubicación que aparece en el aviso simulado corresponde
al celular que está usando. El servidor del proyecto recibe únicamente si estaba disponible.

## 10. Desinstalar la app

Cuando termine la prueba, o cuando se lo pidan:

1. Mantenga presionado el ícono de **Movil Buscador**.
2. Toque **Desinstalar** y confirme.

En Samsung también puede ir a **Ajustes › Aplicaciones › Movil Buscador › Desinstalar**. Al
desinstalarla no queda nada de la app en el celular. Puede borrar también el archivo
`movil-buscador.apk` de **Mis archivos › Descargas**.
