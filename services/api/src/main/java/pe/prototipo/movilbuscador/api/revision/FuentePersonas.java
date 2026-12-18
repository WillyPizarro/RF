package pe.prototipo.movilbuscador.api.revision;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import javax.imageio.stream.MemoryCacheImageInputStream;

import org.springframework.stereotype.Component;

import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.util.HttpxCuerpo;
import pe.prototipo.movilbuscador.api.util.JsonPython;
import pe.prototipo.movilbuscador.api.util.Py;
import pe.prototipo.movilbuscador.api.util.PyTexto;

/**
 * La foto de referencia de una persona ({@code _foto_referencia} de {@code app/revisiones.py}): la
 * primera de {@code foto_ids} en FUENTE_REQUISITORIAS_URL, con httpx 0.28.1 y {@code json.loads}.
 *
 * <p>Como en Python, lo que la ruta atrapa ({@code httpx.HTTPError}, ValueError, KeyError, TypeError,
 * AttributeError) es {@link Falla} con estado 503 (FUENTE_NO_DISPONIBLE y ERROR_FUENTE); lo que no
 * atrapa (InvalidURL, RecursionError) es {@link Falla} con estado 500.
 */
@Component
public class FuentePersonas {

    /** Una excepcion de Python: su nombre y si la ruta la atrapa (503) o no (500). */
    public static final class Falla extends Exception {
        private final int estado;

        Falla(int estado, String nombre) {
            super(nombre, null, false, false);
            this.estado = estado;
        }

        public int estado() {
            return estado;
        }

        public String nombre() {
            return getMessage();
        }
    }

    public record Imagen(byte[] contenido, String tipo) {
    }

    private record Respuesta(int estado, byte[] contenido, List<String> tipos) {
    }

    /**
     * Lo que usa el aviso simulado al 105 (CONTRATO-HU-09 v1.4 §1.1): el codigo de la requisitoria y los
     * nombres y apellidos sinteticos de la persona. Nada mas de la fuente sale de la API.
     */
    public record Persona(String codigoRequisitoria, String nombre) {
    }

    /** La fuente respondio 2xx, pero fuera de su contrato (502 FUENTE_RESPUESTA_INVALIDA, regla 7). */
    public static final class FueraDeContrato extends Exception {
        FueraDeContrato(String detalle) {
            super(detalle, null, false, false);
        }
    }

    /**
     * {@code GET /personas/{persona_id}} (contratos/fuentes/requisitorias-personas.yaml), sin reintento.
     * Transporte, tiempo agotado o un estado que no es 2xx (incluido 404 PERSONA_NO_REGISTRADA): {@link Falla}.
     * Un cuerpo fuera del esquema {@code Persona}: {@link FueraDeContrato}. Nunca devuelve datos a medias.
     */
    public Persona persona(String personaId) throws Falla, FueraDeContrato {
        Respuesta r = get(config.fuenteRequisitoriasUrl() + "/personas/" + personaId, true);
        return interpretarPersona(personaId, r.contenido());
    }

    /** Valida lo que el aviso usa del esquema Persona, en modo estricto. */
    static Persona interpretarPersona(String personaId, byte[] cuerpo) throws FueraDeContrato {
        Object datos;
        try {
            datos = JsonPython.leer(cuerpo);
        } catch (JsonPython.ErrorSintaxis | JsonPython.ErrorCodificacion | JsonPython.ErrorValor
                | JsonPython.ErrorProfundidad e) {
            throw new FueraDeContrato("json");
        }
        if (!(datos instanceof Map<?, ?> m)) {
            throw new FueraDeContrato("no es un objeto");
        }
        if (!(m.get("persona_id") instanceof String id) || !id.equals(personaId)) {
            throw new FueraDeContrato("persona_id");
        }
        String nombres = textoConContenido(m.get("nombres"), "nombres");
        String apellidos = textoConContenido(m.get("apellidos"), "apellidos");
        if (!(m.get("requisitoria") instanceof Map<?, ?> req)) {
            throw new FueraDeContrato("requisitoria");
        }
        String codigo = textoConContenido(req.get("codigo"), "requisitoria.codigo");
        if (!Boolean.TRUE.equals(m.get("es_sintetico"))) { // regla 8: solo datos sinteticos
            throw new FueraDeContrato("es_sintetico");
        }
        return new Persona(codigo, nombres + " " + apellidos);
    }

    private static String textoConContenido(Object valor, String campo) throws FueraDeContrato {
        if (valor instanceof String s && !Py.strip(s).isEmpty()) {
            return s;
        }
        throw new FueraDeContrato(campo);
    }

    private final Config config;
    private final HttpClient cliente;
    private final Duration tope;

    public FuentePersonas(Config config) {
        this.config = config;
        this.tope = Duration.ofMillis(Math.max(1, Math.round(config.fuenteTimeoutS() * 1000)));
        this.cliente = HttpClient.newBuilder().connectTimeout(tope)
                .followRedirects(HttpClient.Redirect.NEVER).version(HttpClient.Version.HTTP_1_1).build();
    }

    public Imagen foto(String personaId) throws Falla {
        return foto(personaId, false);
    }

    public Imagen fotoParaAgente(String personaId) throws Falla {
        Imagen imagen = foto(personaId, true);
        // El simulador puede etiquetar un cuerpo inválido como imagen. Validar en memoria.
        try (var flujo = new MemoryCacheImageInputStream(new ByteArrayInputStream(imagen.contenido()))) {
            var lectores = ImageIO.getImageReaders(flujo);
            if (!lectores.hasNext()) {
                throw new Falla(503, "ImagenInvalida");
            }
            ImageReader lector = lectores.next();
            try {
                if (!imagen.tipo().equalsIgnoreCase("image/" + lector.getFormatName())) {
                    throw new Falla(503, "ImagenInvalida");
                }
                lector.setInput(flujo, true, true);
                lector.read(0);
            } finally {
                lector.dispose();
            }
        } catch (IOException | RuntimeException e) {
            throw new Falla(503, "ImagenInvalida");
        }
        return imagen;
    }

    private Imagen foto(String personaId, boolean validaEstado) throws Falla {
        String base = config.fuenteRequisitoriasUrl();
        Respuesta r = get(base + "/personas/" + personaId, true);
        if (validaEstado && r.estado() != 200) {
            throw new Falla(503, "HTTPStatusError");
        }
        Object foto = primeraFoto(r.contenido());
        r = get(base + "/personas/" + personaId + "/fotos/" + PyTexto.str(foto), false);
        if (validaEstado && r.estado() != 200) {
            throw new Falla(503, "HTTPStatusError");
        }
        String tipo = Py.strip(String.join(", ", r.tipos()).split(";", -1)[0]);
        if (!tipo.equals("image/jpeg") && !tipo.equals("image/png")) {
            throw new Falla(503, "ValueError"); // tipo de imagen no previsto
        }
        return new Imagen(r.contenido(), tipo);
    }

    /** {@code (r.json().get("foto_ids") or [])[0]}, con los mismos errores que Python. */
    static Object primeraFoto(byte[] cuerpo) throws Falla {
        Object datos;
        try {
            datos = JsonPython.leer(cuerpo);
        } catch (JsonPython.ErrorSintaxis e) {
            throw new Falla(503, "JSONDecodeError");
        } catch (JsonPython.ErrorCodificacion e) {
            throw new Falla(503, "UnicodeDecodeError");
        } catch (JsonPython.ErrorValor e) {
            throw new Falla(503, "ValueError");
        } catch (JsonPython.ErrorProfundidad e) {
            throw new Falla(500, "RecursionError");
        }
        if (!(datos instanceof Map<?, ?> m)) {
            throw new Falla(503, "AttributeError");
        }
        Object fotos = m.get("foto_ids");
        if (fotos == null || !verdadero(fotos)) {
            throw new Falla(503, "ValueError"); // persona sin fotos
        }
        if (fotos instanceof List<?> l) {
            return l.get(0);
        }
        if (fotos instanceof String s) {
            return new String(Character.toChars(s.codePointAt(0)));
        }
        if (fotos instanceof Map<?, ?>) {
            throw new Falla(503, "KeyError");
        }
        throw new Falla(503, "TypeError"); // int, float o bool no se indexan
    }

    /** {@code bool(x)} de Python para un valor de JSON. */
    private static boolean verdadero(Object x) {
        if (x == JsonPython.NULO) {
            return false;
        }
        if (x instanceof Boolean b) {
            return b;
        }
        if (x instanceof java.math.BigInteger i) {
            return i.signum() != 0;
        }
        if (x instanceof Double d) {
            return d != 0.0; // NaN es verdadero
        }
        if (x instanceof String s) {
            return !s.isEmpty();
        }
        if (x instanceof List<?> l) {
            return !l.isEmpty();
        }
        if (x instanceof Map<?, ?> mm) {
            return !mm.isEmpty();
        }
        return true;
    }

    private Respuesta get(String url, boolean json) throws Falla {
        URI uri = URI.create(paraJava(url));
        HttpRequest.Builder b = HttpRequest.newBuilder(uri).GET();
        if (json) {
            b.header("Accept", "application/json");
        }
        CompletableFuture<HttpResponse<byte[]>> futuro = cliente.sendAsync(b.build(),
                HttpResponse.BodyHandlers.ofByteArray());
        HttpResponse<byte[]> r;
        try {
            r = futuro.get(tope.toNanos(), TimeUnit.NANOSECONDS);
        } catch (TimeoutException e) {
            futuro.cancel(true);
            throw new Falla(503, "ReadTimeout");
        } catch (InterruptedException e) {
            futuro.cancel(true);
            Thread.currentThread().interrupt();
            throw new Falla(503, "ReadTimeout");
        } catch (ExecutionException e) {
            throw new Falla(503, e.getCause() instanceof IOException ? "ConnectError" : "TransportError");
        }
        byte[] contenido;
        try {
            contenido = HttpxCuerpo.contenido(r.headers(), r.body());
        } catch (HttpxCuerpo.ErrorDecodificacion e) {
            throw new Falla(503, "DecodingError");
        }
        if (r.statusCode() < 200 || r.statusCode() >= 300) { // raise_for_status
            throw new Falla(503, "HTTPStatusError");
        }
        return new Respuesta(r.statusCode(), contenido, r.headers().allValues("content-type"));
    }

    // --- la URL como la arma httpx 0.28.1 (httpx._urlparse) -------------------------------------------

    /**
     * Ruta cruda que pide httpx para esa URL (camino y query, sin fragmento). Un caracter de control da
     * InvalidURL (500); un surrogado suelto, UnicodeEncodeError (503).
     */
    static String rutaHttpx(String url) throws Falla {
        if (url.length() > 65536) {
            throw new Falla(500, "InvalidURL");
        }
        for (int i = 0; i < url.length(); i++) {
            char c = url.charAt(i);
            if (c < 0x20 || c == 0x7F) {
                throw new Falla(500, "InvalidURL");
            }
        }
        for (int i = 0; i < url.length(); i++) {
            char c = url.charAt(i);
            if (Character.isHighSurrogate(c) && i + 1 < url.length() && Character.isLowSurrogate(url.charAt(i + 1))) {
                i++;
            } else if (Character.isSurrogate(c)) {
                throw new Falla(503, "UnicodeEncodeError");
            }
        }
        String resto = url.substring(url.indexOf("://") + 3);
        int inicio = primero(resto, "/?#");
        resto = inicio < 0 ? "" : resto.substring(inicio);
        int numeral = resto.indexOf('#');
        if (numeral >= 0) {
            resto = resto.substring(0, numeral);
        }
        int pregunta = resto.indexOf('?');
        String camino = pregunta < 0 ? resto : resto.substring(0, pregunta);
        String query = pregunta < 0 ? null : resto.substring(pregunta + 1);
        camino = normalizar(escapar(camino, " \"<>`{}"));
        StringBuilder sb = new StringBuilder(camino.isEmpty() ? "/" : camino);
        if (query != null) {
            sb.append('?').append(escapar(query, " \"<>"));
        }
        return sb.toString();
    }

    private static int primero(String s, String caracteres) {
        for (int i = 0; i < s.length(); i++) {
            if (caracteres.indexOf(s.charAt(i)) >= 0) {
                return i;
            }
        }
        return -1;
    }

    /** Escapa los ASCII de {@code ascii} y todo lo que no es ASCII (UTF-8, hex en mayusculas). */
    private static String escapar(String s, String ascii) {
        StringBuilder sb = new StringBuilder();
        int i = 0;
        while (i < s.length()) {
            int cp = s.codePointAt(i);
            i += Character.charCount(cp);
            if (cp < 0x80 && ascii.indexOf(cp) < 0) {
                sb.append((char) cp);
            } else {
                for (byte b : new String(Character.toChars(cp)).getBytes(StandardCharsets.UTF_8)) {
                    sb.append('%').append(String.format("%02X", b & 0xFF));
                }
            }
        }
        return sb.toString();
    }

    /** {@code normalize_path} de httpx (no es exactamente el remove_dot_segments del RFC 3986). */
    private static String normalizar(String camino) {
        if (!camino.contains(".")) {
            return camino;
        }
        String[] partes = camino.split("/", -1);
        boolean hay = false;
        for (String p : partes) {
            hay |= p.equals(".") || p.equals("..");
        }
        if (!hay) {
            return camino;
        }
        List<String> salida = new ArrayList<>();
        for (String p : partes) {
            if (p.equals(".")) {
                continue;
            }
            if (p.equals("..")) {
                if (!salida.isEmpty() && !(salida.size() == 1 && salida.get(0).isEmpty())) {
                    salida.remove(salida.size() - 1);
                }
                continue;
            }
            salida.add(p);
        }
        return String.join("/", salida);
    }

    /**
     * La misma URL para {@link java.net.URI}, que no admite algunos caracteres que httpx deja pasar
     * ({@code | \ ^ [ ]}, un {@code %} suelto...): se escapan. El servidor decodifica el camino y ve lo
     * mismo que con httpx.
     */
    static String paraJava(String url) throws Falla {
        String ruta = rutaHttpx(url);
        String origen = url.substring(0, url.indexOf("://") + 3);
        String resto = url.substring(origen.length());
        int inicio = primero(resto, "/?#");
        String autoridad = inicio < 0 ? resto : resto.substring(0, inicio);
        StringBuilder sb = new StringBuilder(origen).append(autoridad);
        int pregunta = ruta.indexOf('?');
        sb.append(legal(pregunta < 0 ? ruta : ruta.substring(0, pregunta), "/"));
        if (pregunta >= 0) {
            sb.append('?').append(legal(ruta.substring(pregunta + 1), "/?"));
        }
        return sb.toString();
    }

    private static String legal(String s, String extra) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            boolean escape = c == '%' && i + 2 < s.length() && esHex(s.charAt(i + 1)) && esHex(s.charAt(i + 2));
            if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')
                    || "-._~!$&'()*+,;=:@".indexOf(c) >= 0 || extra.indexOf(c) >= 0 || escape) {
                sb.append(c);
            } else {
                sb.append('%').append(String.format("%02X", (int) c));
            }
        }
        return sb.toString();
    }

    private static boolean esHex(char c) {
        return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
    }
}
