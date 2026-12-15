package pe.prototipo.movilbuscador.api.web;

import jakarta.servlet.DispatcherType;
import jakarta.servlet.RequestDispatcher;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.boot.webmvc.error.ErrorController;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Reemplaza la pagina de error de Spring Boot (C7): los errores que Tomcat despacha a /error salen
 * con el formato del contrato (1.4). Pedida directamente, /error no es una ruta de la API: 404.
 */
@RestController
public class ControladorError implements ErrorController {

    @RequestMapping("/error")
    public ResponseEntity<Object> error(HttpServletRequest request) {
        if (request.getDispatcherType() == DispatcherType.ERROR) {
            Object estado = request.getAttribute(RequestDispatcher.ERROR_STATUS_CODE);
            return Respuestas.porEstado(estado instanceof Integer e ? e : 500, request);
        }
        return Respuestas.porEstado(404, request);
    }
}
