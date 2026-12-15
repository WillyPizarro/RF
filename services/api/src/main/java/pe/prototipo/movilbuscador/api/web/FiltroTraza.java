package pe.prototipo.movilbuscador.api.web;

import java.io.IOException;
import java.util.UUID;

import jakarta.servlet.DispatcherType;
import jakarta.servlet.Filter;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.ServletRequest;
import jakarta.servlet.ServletResponse;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;

import pe.prototipo.movilbuscador.api.util.Py;

/**
 * Primer filtro de la cadena ({@code app/traza.py}): cada respuesta lleva X-Id-Traza (UUID) y
 * Cache-Control: no-store, una sola vez (1.7), y cada pedido deja una linea de log JSON
 * {@code solicitud} (1.8). Una excepcion que llega hasta aqui es 500 ERROR_INTERNO con el formato
 * de error y una linea {@code error_no_controlado} sin datos (1.6).
 */
public class FiltroTraza implements Filter {

    static final String ATRIBUTO = FiltroTraza.class.getName() + ".id";

    private static final Logger LOG_SOLICITUD = LoggerFactory.getLogger("api.solicitud");
    private static final Logger LOG_ERROR = LoggerFactory.getLogger("api.solicitud");

    /** El id de traza del pedido en curso ("" fuera de un pedido). */
    public static String idTraza(HttpServletRequest request) {
        Object id = request.getAttribute(ATRIBUTO);
        return id == null ? "" : id.toString();
    }

    /** Camino del pedido decodificado, como {@code request.url.path} de Starlette. */
    public static String camino(HttpServletRequest request) {
        String uri = request.getRequestURI();
        String contexto = request.getContextPath();
        if (contexto != null && !contexto.isEmpty() && uri.startsWith(contexto)) {
            uri = uri.substring(contexto.length());
        }
        return Py.unquote(uri);
    }

    static void ponerCabeceras(HttpServletResponse response, String idTraza) {
        response.setHeader(Respuestas.CABECERA_TRAZA, idTraza);
        // Ninguna respuesta de la API se guarda en caches HTTP (CONTRATO-HU-04 v4, ADR-0013).
        response.setHeader("Cache-Control", "no-store");
    }

    @Override
    public void doFilter(ServletRequest req, ServletResponse res, FilterChain chain) throws IOException, ServletException {
        HttpServletRequest request = (HttpServletRequest) req;
        HttpServletResponse response = (HttpServletResponse) res;
        Object existente = request.getAttribute(ATRIBUTO);
        if (existente != null || request.getDispatcherType() != DispatcherType.REQUEST) {
            // Despacho de error de Tomcat del mismo pedido: mismas cabeceras, sin otra linea de log.
            if (existente != null) {
                ponerCabeceras(response, existente.toString());
            }
            chain.doFilter(req, res);
            return;
        }
        String idTraza = UUID.randomUUID().toString();
        request.setAttribute(ATRIBUTO, idTraza);
        MDC.put("id_traza", idTraza);
        long inicio = System.nanoTime();
        try {
            ponerCabeceras(response, idTraza);
            try {
                if (!Desvio.responder(request, response)) {
                    chain.doFilter(Desvio.conBarraDecodificada(request), res);
                }
            } catch (Exception e) {
                LOG_ERROR.atError().setCause(e).log("error_no_controlado");
                if (!response.isCommitted()) {
                    response.reset();
                    ponerCabeceras(response, idTraza);
                    Respuestas.escribir(response, 500, Respuestas.cuerpoPorEstado(500, idTraza));
                }
            }
            if (!response.isCommitted()) {
                ponerCabeceras(response, idTraza);
            }
            double duracion = Math.round((System.nanoTime() - inicio) / 100_000.0) / 10.0;
            LOG_SOLICITUD.atInfo()
                    .addKeyValue("metodo", request.getMethod())
                    .addKeyValue("ruta", camino(request))
                    .addKeyValue("estado", response.getStatus())
                    .addKeyValue("duracion_ms", duracion)
                    .log("solicitud");
        } finally {
            MDC.remove("id_traza");
        }
    }
}
