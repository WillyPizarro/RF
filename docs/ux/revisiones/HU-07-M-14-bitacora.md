# Revisión UX — BIT-01 sin "PA 24" y valores crudos en la bitácora (M-14)

**Encargo:** LEAD, M-14 (2026-12-15), `docs/contratos/ENCARGO-HU-09.md` (commit `090722c`), más la ampliación del mismo día (el PM aprobó poner textos a los resultados de rostro en BIT-01 y BIT-02; solo etiquetas de la app).
**Material:** `BIT-01-sin-PA24.png` (`flutter_test`, fuera del repositorio), el cambio de DEV-A `6b9bd6f` y CONTRATO-HU-07 v8. Para la parte 2 leí el código de la app y de la API en Java. No corrí pruebas.

## 1. BIT-01 sin "PA 24": VISTO

- La etiqueta ya no está. "Filtros ▾" queda a la izquierda, con el mismo recuadro y el mismo alto, y sin hueco raro.
- La lista, "SINTÉTICO" y las etiquetas de tipo y de resultado no cambian.
- El cambio de DEV-A solo quita ese recuadro. El panel desplegado no sale en la captura.
- Documentos alineados: `../wireframes/HU-07-bitacora-consultas.md`, `../README.md` (fila del PA 24) y `../bolt-prompt.md`. El PA 24 sigue abierto en los documentos.

## 2. Valores crudos de la API en BIT-01 y BIT-02

**No están en los wireframes.** Ahí se dibujaron textos para personas ("Posible coincidencia", "Descart."). CONTRATO-HU-07 §5 solo da etiquetas para los cuatro resultados de placa: es un vacío del contrato, no un error de DEV-A. **Conviene traducirlos**, sobre todo porque la regla 1 fija las tres frases también para la bitácora y "candidato" no es ninguna de ellas.

### Textos para el contrato

| Valor | Texto en BIT-01 y BIT-02 | De dónde sale |
|---|---|---|
| `candidato` | Posible coincidencia — requiere revisión | Regla 1, como ROS-05 (fijado por el LEAD) |
| `no_concluyente` | No concluyente — verifique por otros medios | Regla 1, como ROS-06 y VER-02. El mismo texto para la verificación y para la decisión |
| `sin_coincidencia` | Sin coincidencia en la lista consultada | Regla 1, como ROS-07 (fijado por el LEAD) |
| `captura_rechazada` | Captura rechazada | Etiqueta del tipo de evento, v7 (fijado por el LEAD) |
| `confirmar` | Coincidencia confirmada por el revisor | VER-02, sin "Revisión:" |
| `descartar` | Coincidencia descartada por el revisor | VER-02, sin "Revisión:" |
| cualquier otro | Resultado no reconocido | Regla 7 |

### Las tres preguntas del LEAD

1. **Decisiones iguales a los botones del revisor: NO de acuerdo.** Propongo los textos de VER-02 (tabla de arriba). Razones:
   - "Confirmar coincidencia" y "Descartar" son acciones: están bien en un botón. La bitácora cuenta algo que ya pasó, y "Resultado: Descartar" se lee como una tarea pendiente.
   - No son textos nuevos: CONTRATO-HU-06 §6 ya los aprobó para VER-02. Así el agente y el supervisor leen lo mismo sobre la misma decisión.
   - `no_concluyente` lleva la frase completa en los dos eventos, que es la de la regla 1. **No hace falta distinguirlo por tipo de evento:** BIT-01 y BIT-02 ya muestran "Verificación de rostro" o "Decisión de revisión" arriba. Basta una tabla y hay menos que probar.
   - La pantalla del revisor (REV-02 a REV-04) no cambia. "Coincidencia confirmada por el revisor" sigue sujeta al PA 28, como en VER-02.
2. **"Resultado no reconocido" para un valor desconocido: de acuerdo.** No afirma nada sobre la persona ni el vehículo y no muestra un código suelto. Va en BIT-01 y en BIT-02. Si el registro no trae resultado, no se muestra la línea, como hoy: no es lo mismo que un valor desconocido.
3. **No agregar opciones al filtro "Resultado" ahora: de acuerdo.** Las opciones salen hoy de la misma tabla que las etiquetas (`pantalla_bitacora.dart:395`), así que hay que separarlas; si no, aparecerían seis opciones nuevas sin querer. **Queda anotado:** el supervisor no puede filtrar por resultado de rostro ni por decisión; sí puede usar "Tipo" ("Verificación de rostro", "Decisión de revisión"). Se revisa junto con el PA 24.

### Códigos de error (`FUENTE_NO_DISPONIBLE` y otros)

Quedan como están, por decisión del PM, y me parece aceptable: solo salen en BIT-02, con su rótulo "Código de error", y le sirven a soporte. Para más adelante propongo el texto primero y el código entre paréntesis, por ejemplo "Fuente no disponible (FUENTE_NO_DISPONIBLE)".

### Pendiente

El visto de la parte 1 **no cubre** estos textos: falta verlos en una captura de BIT-01 y BIT-02. Los sumo al wireframe de HU-07 cuando estén en el contrato.

## 3. M-16: textos de los resultados (CONTRATO-HU-07 v9). VISTO

**Material:** `BIT-01-resultados.png` y `BIT-02-resultado.png` (`flutter_test`, fuera del repositorio) y el cambio de DEV-A `44e1b54`. No corrí pruebas.

- **BIT-01:** se ven los siete textos, exactos y con la raya larga: los seis valores nuevos y "Resultado no reconocido". Ninguno se corta ni muestra el valor de la API.
- **BIT-02:** "Resultado: Posible coincidencia — requiere revisión". Pasa a una segunda línea sin cortarse.
- **Solo en el código, sin captura:** el filtro "Resultado" conserva sus cuatro opciones, en una tabla aparte, y `no_concluyente` usa el mismo texto en los dos eventos.
- Los textos ya están en `../wireframes/HU-07-bitacora-consultas.md`.

**Observaciones (0 BLOQUEA):**
1. **MEJORA — BIT-02 muestra "Intervencion policial", sin tilde.** No es de la M-16: ya estaba. No es un dato de la captura: la app arma el motivo desde el código `intervencion_policial` (`pantalla_bitacora.dart:59`), y el catálogo dice "Intervención policial", que es lo que se ve en PLA-05. De los cinco motivos, solo cambia este. Es una falta de ortografía a la vista del supervisor, en el motivo que se usó en la sesión del S23. Convendría corregirla antes de la demo; si se hace ahora, tendría que entrar antes de la suite. Lo decide el LEAD.
2. **OPCIONAL — "Captura rechazada" sale dos veces,** como tipo y como resultado. Se acepta: es correcto y es el texto del contrato.
