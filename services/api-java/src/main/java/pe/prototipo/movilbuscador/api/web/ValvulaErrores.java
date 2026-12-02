package pe.prototipo.movilbuscador.api.web;

import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

import org.apache.catalina.connector.Request;
import org.apache.catalina.connector.Response;
import org.apache.catalina.valves.ErrorReportValve;

/**
 * Lo que Tomcat rechaza antes de llegar a Spring (URL mal codificada, cabeceras invalidas) sale con
 * el formato de error del contrato, nunca con la pagina HTML de Tomcat (ADR-0021 punto 6, N4).
 */
public class ValvulaErrores extends ErrorReportValve {

    public ValvulaErrores() {
        setShowReport(false);
        setShowServerInfo(false);
    }

    @Override
    protected void report(Request request, Response response, Throwable error) {
        int estado = response.getStatus();
        if (estado < 400 || response.getContentWritten() > 0 || !response.setErrorReported()) {
            return;
        }
        Object atributo = request.getAttribute(FiltroTraza.ATRIBUTO);
        String idTraza = atributo != null ? atributo.toString() : UUID.randomUUID().toString();
        try {
            int conocido = Respuestas.estadoConocido(estado);
            response.setStatus(conocido);
            response.setHeader(Respuestas.CABECERA_TRAZA, idTraza);
            response.setHeader("Cache-Control", "no-store");
            response.setContentType("application/json");
            response.setCharacterEncoding(StandardCharsets.UTF_8.name());
            Writer escritor = response.getReporter();
            if (escritor != null) {
                escritor.write(new String(Respuestas.json(Respuestas.cuerpoPorEstado(conocido, idTraza)),
                        StandardCharsets.UTF_8));
                response.finishResponse();
            }
        } catch (Exception | LinkageError e) {
            // Nada mas que hacer: la conexion ya no sirve.
        }
    }
}
