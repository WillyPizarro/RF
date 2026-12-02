package pe.prototipo.movilbuscador.api.placa;

import java.io.IOException;
import java.math.BigInteger;
import java.net.ConnectException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpConnectTimeoutException;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpTimeoutException;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Map;
import java.util.Set;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.util.FechaIso;
import pe.prototipo.movilbuscador.api.util.JsonPython;

/**
 * Adaptador de la fuente de placas ({@code app/fuente_placas.py}; ADR-0006 §2 y §3, ADR-0014,
 * CONTRATO-HU-03 §3 y §4).
 *
 * <ul>
 *   <li>URL y timeout desde FUENTE_PLACAS_URL y FUENTE_TIMEOUT_S.</li>
 *   <li>Cada respuesta se valida contra {@code contratos/fuentes/placas.yaml} con las mismas reglas
 *       estrictas que los modelos pydantic de Python (Vehiculo, Requisitoria y Error).</li>
 *   <li>Caida, 5xx o timeout: un solo reintento tras ~200 ms; si vuelve a fallar,
 *       {@link FuenteNoDisponible}.</li>
 *   <li>Respuesta fuera de contrato: {@link FuenteRespuestaInvalida}, sin reintento.</li>
 *   <li>Nunca se convierte un error en "sin requisitoria" (regla 7).</li>
 * </ul>
 */
@Component
public class FuentePlacas {

    private static final Logger LOG = LoggerFactory.getLogger("api.fuente_placas");
    private static final long ESPERA_REINTENTO_MS = 200;
    private static final String FUERA_DE_CONTRATO = "respuesta fuera de contrato";

    public static final class FuenteNoDisponible extends Exception {
        FuenteNoDisponible(String tipo) {
            super(tipo, null, false, false);
        }
    }

    public static final class FuenteRespuestaInvalida extends Exception {
        FuenteRespuestaInvalida(String detalle) {
            super(detalle, null, false, false);
        }
    }

    static final class Reintentable extends Exception {
        Reintentable(String detalle) {
            super(detalle, null, false, false);
        }
    }

    private final Config config;
    private final HttpClient cliente;
    private final Duration tope;

    public FuentePlacas(Config config) {
        this.config = config;
        this.tope = Duration.ofMillis(Math.max(1, Math.round(config.fuenteTimeoutS() * 1000)));
        this.cliente = HttpClient.newBuilder().connectTimeout(tope)
                .followRedirects(HttpClient.Redirect.NEVER).version(HttpClient.Version.HTTP_1_1).build();
    }

    /** Consulta una placa ya normalizada: con_requisitoria, sin_requisitoria o placa_no_registrada. */
    public String consultar(String placa) throws FuenteNoDisponible, FuenteRespuestaInvalida {
        URI url = URI.create(config.fuentePlacasUrl() + "/placas/" + quote(placa));
        for (int intento = 1; intento <= 2; intento++) {
            try {
                HttpRequest pedido = HttpRequest.newBuilder(url).timeout(tope)
                        .header("Accept", "application/json").GET().build();
                HttpResponse<byte[]> r = cliente.send(pedido, HttpResponse.BodyHandlers.ofByteArray());
                return interpretar(r.statusCode(), r.body());
            } catch (Reintentable | IOException e) {
                String tipo = e instanceof Reintentable ? "_Reintentable" : tipoHttpx(e);
                LOG.atWarn().addKeyValue("fuente", "placas").addKeyValue("intento", intento)
                        .addKeyValue("tipo", tipo).log("fuente_falla");
                if (intento == 2) {
                    throw new FuenteNoDisponible(tipo);
                }
                dormir();
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new FuenteNoDisponible("Interrumpido");
            } catch (FuenteRespuestaInvalida e) {
                LOG.atWarn().addKeyValue("fuente", "placas").addKeyValue("detalle", e.getMessage())
                        .log("fuente_respuesta_invalida");
                throw e;
            }
        }
        throw new FuenteNoDisponible("sin respuesta"); // no se alcanza
    }

    private static void dormir() throws FuenteNoDisponible {
        try {
            Thread.sleep(ESPERA_REINTENTO_MS);
        } catch (InterruptedException ie) {
            Thread.currentThread().interrupt();
            throw new FuenteNoDisponible("Interrumpido");
        }
    }

    /** Nombre del error como lo registraria httpx (solo para el log). */
    private static String tipoHttpx(Exception e) {
        if (e instanceof HttpConnectTimeoutException) {
            return "ConnectTimeout";
        }
        if (e instanceof HttpTimeoutException) {
            return "ReadTimeout";
        }
        if (e instanceof ConnectException) {
            return "ConnectError";
        }
        return "TransportError";
    }

    static String interpretar(int estado, byte[] cuerpo) throws Reintentable, FuenteRespuestaInvalida {
        if (estado >= 500) {
            throw new Reintentable("estado " + estado);
        }
        try {
            if (estado == 200) {
                return vigente(JsonPython.leerComoPydantic(cuerpo)) ? "con_requisitoria" : "sin_requisitoria";
            }
            if (estado == 404) {
                Object e = JsonPython.leerComoPydantic(cuerpo);
                if (!(e instanceof Map<?, ?> error) || !(error.get("codigo") instanceof String codigo)
                        || !Set.of("PLACA_NO_REGISTRADA", "ERROR_SIMULADO").contains(codigo)
                        || !(error.get("mensaje") instanceof String)) {
                    throw new FuenteRespuestaInvalida(FUERA_DE_CONTRATO);
                }
                if (codigo.equals("PLACA_NO_REGISTRADA")) {
                    return "placa_no_registrada";
                }
            }
        } catch (JsonPython.ErrorSintaxis e) {
            throw new FuenteRespuestaInvalida(FUERA_DE_CONTRATO);
        }
        throw new FuenteRespuestaInvalida("estado " + estado + " no previsto");
    }

    /** {@code _Vehiculo} estricto: devuelve requisitoria_vigente o lanza si no calza. */
    private static boolean vigente(Object valor) throws FuenteRespuestaInvalida {
        if (!(valor instanceof Map<?, ?> v)) {
            throw new FuenteRespuestaInvalida(FUERA_DE_CONTRATO);
        }
        for (String campo : new String[] {"placa", "marca", "modelo", "color", "tipo"}) {
            if (!(v.get(campo) instanceof String)) {
                throw new FuenteRespuestaInvalida(FUERA_DE_CONTRATO);
            }
        }
        if (!(v.get("requisitoria_vigente") instanceof Boolean vigente) || !v.containsKey("requisitoria")) {
            throw new FuenteRespuestaInvalida(FUERA_DE_CONTRATO);
        }
        Object req = v.get("requisitoria");
        if (req != JsonPython.NULO) {
            if (!(req instanceof Map<?, ?> r)) {
                throw new FuenteRespuestaInvalida(FUERA_DE_CONTRATO);
            }
            for (String campo : new String[] {"codigo", "motivo", "autoridad", "fecha_emision"}) {
                if (!(r.get(campo) instanceof String)) {
                    throw new FuenteRespuestaInvalida(FUERA_DE_CONTRATO);
                }
            }
            if (FechaIso.soloFecha((String) r.get("fecha_emision")).isEmpty()) {
                throw new FuenteRespuestaInvalida(FUERA_DE_CONTRATO);
            }
        }
        if (!verdadLiteral(v.get("es_sintetico"))) {
            throw new FuenteRespuestaInvalida(FUERA_DE_CONTRATO);
        }
        return vigente;
    }

    /** {@code Literal[True]} de pydantic: true, y tambien 1 o 1.0 (1 == True en Python). */
    private static boolean verdadLiteral(Object v) {
        if (Boolean.TRUE.equals(v)) {
            return true;
        }
        if (v instanceof BigInteger b) {
            return b.equals(BigInteger.ONE);
        }
        return v instanceof Double d && d == 1.0;
    }

    /** {@code urllib.parse.quote(placa, safe='')}. */
    static String quote(String s) {
        StringBuilder sb = new StringBuilder();
        for (byte b : s.getBytes(StandardCharsets.UTF_8)) {
            int c = b & 0xFF;
            if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')
                    || c == '_' || c == '.' || c == '-' || c == '~') {
                sb.append((char) c);
            } else {
                sb.append('%').append(String.format("%02X", c));
            }
        }
        return sb.toString();
    }
}
