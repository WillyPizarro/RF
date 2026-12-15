package pe.prototipo.movilbuscador.api.web;

import java.nio.charset.StandardCharsets;
import java.util.Optional;

import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;

/**
 * Redireccion de la barra final de Starlette ({@code redirect_slashes}, V17): si ninguna ruta
 * coincide con el camino y el camino sin las barras finales si coincide (con cualquier metodo),
 * 307 a la URL sin la barra.
 */
final class Redireccion {

    // Caracteres que RedirectResponse no codifica: quote(url, safe=":/%#?=@[]!$&'()*+,;").
    private static final String SEGUROS = ":/%#?=@[]!$&'()*+,;";

    private Redireccion() {
    }

    static Optional<ResponseEntity<Object>> barraFinal(HttpServletRequest request) {
        String camino = FiltroTraza.camino(request);
        if (camino.equals("/") || !camino.endsWith("/")) {
            return Optional.empty();
        }
        int fin = camino.length();
        while (fin > 0 && camino.charAt(fin - 1) == '/') {
            fin--;
        }
        String sinBarra = camino.substring(0, fin);
        if (!Rutas.existe(sinBarra)) {
            return Optional.empty();
        }
        return Optional.of(ResponseEntity.status(HttpStatus.TEMPORARY_REDIRECT)
                .header(HttpHeaders.LOCATION, quote(url(request, sinBarra)))
                .build());
    }

    /** {@code URL(scope=...)} de Starlette. */
    private static String url(HttpServletRequest request, String camino) {
        String ruta = camino.replace("?", "%3F").replace("#", "%23").replace("\\", "%5C");
        String host = request.getHeader("Host");
        String netloc;
        if (host != null && !host.isEmpty()) {
            netloc = host;
        } else {
            int puerto = request.getServerPort();
            boolean porDefecto = ("http".equals(request.getScheme()) && puerto == 80)
                    || ("https".equals(request.getScheme()) && puerto == 443);
            netloc = porDefecto ? request.getServerName() : request.getServerName() + ":" + puerto;
        }
        String query = request.getQueryString();
        return request.getScheme() + "://" + netloc + ruta + (query != null && !query.isEmpty() ? "?" + query : "");
    }

    /** {@code urllib.parse.quote(url, safe=SEGUROS)}. */
    private static String quote(String s) {
        StringBuilder sb = new StringBuilder();
        for (byte b : s.getBytes(StandardCharsets.UTF_8)) {
            int c = b & 0xFF;
            if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')
                    || c == '_' || c == '.' || c == '-' || c == '~' || SEGUROS.indexOf(c) >= 0) {
                sb.append((char) c);
            } else {
                sb.append('%').append(String.format("%02X", c));
            }
        }
        return sb.toString();
    }
}
