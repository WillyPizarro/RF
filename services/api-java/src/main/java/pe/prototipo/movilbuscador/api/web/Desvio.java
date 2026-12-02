package pe.prototipo.movilbuscador.api.web;

import java.io.IOException;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpHeaders;

/**
 * Caminos que Tomcat normaliza o rechaza y Starlette no (/./, /../, ;x, //, %2F, %XX invalido, bytes
 * que no son UTF-8). Starlette enruta el camino decodificado tal cual: si no hay ruta, 307 por la
 * barra final (V17) o 404. Aqui se decide igual, con el camino como lo ve Starlette.
 */
final class Desvio {

    private Desvio() {
    }

    /** El camino que enruta Spring (ya normalizado por Tomcat). */
    private static String normalizado(HttpServletRequest request) {
        String info = request.getPathInfo();
        return request.getServletPath() + (info != null ? info : "");
    }

    /** Si el camino de Starlette difiere del normalizado y no es una ruta: responde y devuelve true. */
    static boolean responder(HttpServletRequest request, HttpServletResponse response) throws IOException {
        String camino = FiltroTraza.camino(request);
        if (camino.equals(normalizado(request)) || Rutas.existe(camino)) {
            return false;
        }
        escribir(request, response);
        return true;
    }

    /**
     * Un %2F que, decodificado, da una ruta (p. ej. /v1%2Fsalud): uvicorn la sirve. Spring enruta sobre
     * la URI cruda por segmentos y no la encontraria: se le pasa la URI con la barra ya decodificada.
     */
    static HttpServletRequest conBarraDecodificada(HttpServletRequest request) {
        String uri = request.getRequestURI();
        if (uri == null || !uri.toLowerCase(java.util.Locale.ROOT).contains("%2f")) {
            return request;
        }
        String camino = FiltroTraza.camino(request);
        if (!Rutas.existe(camino)) {
            return request;
        }
        String cruda = uri.replace("%2F", "/").replace("%2f", "/");
        return new jakarta.servlet.http.HttpServletRequestWrapper(request) {
            @Override
            public String getRequestURI() {
                return cruda;
            }

            @Override
            public StringBuffer getRequestURL() {
                return new StringBuffer(getScheme() + "://" + getServerName() + ":" + getServerPort() + cruda);
            }
        };
    }

    /** 307 por la barra final o 404, para un camino que no es una ruta. */
    static void escribir(HttpServletRequest request, HttpServletResponse response) throws IOException {
        var redireccion = Redireccion.barraFinal(request);
        if (redireccion.isPresent()) {
            response.setStatus(307);
            response.setHeader(HttpHeaders.LOCATION, redireccion.get().getHeaders().getFirst(HttpHeaders.LOCATION));
            response.setContentLength(0);
            return;
        }
        Respuestas.escribir(response, 404, Respuestas.cuerpoPorEstado(404, FiltroTraza.idTraza(request)));
    }
}
