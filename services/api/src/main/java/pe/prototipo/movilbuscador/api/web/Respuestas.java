package pe.prototipo.movilbuscador.api.web;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import tools.jackson.databind.json.JsonMapper;

/** Formato de error unico {codigo, mensaje, id_traza} (ADR-0007; {@code app/errores.py}). */
public final class Respuestas {

    public static final String CABECERA_TRAZA = "X-Id-Traza";

    private static final JsonMapper JSON = JsonMapper.builder().build();

    private Respuestas() {
    }

    /** {@code respuesta_error(estado)}: codigos estables por estado; lo demas es error interno (1.4). */
    public static ResponseEntity<Object> porEstado(int estado, HttpServletRequest request) {
        return ResponseEntity.status(estadoConocido(estado)).contentType(MediaType.APPLICATION_JSON)
                .body(cuerpoPorEstado(estado, FiltroTraza.idTraza(request)));
    }

    /** {@code _manejar_api}: el error de negocio, con WWW-Authenticate en el 401 (1.5). */
    public static ResponseEntity<Object> de(ErrorApi error, HttpServletRequest request) {
        ResponseEntity.BodyBuilder r = ResponseEntity.status(error.estado()).contentType(MediaType.APPLICATION_JSON);
        if (error.estado() == 401) {
            r.header(HttpHeaders.WWW_AUTHENTICATE, "Bearer");
        }
        return r.body(cuerpo(error, FiltroTraza.idTraza(request)));
    }

    public static Map<String, Object> cuerpo(ErrorApi error, String idTraza) {
        Map<String, Object> cuerpo = new LinkedHashMap<>();
        cuerpo.put("codigo", error.codigo());
        cuerpo.put("mensaje", error.mensaje());
        cuerpo.put("id_traza", idTraza);
        cuerpo.putAll(error.extra());
        return cuerpo;
    }

    static int estadoConocido(int estado) {
        return switch (estado) {
            case 404, 405, 422, 500 -> estado;
            default -> 500;
        };
    }

    static Map<String, Object> cuerpoPorEstado(int estado, String idTraza) {
        String[] cm = switch (estadoConocido(estado)) {
            case 404 -> new String[] {"NO_ENCONTRADO", "El recurso solicitado no existe."};
            case 405 -> new String[] {"METODO_NO_PERMITIDO", "El metodo no esta permitido para este recurso."};
            case 422 -> new String[] {"SOLICITUD_INVALIDA", "La solicitud no es valida."};
            default -> new String[] {"ERROR_INTERNO", "Ocurrio un error interno."};
        };
        Map<String, Object> cuerpo = new LinkedHashMap<>();
        cuerpo.put("codigo", cm[0]);
        cuerpo.put("mensaje", cm[1]);
        cuerpo.put("id_traza", idTraza);
        return cuerpo;
    }

    /** Escribe un error directo en la respuesta del servlet (fuera de Spring MVC). */
    public static void escribir(HttpServletResponse response, int estado, Map<String, Object> cuerpo) throws IOException {
        byte[] datos = json(cuerpo);
        response.setStatus(estado);
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        response.setContentLength(datos.length);
        response.getOutputStream().write(datos);
        response.flushBuffer();
    }

    public static byte[] json(Object valor) {
        return JSON.writeValueAsString(valor).getBytes(StandardCharsets.UTF_8);
    }
}
