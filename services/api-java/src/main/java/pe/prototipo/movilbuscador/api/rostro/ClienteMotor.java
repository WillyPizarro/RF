package pe.prototipo.movilbuscador.api.rostro;

import java.io.IOException;
import java.math.BigInteger;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpConnectTimeoutException;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpTimeoutException;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.util.HttpxCuerpo;
import pe.prototipo.movilbuscador.api.util.JsonPython;

/**
 * Cliente del motor biometrico ({@code app/cliente_motor.py}; ADR-0019, contratos/motor/motor.yaml,
 * CONTRATO-API-JAVA §3.4).
 *
 * <ul>
 *   <li>MOTOR_URL y MOTOR_TIMEOUT_S para TODA la consulta (/calidad y /comparar juntos), sin
 *       reintento: una falla de red, el plazo vencido, un 5xx o un 503 MOTOR_NO_LISTO es
 *       {@link MotorNoDisponible}; nunca un resultado (regla 7).</li>
 *   <li>Cada respuesta se valida como los modelos estrictos de Python ({@code strict=True},
 *       {@code extra="forbid"}): lo que no calza es {@link MotorRespuestaInvalida}.</li>
 *   <li>El recorte viaja tal cual, como {@code image/jpeg} (R7), y nunca se registra.</li>
 * </ul>
 */
@Component
public class ClienteMotor {

    private static final Logger LOG = LoggerFactory.getLogger("api.motor");

    static final Set<String> RECHAZOS = Set.of("sin_rostro", "varios_rostros", "borrosa", "exposicion");
    private static final Set<String> BANDAS = Set.of("candidato", "no_concluyente", "sin_coincidencia");
    private static final Set<String> CODIGOS_ERROR = Set.of(
            "SOLICITUD_INVALIDA", "CAPTURA_DEMASIADO_GRANDE", "CAPTURA_NO_COMPARABLE", "MOTOR_NO_LISTO",
            "ERROR_INTERNO");

    public record Candidato(String personaId, double score) {
    }

    public record Comparacion(String banda, double scoreMax, List<Candidato> candidatos, String versionModelo,
            String versionUmbral, String versionGaleria) {
    }

    /** Caido, lento, sin galeria (503) o con falla interna (500). */
    public static final class MotorNoDisponible extends Exception {
        MotorNoDisponible(String detalle) {
            super(detalle, null, false, false);
        }
    }

    /** El motor respondio algo que no cumple contratos/motor/motor.yaml. */
    public static final class MotorRespuestaInvalida extends Exception {
        MotorRespuestaInvalida(String detalle) {
            super(detalle, null, false, false);
        }
    }

    /** El motor no pudo leer el JPEG (422 SOLICITUD_INVALIDA). */
    public static final class CapturaNoValida extends Exception {
        CapturaNoValida() {
            super("captura no valida", null, false, false);
        }
    }

    public static final class Rechazada extends Exception {
        private final String codigo;
        private final String versionModelo;

        Rechazada(String codigo, String versionModelo) {
            super(codigo, null, false, false);
            this.codigo = codigo;
            this.versionModelo = versionModelo;
        }

        public String codigo() {
            return codigo;
        }

        public String versionModelo() {
            return versionModelo;
        }
    }

    /**
     * {@code httpx.DecodingError} en la respuesta del motor: Python no la atrapa (no es un
     * TransportError) y sale como 500.
     */
    public static final class FallaNoAtrapada extends RuntimeException {
        FallaNoAtrapada(String detalle) {
            super(detalle, null, false, false);
        }
    }

    private record Respuesta(int estado, byte[] cuerpo) {
    }

    private final Config config;
    private final HttpClient cliente;

    public ClienteMotor(Config config) {
        this.config = config;
        this.cliente = HttpClient.newBuilder().connectTimeout(plazo())
                .followRedirects(HttpClient.Redirect.NEVER).version(HttpClient.Version.HTTP_1_1).build();
    }

    private Duration plazo() {
        return Duration.ofMillis(Math.max(1, Math.round(config.motorTimeoutS() * 1000)));
    }

    /**
     * Calidad y, si pasa, comparacion. Una sola llamada a cada operacion, dentro de MOTOR_TIMEOUT_S en
     * total.
     */
    public Comparacion verificar(byte[] recorte, String idTraza)
            throws Rechazada, CapturaNoValida, MotorNoDisponible, MotorRespuestaInvalida {
        long limite = System.nanoTime() + plazo().toNanos();
        try {
            Respuesta r = post("/calidad", recorte, idTraza, limite);
            if (r.estado() != 200) {
                interpretarError(r);
            }
            Object[] calidad = calidad(r.cuerpo());
            if (!(Boolean) calidad[0]) {
                throw new Rechazada((String) calidad[1], (String) calidad[2]);
            }
            r = post("/comparar", recorte, idTraza, limite);
            if (r.estado() != 200) {
                try {
                    interpretarError(r);
                } catch (Rechazada rechazo) { // 422 CAPTURA_NO_COMPARABLE: no se compara
                    throw new Rechazada(rechazo.codigo(), (String) calidad[2]);
                }
            }
            return comparacion(r.cuerpo());
        } catch (TimeoutException | IOException e) {
            String tipo = tipoHttpx(e);
            LOG.atWarn().addKeyValue("tipo", tipo).log("motor_no_disponible");
            throw new MotorNoDisponible(tipo);
        }
    }

    private Respuesta post(String ruta, byte[] recorte, String idTraza, long limite)
            throws TimeoutException, IOException {
        long resta = limite - System.nanoTime();
        if (resta <= 0) {
            throw new TimeoutException("plazo");
        }
        HttpRequest pedido = HttpRequest.newBuilder(URI.create(config.motorUrl() + ruta))
                .header("Content-Type", "image/jpeg")
                .header("Accept", "application/json")
                .header("X-Id-Traza", idTraza)
                .POST(HttpRequest.BodyPublishers.ofByteArray(recorte))
                .build();
        CompletableFuture<HttpResponse<byte[]>> futuro =
                cliente.sendAsync(pedido, HttpResponse.BodyHandlers.ofByteArray());
        HttpResponse<byte[]> r;
        try {
            r = futuro.get(resta, TimeUnit.NANOSECONDS);
        } catch (TimeoutException e) {
            futuro.cancel(true);
            throw e;
        } catch (InterruptedException e) {
            futuro.cancel(true);
            Thread.currentThread().interrupt();
            throw new IOException("interrumpido", e);
        } catch (ExecutionException e) {
            if (e.getCause() instanceof IOException io) {
                throw io;
            }
            throw new IOException(e.getCause());
        }
        try {
            return new Respuesta(r.statusCode(), HttpxCuerpo.contenido(r.headers(), r.body()));
        } catch (HttpxCuerpo.ErrorDecodificacion e) {
            throw new FallaNoAtrapada("DecodingError");
        }
    }

    /** Nombre del error como lo registraria Python (solo para el log). */
    private static String tipoHttpx(Exception e) {
        if (e instanceof TimeoutException) {
            return "TimeoutError";
        }
        if (e instanceof HttpConnectTimeoutException) {
            return "ConnectTimeout";
        }
        if (e instanceof HttpTimeoutException) {
            return "ReadTimeout";
        }
        if (e instanceof java.net.ConnectException) {
            return "ConnectError";
        }
        return "TransportError";
    }

    // --- errores del motor (todo lo que no es 200; siempre lanza) ----------------------------------

    private static void interpretarError(Respuesta r)
            throws Rechazada, CapturaNoValida, MotorNoDisponible, MotorRespuestaInvalida {
        int estado = r.estado();
        if (estado == 500 || estado == 503) {
            String[] error = errorDe(r);
            if ((estado == 503 && error[0].equals("MOTOR_NO_LISTO")) || (estado == 500 && error[0].equals("ERROR_INTERNO"))) {
                throw new MotorNoDisponible(error[0]);
            }
            throw new MotorRespuestaInvalida(estado + " " + error[0]);
        }
        if (estado >= 500) {
            throw new MotorNoDisponible("estado " + estado);
        }
        if (estado == 422) {
            String[] error = errorDe(r);
            if (error[0].equals("CAPTURA_NO_COMPARABLE") && error[1] != null && !error[1].isEmpty()) {
                throw new Rechazada(error[1], null);
            }
            if (error[0].equals("SOLICITUD_INVALIDA")) {
                throw new CapturaNoValida();
            }
        }
        throw new MotorRespuestaInvalida("estado " + estado + " no previsto");
    }

    /** {@code _Error}: {codigo, rechazo o null}. */
    private static String[] errorDe(Respuesta r) throws MotorRespuestaInvalida {
        String detalle = "error " + r.estado() + " fuera de contrato";
        Map<String, Object> m = objeto(r.cuerpo(), Set.of("codigo", "mensaje", "rechazo"), detalle);
        String codigo = texto(m.get("codigo"), detalle);
        if (!CODIGOS_ERROR.contains(codigo)) {
            throw new MotorRespuestaInvalida(detalle);
        }
        texto(m.get("mensaje"), detalle);
        return new String[] {codigo, rechazoOpcional(m.get("rechazo"), detalle)};
    }

    // --- validacion estricta (pydantic strict=True, extra="forbid") ---------------------------------

    /** {@code _Calidad}: {aceptada, rechazo o null, version_modelo}. */
    static Object[] calidad(byte[] cuerpo) throws MotorRespuestaInvalida {
        String detalle = "calidad fuera de contrato";
        Map<String, Object> m = objeto(cuerpo, Set.of("aceptada", "rechazo", "version_modelo"), detalle);
        if (!(m.get("aceptada") instanceof Boolean aceptada)) {
            throw new MotorRespuestaInvalida(detalle);
        }
        String rechazo = rechazoOpcional(m.get("rechazo"), detalle);
        String version = texto(m.get("version_modelo"), detalle);
        if (aceptada != (rechazo == null)) {
            throw new MotorRespuestaInvalida(detalle);
        }
        return new Object[] {aceptada, rechazo, version};
    }

    static Comparacion comparacion(byte[] cuerpo) throws MotorRespuestaInvalida {
        String detalle = "comparacion fuera de contrato";
        Map<String, Object> m = objeto(cuerpo, Set.of("banda", "score_max", "candidatos", "version_modelo",
                "version_umbral", "version_galeria"), detalle);
        String banda = texto(m.get("banda"), detalle);
        if (!BANDAS.contains(banda)) {
            throw new MotorRespuestaInvalida(detalle);
        }
        double scoreMax = score(m.get("score_max"), detalle);
        if (!(m.get("candidatos") instanceof List<?> lista) || lista.size() > 3) {
            throw new MotorRespuestaInvalida(detalle);
        }
        List<Candidato> candidatos = new ArrayList<>();
        for (Object c : lista) {
            if (!(c instanceof Map<?, ?> mc) || !mc.keySet().equals(Set.of("persona_id", "score"))) {
                throw new MotorRespuestaInvalida(detalle);
            }
            candidatos.add(new Candidato(texto(mc.get("persona_id"), detalle), score(mc.get("score"), detalle)));
        }
        String modelo = texto(m.get("version_modelo"), detalle);
        String umbral = texto(m.get("version_umbral"), detalle);
        String galeria = texto(m.get("version_galeria"), detalle);
        if (banda.equals("candidato") != !candidatos.isEmpty()) {
            throw new MotorRespuestaInvalida(detalle);
        }
        return new Comparacion(banda, scoreMax, List.copyOf(candidatos), modelo, umbral, galeria);
    }

    /** Un objeto JSON con exactamente esos campos (todos obligatorios, ninguno de mas). */
    private static Map<String, Object> objeto(byte[] cuerpo, Set<String> campos, String detalle)
            throws MotorRespuestaInvalida {
        Object valor;
        try {
            valor = JsonPython.leerComoPydantic(cuerpo);
        } catch (JsonPython.ErrorSintaxis e) {
            throw new MotorRespuestaInvalida(detalle);
        }
        if (!(valor instanceof Map<?, ?> m) || !m.keySet().equals(campos)) {
            throw new MotorRespuestaInvalida(detalle);
        }
        @SuppressWarnings("unchecked")
        Map<String, Object> mapa = (Map<String, Object>) m;
        return mapa;
    }

    private static String texto(Object v, String detalle) throws MotorRespuestaInvalida {
        if (v instanceof String s) {
            return s;
        }
        throw new MotorRespuestaInvalida(detalle);
    }

    private static String rechazoOpcional(Object v, String detalle) throws MotorRespuestaInvalida {
        if (v == JsonPython.NULO) {
            return null;
        }
        if (v instanceof String s && RECHAZOS.contains(s)) {
            return s;
        }
        throw new MotorRespuestaInvalida(detalle);
    }

    /** {@code float} estricto (un entero JSON tambien vale) entre -1 y 1. NaN no cumple. */
    private static double score(Object v, String detalle) throws MotorRespuestaInvalida {
        double d;
        if (v instanceof Double x) {
            d = x;
        } else if (v instanceof BigInteger b) {
            d = b.doubleValue();
        } else {
            throw new MotorRespuestaInvalida(detalle);
        }
        if (!(d >= -1 && d <= 1)) {
            throw new MotorRespuestaInvalida(detalle);
        }
        return d;
    }
}
