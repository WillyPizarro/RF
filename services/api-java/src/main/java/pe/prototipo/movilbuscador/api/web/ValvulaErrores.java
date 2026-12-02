package pe.prototipo.movilbuscador.api.web;

import java.io.OutputStream;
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
            // Tomcat rechaza con 400 caminos que Starlette si recibe (%XX invalido, bytes que no son
            // UTF-8, barra invertida): si el camino no es una ruta, 307 por la barra final o 404.
            if (estado == 400 && request.getRequestURI() != null && !Rutas.existe(FiltroTraza.camino(request))) {
                var redireccion = Redireccion.barraFinal(request);
                if (redireccion.isPresent()) {
                    response.setStatus(307);
                    response.setHeader(Respuestas.CABECERA_TRAZA, idTraza);
                    response.setHeader("Cache-Control", "no-store");
                    response.setHeader("Location", redireccion.get().getHeaders().getFirst("Location"));
                    response.setContentLength(0);
                    response.finishResponse();
                    return;
                }
                estado = 404;
            }
            int conocido = Respuestas.estadoConocido(estado);
            byte[] cuerpo = Respuestas.json(Respuestas.cuerpoPorEstado(conocido, idTraza));
            response.setStatus(conocido);
            response.setHeader(Respuestas.CABECERA_TRAZA, idTraza);
            response.setHeader("Cache-Control", "no-store");
            // Como Starlette: "application/json", sin charset (por eso bytes y no el Writer).
            response.setHeader("Content-Type", "application/json");
            response.setContentLength(cuerpo.length);
            OutputStream salida = response.getOutputStream();
            salida.write(cuerpo);
            salida.flush();
            response.finishResponse();
        } catch (Exception | LinkageError e) {
            // Nada mas que hacer: la conexion ya no sirve.
        }
    }
}
