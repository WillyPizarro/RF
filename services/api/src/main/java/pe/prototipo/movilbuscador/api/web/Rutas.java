package pe.prototipo.movilbuscador.api.web;

import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Las rutas de la API en el mismo orden en que las registra la API en Python ({@code app/main.py}).
 * Sirven para responder como el enrutador de Starlette lo que Spring MVC resuelve distinto:
 *
 * <ul>
 *   <li>405 con {@code Allow} de la primera ruta cuyo camino coincide (V16, 1.4);</li>
 *   <li>HEAD y OPTIONS sobre rutas que solo tienen GET: 405, no 200 (V16). {@code /openapi.json} es
 *       una ruta de Starlette y si acepta HEAD;</li>
 *   <li>la redireccion 307 de la barra final (V17).</li>
 * </ul>
 */
public final class Rutas {

    record Ruta(String plantilla, Pattern camino, Set<String> metodos) {
    }

    // Parametro de camino de Starlette: [^/]+
    private static final List<Ruta> RUTAS = List.of(
            ruta("/openapi.json", "GET", "HEAD"),
            ruta("/v1/salud", "GET"),
            ruta("/v1/auth/login", "POST"),
            ruta("/v1/auth/refresh", "POST"),
            ruta("/v1/auth/logout", "POST"),
            ruta("/v1/me", "GET"),
            ruta("/v1/motivos", "GET"),
            ruta("/v1/consultas/placa", "POST"),
            ruta("/v1/consultas/rostro", "POST"),
            ruta("/v1/revisiones", "GET"),
            ruta("/v1/revisiones/{id}", "GET"),
            ruta("/v1/revisiones/{id}/captura", "GET"),
            ruta("/v1/revisiones/{id}/referencia/{orden}", "GET"),
            ruta("/v1/revisiones/{id}/decision", "POST"),
            ruta("/v1/consultas", "GET"),
            ruta("/v1/consultas/{id}", "GET"),
            // HU-09 (CONTRATO-HU-09 v1.4): la API en Python no la tiene. Como en FastAPI con @get y @post,
            // son dos rutas: un metodo que no esta da 405 con el Allow de la primera (GET).
            ruta("/v1/consultas/{id}/aviso-105", "GET"),
            ruta("/v1/consultas/{id}/aviso-105", "POST"),
            ruta("/v1/consultas/{id}/referencia/{orden}", "GET"),
            ruta("/v1/bitacora", "GET"),
            ruta("/v1/bitacora/{registro}", "GET"));

    private Rutas() {
    }

    private static Ruta ruta(String plantilla, String... metodos) {
        String regex = "^" + Pattern.quote(plantilla).replaceAll("\\{[a-z]+}", "\\\\E[^/]+\\\\Q") + "$";
        return new Ruta(plantilla, Pattern.compile(regex, Pattern.DOTALL), Set.of(metodos));
    }

    /** Metodos de la primera ruta cuyo camino coincide (lo que Starlette pone en Allow). */
    public static Optional<Set<String>> metodos(String camino) {
        for (Ruta r : RUTAS) {
            if (r.camino().matcher(camino).matches()) {
                return Optional.of(r.metodos());
            }
        }
        return Optional.empty();
    }

    /**
     * Coincidencia completa de Starlette: alguna ruta acepta ese camino con ese metodo. Starlette la
     * prefiere a una coincidencia parcial anterior (p. ej. GET /v1/consultas/placa va a
     * /v1/consultas/{id} y no da 405 por POST /v1/consultas/placa).
     */
    public static boolean completa(String camino, String metodo) {
        for (Ruta r : RUTAS) {
            if (r.metodos().contains(metodo) && r.camino().matcher(camino).matches()) {
                return true;
            }
        }
        return false;
    }

    /**
     * Plantilla de la ruta que Starlette elige para ese camino y ese metodo: la primera que coincide
     * completa. Es la misma cadena que el {@code @GetMapping}/{@code @PostMapping} del handler en Java.
     */
    public static Optional<String> plantilla(String camino, String metodo) {
        for (Ruta r : RUTAS) {
            if (r.metodos().contains(metodo) && r.camino().matcher(camino).matches()) {
                return Optional.of(r.plantilla());
            }
        }
        return Optional.empty();
    }

    /** Hay alguna ruta (con cualquier metodo) para ese camino. */
    public static boolean existe(String camino) {
        return metodos(camino).isPresent();
    }

    /** Valor de Allow como lo arma Starlette: ", ".join(metodos). */
    public static String allow(Set<String> metodos) {
        // Con un solo metodo no hay orden que elegir; /openapi.json (GET y HEAD) sale como "GET, HEAD".
        return metodos.size() == 1 ? metodos.iterator().next() : "GET, HEAD";
    }
}
