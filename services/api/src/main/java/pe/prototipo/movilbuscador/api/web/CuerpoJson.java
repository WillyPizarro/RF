package pe.prototipo.movilbuscador.api.web;

import java.io.IOException;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Pattern;

import jakarta.servlet.http.HttpServletRequest;

import pe.prototipo.movilbuscador.api.util.JsonPython;

/**
 * Lectura del cuerpo JSON como FastAPI 0.165 ({@code get_request_handler}), en dos pasos:
 *
 * <ol>
 *   <li>{@link #leer}: ANTES de la sesion. Con Content-Type {@code application/json} (o
 *       {@code application/*+json}) y cuerpo no vacio se lee el JSON: si no es JSON valido, 422
 *       enseguida (aun sin token); si los bytes no se pueden decodificar, 500 (FastAPI da 400, que el
 *       formato de error convierte en 500). Sin Content-Type o con otro, el cuerpo queda como bytes
 *       (strict_content_type).</li>
 *   <li>La validacion del modelo, DESPUES de la sesion y el rol (1.9): bytes, vacio o algo que no es
 *       un objeto dan 422 SOLICITUD_INVALIDA (V18).</li>
 * </ol>
 */
public final class CuerpoJson {

    private static final Pattern NO_ESPACIO = Pattern.compile("\\S", Pattern.UNICODE_CHARACTER_CLASS);

    /** El cuerpo leido: un valor JSON, o vacio si quedo como bytes o no habia cuerpo. */
    public record Cuerpo(Optional<Object> valor) {

        /** Paso 2: el cuerpo tiene que ser un objeto JSON. */
        public Map<String, Object> objeto() {
            if (valor.isPresent() && valor.get() instanceof Map<?, ?> m) {
                @SuppressWarnings("unchecked")
                Map<String, Object> mapa = (Map<String, Object>) m;
                return mapa;
            }
            throw ErrorApi.solicitudInvalida();
        }
    }

    private CuerpoJson() {
    }

    /** Paso 1. */
    public static Cuerpo leer(HttpServletRequest request) {
        byte[] bytes;
        try {
            bytes = request.getInputStream().readAllBytes();
        } catch (IOException e) {
            throw new IllegalStateException("cuerpo ilegible", e);
        }
        if (bytes.length == 0) {
            return new Cuerpo(Optional.empty());
        }
        String tipo = request.getHeader("Content-Type");
        if (tipo == null || tipo.isEmpty() || !esJson(tipo)) {
            return new Cuerpo(Optional.empty());
        }
        try {
            return new Cuerpo(Optional.of(JsonPython.leer(bytes)));
        } catch (JsonPython.ErrorSintaxis e) {
            throw ErrorApi.solicitudInvalida();
        } catch (JsonPython.ErrorCodificacion | JsonPython.ErrorValor e) {
            // FastAPI: cualquier otra excepcion de json.loads da 400, que el formato de error vuelve 500.
            throw new ErrorApi(500, "ERROR_INTERNO", "Ocurrio un error interno.");
        }
    }

    /** {@code email.message.Message.get_content_maintype/subtype}. */
    static boolean esJson(String contentType) {
        String ctype = contentType.split(";", -1)[0].strip().toLowerCase(Locale.ROOT);
        if (ctype.chars().filter(c -> c == '/').count() != 1) {
            return false; // email.message lo toma como text/plain
        }
        String[] partes = ctype.split("/", -1);
        return partes[0].equals("application") && (partes[1].equals("json") || partes[1].endsWith("+json"));
    }

    /**
     * Texto estricto de Pydantic con {@code min_length=1, pattern=r"\S"} (V2, V3): un texto con al
     * menos un caracter que no es espacio. Un numero, un booleano, null o la falta del campo no sirven.
     */
    public static Optional<String> textoNoVacio(Map<String, Object> objeto, String campo) {
        Object v = objeto.get(campo);
        if (v instanceof String s && !s.isEmpty() && NO_ESPACIO.matcher(s).find()) {
            return Optional.of(s);
        }
        return Optional.empty();
    }
}
