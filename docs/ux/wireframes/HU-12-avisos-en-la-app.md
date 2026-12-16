# Wireframes — HU-12: Recibir avisos de revisión en la app

## Proyecto / herramienta
- Herramienta: texto estructurado. No está en el prototipo navegable.
- Canal/formato: app móvil Android, vertical, con la app abierta y la sesión activa. Sin push ni sonido.
- Fuente: `docs/hus/HU-12-avisos-en-la-app.md` (96ae3b4, propuesta). Corte: 2026-12-23.
- ALA-01 y ALA-02 vienen del wireframe de HU-11, postergada. **Para construir rige este archivo.**

## Pantallas

| # | Pantalla / Estado | Escenario Gherkin | ID |
|---|---|---|---|
| 1 | Agente: su verificación se cerró | E2 | ALA-01 |
| 2 | Agente: no se está actualizando | E3 | ALA-02 |
| 3 | Revisor: entró un caso, o varios | E1 · E6 | ALA-03 |
| 4 | Revisor: no se está actualizando | E3 | ALA-04 |
| 5 | Inicio del revisor y REV-01 con número | E1 · E3 · E5 · E6 | HOME revisor, REV-01 |
| — | Sesión inactiva, sin cambios | E4 · E6 | AUTH-03 |

## Reglas comunes a los avisos
```
┌──────────────────────────────┐
│ DATOS SINTÉTICOS · PROTOTIPO │
│ ⚠ no se está actualizando    │  ← ámbar (ALA-02 / ALA-04), arriba
│ ● aviso de novedad     ›  [✕]│  ← azul neutro (ALA-01 / ALA-03)
├──────────────────────────────┤
│ ← (la pantalla en que estaba)│
```
- Salen en cualquier pantalla con la sesión activa, nunca en el login. Al cerrarse la sesión desaparecen.
- **Empujan el contenido hacia abajo.** No tapan "←", el obturador ni ningún botón. Si se está escribiendo, el campo sigue a la vista y el teclado no se cierra.
- La novedad (azul) trae una vibración corta, la misma siempre. Se queda hasta que se toque o se pulse ✕; no desaparece sola. El "no se está actualizando" (ámbar) no vibra y no tiene ✕: se va con la siguiente respuesta correcta.
- **Con "›" se puede tocar y abre algo. Sin "›" solo informa** y tocarlo no hace nada.
- Nunca llevan nombres, fotos ni la decisión. Ni rojo ni verde.
- TalkBack lee el aviso una vez, sin mover el foco. Etiqueta de ✕: "Cerrar aviso". Áreas táctiles de al menos 48 dp.

## Revisor

### ALA-03 — Entró un caso
```
│ ⏳ Nuevo caso pendiente    [✕]│
│    de revisión             ›  │

│ ⏳ 3 casos nuevos          [✕]│
│    pendientes de revisión  ›  │
```
- Una sola vibración por actualización, aunque traiga varios casos. Hay **un solo aviso**: si llegan más, vibra otra vez y se suma la cantidad.
- Cuenta solo los casos nuevos que siguen pendientes. Si ya no queda ninguno, el aviso se va.
- Los que ya estaban al ingresar solo se cuentan, sin aviso.
- Al volver del segundo plano con la sesión activa: un aviso y una vibración por todos.

| Dónde está el revisor | Qué hace el aviso |
|---|---|
| Inicio, REV-04, "Esta revisión ya no está pendiente." o un error general | Con "›": abre REV-01 |
| **REV-02 y REV-03**, también mientras cargan o fallan las imágenes o se guarda la decisión | **Sin "›": solo informa.** El motivo, la opción elegida y las fotos siguen igual |
| REV-01 | Sin "›": la lista ya se actualizó sola |

- Al entrar a REV-01 por cualquier camino, el aviso se cierra: los casos ya están a la vista.

### ALA-04 — No se está actualizando
```
│ ⚠ La lista de pendientes no   │
│   se está actualizando. Última│
│   actualización: 11:04        │
```
- Sale desde el primer fallo, también sobre REV-02. La hora es la de la última respuesta correcta; si aún no hubo ninguna, va solo la primera frase.
- Al recuperarse, los casos que entraron durante la falla y siguen pendientes se avisan con ALA-03.

### Inicio y REV-01 con número
```
│ Hola, R. Gómez       [Salir] │     │ ←  Pendientes de revisión (2)│
│ Rol: Revisor                 │     ├──────────────────────────────┤
│ ┌──────────────────────────┐ │     │ ⏳ V-0007 · 18/11 10:51       │
│ │ PENDIENTES DE REVISIÓN   │ │     │ Usuario: J. Pérez             │
│ │ (2)                      │ │     │ Motivo: <texto>               │
│ └──────────────────────────┘ │     │ ⏳ V-0009 · 18/11 11:03       │
```
- El número va en esos dos sitios, como texto del mismo color. Sin globo rojo. En REV-02 el título sigue siendo "Revisar V-xxxx".
- Es el número que confirmó el servidor, incluido "(0)". **Antes de la primera respuesta y mientras la consulta falle, va sin número.**
- Los casos de una consulta propia no se listan, no se cuentan y no avisan (E5).

**REV-01 abierta se actualiza sola:**
- Sin pasar por "Cargando" y sin mover el desplazamiento. Los casos nuevos entran al final; los que ya no están pendientes salen.
- Si falla, las tarjetas ya cargadas se quedan, con ALA-04. "No hay coincidencias pendientes" solo se muestra si lo confirmó el servidor: con la lista vacía y la consulta fallando, queda solo ALA-04.
- Si falla la primera carga de REV-01, se ve el error de hoy con "Reintentar", sin ALA-04 encima. Si una consulta automática responde bien, la lista aparece sola.

REV-02 no cambia: si el caso dejó de estar pendiente, se avisa al guardar, como hoy.

## Agente

### ALA-01 — Su verificación se cerró
```
│ ● Su verificación V-0007   [✕]│
│   ya fue revisada          ›  │

│ ⌛ Su verificación V-0002   [✕]│
│   venció sin revisión      ›  │
```
- El mismo color y la misma vibración, sea cual sea la decisión.
- Si se cierran varias: una sola vibración, y los avisos salen de a uno, el más antiguo primero.
- Al volver del segundo plano con la sesión activa se avisa una vez. VER-01 y VER-02 abiertas se actualizan también.

**Al tocarlo** hay dos versiones. Se construye una:

| | Preferida | Base, si la preferida no entra |
|---|---|---|
| Dónde tiene "›" | En todas las pantallas | Solo en el **inicio, VER-01 y VER-02** |
| Qué abre | VER-02 encima de la pantalla actual | VER-02 con la navegación de hoy |
| "←" | Vuelve a donde estaba, sin perder nada | Vuelve a VER-01 |
| En placa, cámara, rostro y aviso al 105 | Se puede tocar | **Solo informa**, sin "›". Se queda y, al volver al inicio, ya se puede tocar |

- La versión base no se limita a la captura y la comparación: en un formulario se perderían la placa y el motivo, y en un resultado habría que repetir la consulta, con otro registro en la bitácora.

### ALA-02 — No se está actualizando
```
│ ⚠ El estado de sus            │
│   verificaciones no se está   │
│   actualizando. Última        │
│   actualización: 11:04        │
```
- VER-01 y VER-02 siguen con el último estado confirmado. Los cierres ocurridos durante la falla se avisan al recuperarse.
- Sin ninguna respuesta correcta desde el ingreso, va solo la primera frase.

## Textos nuevos

| Texto | Estado |
|---|---|
| "Nuevo caso pendiente de revisión" | Validado |
| "N casos nuevos pendientes de revisión" | Validado; ya incluido en la HU (`ed0f31e`) |
| "La lista de pendientes no se está actualizando. Última actualización: hh:mm" | **Validado** (la HU lo pedía) |
| "Su verificación V-xxxx ya fue revisada" · "Su verificación V-xxxx venció sin revisión" | Validados |
| "El estado de sus verificaciones no se está actualizando. Última actualización: hh:mm" | Validado |
| "Pendientes de revisión (N)" | Texto de hoy, con el número |

## Elementos no solicitados por la HU (pendientes de aprobación)
- ✕ para cerrar los avisos de novedad.

## Puntos que afectan el diseño
- E2 dice que al tocar el aviso el agente ve el detalle. Con la versión base eso solo se cumple en el inicio, VER-01 y VER-02: si se elige, la HU debe decirlo (BA).
- C8: estos avisos reemplazan el "sin badges, sonidos ni notificaciones" de HU-06 para la vibración, el aviso y el número. Informan que hay trabajo pendiente; sigue sin haber alertas ni acciones sobre la persona antes de la revisión.

## Fuera de alcance respetado
- Web del revisor, sonido, "¿Sigue ahí?" y push.
- Sin cambios en los textos de resultado ni en la decisión de REV-02.
