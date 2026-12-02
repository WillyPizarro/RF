package pe.prototipo.movilbuscador.api.util;

import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.LinkedHashMap;
import java.util.Map;

import ch.qos.logback.classic.Level;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.classic.spi.IThrowableProxy;
import ch.qos.logback.core.CoreConstants;
import ch.qos.logback.core.LayoutBase;
import org.slf4j.event.KeyValuePair;
import tools.jackson.databind.json.JsonMapper;

/**
 * Una linea JSON por evento, con la misma forma que {@code app/registro.py} (ADR-0014,
 * CONTRATO-API-JAVA 1.8): ts, nivel, logger, mensaje, id_traza (si hay) y los campos extra.
 * Nunca se registran claves, tokens, imagenes ni la configuracion; de una excepcion solo sale el
 * nombre de su clase, sin mensaje ni traza de la pila.
 */
public class FormatoJson extends LayoutBase<ILoggingEvent> {

    private static final JsonMapper JSON = JsonMapper.builder().build();

    @Override
    public String doLayout(ILoggingEvent evento) {
        Map<String, Object> datos = new LinkedHashMap<>();
        datos.put("ts", Py.isoformat(OffsetDateTime.ofInstant(Instant.ofEpochMilli(evento.getTimeStamp()), ZoneOffset.UTC)));
        datos.put("nivel", nivel(evento.getLevel()));
        datos.put("logger", evento.getLoggerName());
        datos.put("mensaje", evento.getFormattedMessage());
        String traza = evento.getMDCPropertyMap().get("id_traza");
        if (traza != null && !traza.isEmpty()) {
            datos.put("id_traza", traza);
        }
        if (evento.getKeyValuePairs() != null) {
            for (KeyValuePair par : evento.getKeyValuePairs()) {
                datos.put(par.key, par.value);
            }
        }
        IThrowableProxy error = evento.getThrowableProxy();
        if (error != null) {
            String clase = error.getClassName();
            datos.put("excepcion", clase.substring(clase.lastIndexOf('.') + 1));
        }
        return JSON.writeValueAsString(datos) + CoreConstants.LINE_SEPARATOR;
    }

    private static String nivel(Level nivel) {
        return switch (nivel.toInt()) {
            case Level.WARN_INT -> "WARNING";
            case Level.ERROR_INT -> "ERROR";
            case Level.DEBUG_INT, Level.TRACE_INT -> "DEBUG";
            default -> "INFO";
        };
    }
}
