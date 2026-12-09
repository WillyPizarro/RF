package pe.prototipo.movilbuscador.api.web;

import java.util.Optional;
import java.util.Set;

import jakarta.servlet.DispatcherType;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpHeaders;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;
import org.springframework.web.servlet.HandlerMapping;
import org.springframework.web.servlet.NoHandlerFoundException;

/**
 * HEAD y OPTIONS como en Starlette (V16): Spring MVC responde HEAD con el GET y OPTIONS con 200;
 * la API en Python responde 405 con Allow (salvo HEAD en /openapi.json) o 404 si el camino no existe.
 * Corre despues de resolver la ruta y antes de cualquier control de sesion. Ademas comprueba que el
 * handler que eligio Spring sea el de la ruta que elige Starlette.
 */
public class InterceptorMetodos implements HandlerInterceptor {

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) throws Exception {
        if (request.getDispatcherType() != DispatcherType.REQUEST) {
            return true;
        }
        String metodo = request.getMethod();
        if (handler instanceof HandlerMethod) {
            // Garantia general (CONTRATO-API-JAVA 1.4): el handler que eligio Spring es el de la ruta
            // que elige Starlette para el mismo camino y metodo. Si no, nunca se ejecuta: 500.
            Object elegido = request.getAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE);
            Optional<String> esperado = Rutas.plantilla(FiltroTraza.camino(request), metodo);
            if (esperado.isEmpty() || !esperado.get().equals(elegido)) {
                throw new IllegalStateException("handler distinto del de Starlette: " + elegido + " / " + esperado);
            }
        }
        if (!"HEAD".equals(metodo) && !"OPTIONS".equals(metodo)) {
            return true;
        }
        Optional<Set<String>> metodos = Rutas.metodos(FiltroTraza.camino(request));
        if (metodos.isEmpty()) {
            throw new NoHandlerFoundException(metodo, request.getRequestURI(), new HttpHeaders());
        }
        if (!Rutas.completa(FiltroTraza.camino(request), metodo)) {
            throw new ManejadorErrores.MetodoNoPermitido();
        }
        return true;
    }
}
