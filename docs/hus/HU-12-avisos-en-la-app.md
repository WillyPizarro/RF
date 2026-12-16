# HU-12: Recibir avisos de revisión en la app

**Estado:** aprobada por el humano el 2026-12-16 (vía PM), junto con CONTRATO-HU-12 v1 y la versión base del aviso al agente. **Corte: 2026-12-23**; si no está probada para entonces, no entra en la demo.

## Historia de usuario
Como revisor o agente con la app abierta
Quiero que la app me avise cuando entra un caso por revisar o cuando se cierra mi verificación
Para que una posible coincidencia no quede esperando porque nadie la vio

## Contexto
PRD › Alcance — Incluye › Componente 2 › "Avisos en la app" (decisión del humano, 2026-12-16). Reemplaza en el alcance a [HU-11](HU-11-revisor-web-alarmas.md), postergada, y toma de ella el aviso al agente y sus reglas de error, sesión y consulta propia.

La revisión sigue siendo la de HU-06, en la app: mismas reglas, decisiones, textos de resultado y bitácora. Esta HU agrega los avisos y excluye la consulta propia de la lista del revisor.

## Criterios de aceptación (Gherkin)

### Escenario 1 — Aviso al revisor
```gherkin
# language: es
Característica: Avisos de revisión en la app
  Escenario: Entra un caso con la app abierta
    Dado que el revisor tiene la app abierta y la sesión activa
    Cuando entra un caso nuevo que puede revisar
    Entonces el teléfono vibra, la app muestra un aviso y actualiza el número de pendientes
    Y el aviso no muestra nombres ni fotos
    Y no se abre ni se decide ningún caso de forma automática
```

### Escenario 2 — Aviso al agente
```gherkin
  Esquema del escenario: La verificación del agente se cierra con la app abierta
    Dado que el agente tiene la app abierta, la sesión activa y una verificación "Pendiente de revisión"
    Cuando la verificación <cierre>
    Entonces el teléfono vibra y la app avisa que esa verificación <cierre>
    Y el aviso no muestra la decisión, nombres ni fotos
    Cuando el agente toca el aviso desde el inicio o desde "Mis verificaciones"
    Entonces ve el detalle de esa verificación con los textos de resultado ya aprobados en HU-06

    Ejemplos:
      | cierre               |
      | ya fue revisada      |
      | venció sin revisión  |

  Escenario: El aviso llega mientras el agente hace otra consulta
    Dado que el agente está en una pantalla de placa, cámara, rostro o aviso al 105
    Cuando su verificación se cierra
    Entonces el aviso solo informa y no se puede abrir desde esa pantalla
    Y no se pierde nada de lo que estaba haciendo
    Y el aviso se queda, y se puede tocar al volver al inicio
```

### Escenario 3 — Error: la consulta automática falla
```gherkin
  Esquema del escenario: No se puede saber si hay novedades
    Dado que <usuario> tiene la app abierta y la sesión activa
    Cuando la consulta automática falla
    Entonces la app avisa de forma visible que <información> no se está actualizando, con la hora de la última actualización correcta
    Y no muestra "No hay coincidencias pendientes", un número de pendientes en cero ni un cambio de estado que el servidor no haya confirmado
    Cuando una consulta posterior responde bien
    Entonces ese aviso desaparece y se muestran los datos actuales
    Y la app avisa de <novedades> durante la falla

    Ejemplos:
      | usuario    | información                     | novedades                              |
      | el revisor | la lista de pendientes          | los casos que entraron y siguen pendientes |
      | el agente  | el estado de sus verificaciones | sus verificaciones que se cerraron     |
```

### Escenario 4 — Caso borde: sesión inactiva
```gherkin
  Esquema del escenario: La consulta automática no mantiene viva la sesión
    Dado que <usuario> tiene la app abierta, que sigue consultando sola
    Cuando pasa el tiempo máximo de inactividad sin que la persona toque la pantalla ni escriba
    Entonces la sesión se cierra, también en el servidor, y se piden credenciales de nuevo
    Y no quedan visibles casos, fotos, avisos ni número de pendientes
    Y la consulta automática se detiene

    Ejemplos:
      | usuario    |
      | el revisor |
      | el agente  |

  Escenario: Escribir cuenta como actividad
    Dado que un usuario escribe en un campo de texto sin tocar nada más
    Cuando pasa el tiempo máximo de inactividad contado desde su último toque, pero no desde lo último que escribió
    Entonces la sesión sigue activa en la app y en el servidor
    Y conserva lo que escribió
```

### Escenario 5 — Caso borde: su propia consulta
```gherkin
  Escenario: El revisor hizo la consulta que originó el caso
    Dado que un caso pendiente viene de una consulta hecha por el mismo usuario que revisa
    Cuando ese usuario tiene abierta la app
    Entonces el caso no aparece en su lista, no suma en su número de pendientes y no genera un aviso
    Cuando intenta ver el detalle o las fotos, o decidir, por otra vía
    Entonces el servidor lo rechaza, no entrega ningún dato del caso y registra el intento en la bitácora
    Y el caso sigue pendiente para otro revisor
```

### Escenario 6 — Caso borde: el revisor vuelve del segundo plano (supuesto del BA)
```gherkin
  Escenario: Entraron casos mientras la app estaba en segundo plano
    Dado que el revisor dejó la app en segundo plano y entraron casos nuevos
    Cuando vuelve a la app con la sesión todavía activa
    Entonces el número de pendientes se actualiza
    Y la app vibra y avisa una sola vez, aunque haya entrado más de un caso
    Y no avisa de los casos que ya no están pendientes

  Escenario: La sesión venció mientras la app estaba en segundo plano
    Dado que el revisor dejó la app en segundo plano y se cumplió el tiempo máximo de inactividad
    Cuando vuelve a la app
    Entonces se piden credenciales de nuevo, sin avisar ni mostrar casos
    Y al iniciar sesión ve el número de pendientes, sin vibración
```

## Supuestos
Los marcados *(HU-11)* son valores que el humano ya aprobó el 2026-12-16 para esa HU y aquí se mantienen. Los marcados *(BA)* son nuevos y se aprueban con esta HU.

- *(HU-11)* Se consulta cada 15 segundos, configurable, y el aviso de "no se está actualizando" sale desde el primer fallo.
- *(HU-11)* El tiempo de inactividad sigue en 10 minutos (PA #18). Quien solo espera, sin tocar la pantalla, pierde la sesión y deja de recibir avisos. Aquí no hay aviso previo: "¿Sigue ahí?" queda postergado con la web.
- *(HU-11)* Al iniciar sesión, los casos que ya estaban pendientes solo se cuentan. Si entran varios a la vez, hay una sola vibración.
- *(HU-11)* El agente que vuelve del segundo plano con la sesión activa recibe el aviso una vez; si debe iniciar sesión de nuevo, no hay aviso y ve el estado en "Mis verificaciones".
- *(BA)* El revisor sigue la misma regla al volver del segundo plano (Escenario 6): así no pierde un caso por atender otra app.
- *(BA)* Al tocar su aviso, el revisor va a la lista de pendientes, no directo al caso. Si está escribiendo un motivo, el aviso no lo interrumpe ni borra lo escrito.
- *(BA)* Textos, ya validados por UX para HU-11: "Nuevo caso pendiente de revisión", "N casos nuevos pendientes de revisión" (dos o más), "Su verificación V-xxxx ya fue revisada", "Su verificación V-xxxx venció sin revisión" y "El estado de sus verificaciones no se está actualizando. Última actualización: hh:mm". Para el revisor se propone "La lista de pendientes no se está actualizando. Última actualización: hh:mm"; UX lo validó.
- "App abierta" significa en primer plano y con la sesión iniciada. La regla "sin nombres ni fotos" es para los avisos; la lista y la comparación no cambian.
- Hoy un usuario tiene un solo rol (ADR-0003), así que el Escenario 5 no debería ocurrir; se comprueba igual, en el servidor.

## Conflictos con otras fuentes (documentados, no resueltos)
- **C8 — HU-06 E3 y CONTRATO-HU-06 §5 ("ninguna alerta", "sin badges, sonidos ni notificaciones").** Esta HU pide vibración, aviso y número justo en la app del revisor. Lectura propuesta: informan que hay trabajo pendiente; sigue prohibida toda alerta o acción operativa sobre la persona antes de la revisión. El ajuste propuesto en CONTRATO-HU-11 §7 mantenía la prohibición en la app y ya no sirve para el revisor.
- **C9 — CONTRATO-HU-01 §3 y §4.** Hoy toda solicitud cuenta como actividad, también la automática, y escribir no cuenta. Los dos puntos chocan con el Escenario 4. Solución técnica propuesta: ADR-0022.

## Puntos abiertos
- PRD PA #18: ¿cuál es el tiempo máximo de inactividad? *Mientras tanto:* 10 minutos.
- PRD PA #2: ¿quién revisa y debe hacerlo en tiempo real? *Mientras tanto:* revisor separado; los avisos no comprometen un tiempo de respuesta.

## Fuera de alcance
- Página web del revisor, sonido y aviso "¿Sigue ahí?" (postergados con HU-11).
- Notificaciones push o cualquier aviso con la app cerrada o en segundo plano.
- Cambios en los textos de resultado ya aprobados.
