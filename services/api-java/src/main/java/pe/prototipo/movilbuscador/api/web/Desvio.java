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

    /**
     * Decide como el enrutador de Starlette, con el camino como lo ve Starlette, antes de Spring: si no
     * es una ruta, 307 por la barra final o 404; si es una ruta pero no con este metodo, 405. En los dos
     * casos responde y devuelve true. Asi Spring solo ve pedidos que en Python llegan a un handler (p.
     * ej. nunca /v1/revisiones/a%2Fb, que Spring tomaria como un {id}).
     */
    static boolean responder(HttpServletRequest request, HttpServletResponse response) throws IOException {
        String camino = FiltroTraza.camino(request);
        var metodos = Rutas.metodos(camino);
        if (metodos.isEmpty()) {
            escribir(request, response);
            return true;
        }
        if (!Rutas.completa(camino, request.getMethod())) {
            // Coincidencia parcial de Starlette: 405 con el Allow de la primera ruta cuyo camino
            // coincide (1.4, V16). Spring no llega a elegir handler: con POST /v1/consultas/placa;x
            // quitaria el ;x y llegaria a la consulta de placa, que Python nunca alcanza.
            response.setHeader(HttpHeaders.ALLOW, Rutas.allow(metodos.get()));
            Respuestas.escribir(response, 405, Respuestas.cuerpoPorEstado(405, FiltroTraza.idTraza(request)));
            return true;
        }
        return false;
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
