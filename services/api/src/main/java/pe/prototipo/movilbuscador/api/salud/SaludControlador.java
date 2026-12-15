package pe.prototipo.movilbuscador.api.salud;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import pe.prototipo.movilbuscador.api.config.Config;

/** GET /v1/salud: estado de la API, la base y los simuladores ({@code app/salud.py}, 1.17). */
@RestController
public class SaludControlador {

    private static final Logger LOG = LoggerFactory.getLogger("api.salud");

    private final Config config;
    private final JdbcClient jdbc;

    public SaludControlador(Config config, JdbcClient jdbc) {
        this.config = config;
        this.jdbc = jdbc;
    }

    @GetMapping("/v1/salud")
    public ResponseEntity<Object> salud() {
        CompletableFuture<String> bd = verificar("bd", () -> jdbc.sql("SELECT 1").query(Integer.class).single());
        CompletableFuture<String> simuladores = verificar("simuladores", this::simuladoresResponden);
        String estadoBd = bd.join();
        String estadoSim = simuladores.join();
        boolean sano = "ok".equals(estadoBd) && "ok".equals(estadoSim);
        Map<String, Object> cuerpo = new LinkedHashMap<>();
        cuerpo.put("estado", sano ? "ok" : "error");
        cuerpo.put("bd", estadoBd);
        cuerpo.put("simuladores", estadoSim);
        cuerpo.put("version", config.version());
        return ResponseEntity.status(sano ? 200 : 503).contentType(MediaType.APPLICATION_JSON).body(cuerpo);
    }

    /** {@code _verificar}: cualquier falla es "error", nunca "ok". Tope: TIMEOUT_SALUD_S + 1. */
    private CompletableFuture<String> verificar(String nombre, Runnable chequeo) {
        long tope = Math.round((config.timeoutSaludS() + 1) * 1000);
        return CompletableFuture.runAsync(chequeo)
                .orTimeout(tope, TimeUnit.MILLISECONDS)
                .handle((ok, error) -> {
                    if (error == null) {
                        return "ok";
                    }
                    Throwable causa = error.getCause() != null ? error.getCause() : error;
                    LOG.atWarn().addKeyValue("dependencia", nombre).addKeyValue("tipo", causa.getClass().getSimpleName())
                            .log("dependencia_caida");
                    return "error";
                });
    }

    /** {@code simuladores_responden}: GET /salud con respuesta 2xx. */
    private void simuladoresResponden() {
        Duration tope = Duration.ofMillis(Math.round(config.timeoutSaludS() * 1000));
        try (HttpClient cliente = HttpClient.newBuilder().connectTimeout(tope).build()) {
            HttpResponse<Void> r = cliente.send(
                    HttpRequest.newBuilder(URI.create(config.simuladoresUrl() + "/salud")).timeout(tope).GET().build(),
                    HttpResponse.BodyHandlers.discarding());
            if (r.statusCode() < 200 || r.statusCode() >= 300) {
                throw new IllegalStateException("estado " + r.statusCode());
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("interrumpido");
        } catch (java.io.IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
    }
}
