package pe.prototipo.movilbuscador.api.auth;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Pattern;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.util.JsonPython;
import pe.prototipo.movilbuscador.api.util.Py;
import pe.prototipo.movilbuscador.api.web.ErrorApi;

/**
 * Cliente de Supabase Auth (GoTrue), solo desde la API ({@code app/supabase_auth.py}, ADR-0003 §3).
 * La API valida la clave con el grant {@code password} y cierra de inmediato la sesion de Supabase
 * que eso abre: la sesion de la app la emite y controla la API. Unica implementacion de
 * {@link VerificadorCredenciales} (CONTRATO-API-JAVA v1.10).
 */
@Component
public class SupabaseAuth implements VerificadorCredenciales {

    private static final Logger LOG = LoggerFactory.getLogger("api.auth");

    public static final String DOMINIO_CORREO = "usuarios.movil-buscador.test";
    private static final Pattern USUARIO_VALIDO = Pattern.compile("^[a-z0-9][a-z0-9._-]{0,63}$");

    private final Config config;
    private final RestClient cliente;

    public SupabaseAuth(Config config) {
        this.config = config;
        Duration tope = Duration.ofMillis(Math.round(config.timeoutAuthS() * 1000));
        JdkClientHttpRequestFactory fabrica = new JdkClientHttpRequestFactory(
                HttpClient.newBuilder().connectTimeout(tope).followRedirects(HttpClient.Redirect.NEVER).build());
        fabrica.setReadTimeout(tope);
        this.cliente = RestClient.builder().requestFactory(fabrica).build();
    }

    public static String normalizarUsuario(String usuario) {
        return Py.lower(Py.strip(usuario));
    }

    public static String correoDe(String usuario) {
        return normalizarUsuario(usuario) + "@" + DOMINIO_CORREO;
    }

    private record Respuesta(int estado, byte[] cuerpo) {
    }

    /**
     * {@code clave_valida}: true si Supabase Auth acepta la clave. Un error de Supabase no es "clave
     * incorrecta": lanza SERVICIO_NO_DISPONIBLE (regla 7).
     */
    @Override
    public boolean claveValida(String usuario, String clave) {
        if (!USUARIO_VALIDO.matcher(normalizarUsuario(usuario)).matches()) {
            return false;
        }
        Respuesta r;
        try {
            Map<String, Object> cuerpo = new LinkedHashMap<>();
            cuerpo.put("email", correoDe(usuario));
            cuerpo.put("password", clave);
            r = cliente.post().uri(config.authUrl() + "/token?grant_type=password")
                    .headers(h -> cabeceras(null).forEach(h::set))
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(cuerpo)
                    .exchange((pedido, respuesta) -> new Respuesta(respuesta.getStatusCode().value(),
                            respuesta.getBody().readAllBytes()));
        } catch (ResourceAccessException e) {
            LOG.atWarn().addKeyValue("tipo", tipo(e)).log("auth_no_disponible");
            throw ErrorApi.servicioNoDisponible();
        }
        if (r.estado() == 200) {
            Object token;
            try {
                Object datos = JsonPython.leer(r.cuerpo());
                if (!(datos instanceof Map<?, ?> mapa)) {
                    throw new IllegalStateException("respuesta de Auth sin objeto");
                }
                token = mapa.get("access_token");
            } catch (JsonPython.ErrorSintaxis | JsonPython.ErrorCodificacion e) {
                throw new IllegalStateException("respuesta de Auth que no es JSON");
            }
            if (verdadero(token)) {
                try { // cierra la sesion de Supabase; la sesion de la app es de la API
                    cliente.post().uri(config.authUrl() + "/logout")
                            .headers(h -> cabeceras(textoPython(token)).forEach(h::set))
                            .exchange((pedido, respuesta) -> respuesta.getStatusCode().value());
                } catch (ResourceAccessException e) {
                    LOG.warn("auth_logout_fallido");
                }
            }
            return true;
        }
        if (List.of(400, 401, 403, 422).contains(r.estado())) {
            return false;
        }
        LOG.atWarn().addKeyValue("estado", r.estado()).log("auth_respuesta_inesperada");
        throw ErrorApi.servicioNoDisponible();
    }

    private Map<String, String> cabeceras(String token) {
        Map<String, String> c = new LinkedHashMap<>();
        if (!config.authApikey().isEmpty()) {
            c.put("apikey", config.authApikey());
        }
        if (token != null && !token.isEmpty()) {
            c.put("Authorization", "Bearer " + token);
        }
        return c;
    }

    static String tipo(Exception e) {
        Throwable causa = e.getCause() != null ? e.getCause() : e;
        return causa.getClass().getSimpleName();
    }

    /** Verdad de Python: None, "", 0, False, [] y {} son falsos. */
    static boolean verdadero(Object v) {
        if (v == null || v == JsonPython.NULO || Boolean.FALSE.equals(v)) {
            return false;
        }
        if (v instanceof String s) {
            return !s.isEmpty();
        }
        if (v instanceof Number n) {
            return n.doubleValue() != 0 || Double.isNaN(n.doubleValue());
        }
        if (v instanceof Map<?, ?> m) {
            return !m.isEmpty();
        }
        if (v instanceof List<?> l) {
            return !l.isEmpty();
        }
        return true;
    }

    static String textoPython(Object v) {
        if (v instanceof Boolean b) {
            return b ? "True" : "False";
        }
        return String.valueOf(v).toLowerCase(Locale.ROOT).equals("nan") ? "nan" : String.valueOf(v);
    }
}
