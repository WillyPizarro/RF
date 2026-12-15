package pe.prototipo.movilbuscador.api.web;

import java.util.Set;

import jakarta.servlet.http.HttpServletRequest;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.ErrorResponse;
import org.springframework.web.HttpRequestMethodNotSupportedException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.servlet.NoHandlerFoundException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

/**
 * Toda excepcion que sale de un controlador se responde con el formato de error del contrato
 * (ADR-0021 punto 6; {@code app/errores.py}). Nunca HTML ni la traza de la pila (1.6).
 */
@RestControllerAdvice
@Order(Ordered.HIGHEST_PRECEDENCE)
public class ManejadorErrores {

    private static final Logger LOG = LoggerFactory.getLogger("api.solicitud");

    @ExceptionHandler(ErrorApi.class)
    public ResponseEntity<Object> errorApi(ErrorApi error, HttpServletRequest request) {
        return Respuestas.de(error, request);
    }

    /** 405 con Allow de la primera ruta cuyo camino coincide, como Starlette (1.4, V16). */
    @ExceptionHandler(HttpRequestMethodNotSupportedException.class)
    public ResponseEntity<Object> metodo(HttpRequestMethodNotSupportedException e, HttpServletRequest request) {
        return metodoNoPermitido(request);
    }

    @ExceptionHandler(MetodoNoPermitido.class)
    public ResponseEntity<Object> metodoPropio(MetodoNoPermitido e, HttpServletRequest request) {
        return metodoNoPermitido(request);
    }

    @ExceptionHandler({NoHandlerFoundException.class, NoResourceFoundException.class})
    public ResponseEntity<Object> noEncontrado(Exception e, HttpServletRequest request) {
        // Camino de la tabla de rutas sin controlador para este metodo (p. ej. /v1/bitacora/{x}, V20): 405.
        Set<String> metodos = Rutas.metodos(FiltroTraza.camino(request)).orElse(Set.of());
        if (!metodos.isEmpty() && !Rutas.completa(FiltroTraza.camino(request), request.getMethod())) {
            return metodoNoPermitido(request);
        }
        return Redireccion.barraFinal(request).orElseGet(() -> Respuestas.porEstado(404, request));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<Object> cualquiera(Exception e, HttpServletRequest request) {
        if (e instanceof ErrorResponse respuesta) {
            // Errores que genera el framework: 404, 405 y 422 con su codigo; cualquier otro, 500 (1.4).
            return Respuestas.porEstado(respuesta.getStatusCode().value(), request);
        }
        LOG.atError().setCause(e).log("error_no_controlado");
        return Respuestas.porEstado(500, request);
    }

    private static ResponseEntity<Object> metodoNoPermitido(HttpServletRequest request) {
        Set<String> metodos = Rutas.metodos(FiltroTraza.camino(request)).orElse(Set.of());
        if (metodos.isEmpty()) {
            return Respuestas.porEstado(404, request);
        }
        ResponseEntity<Object> base = Respuestas.porEstado(405, request);
        return ResponseEntity.status(HttpStatus.METHOD_NOT_ALLOWED)
                .headers(base.getHeaders())
                .header(HttpHeaders.ALLOW, Rutas.allow(metodos))
                .body(base.getBody());
    }

    /** HEAD u OPTIONS sobre una ruta que no los acepta (V16). */
    public static class MetodoNoPermitido extends RuntimeException {
        public MetodoNoPermitido() {
            super("metodo no permitido", null, false, false);
        }
    }
}
