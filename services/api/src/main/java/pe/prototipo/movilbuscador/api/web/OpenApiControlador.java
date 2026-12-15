package pe.prototipo.movilbuscador.api.web;

import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;

import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * GET /openapi.json devuelve el archivo publicado {@code contratos/api/openapi.json} tal cual
 * (ADR-0021 punto 2, CONTRATO-API-JAVA 1.2). Sin springdoc.
 */
@RestController
public class OpenApiControlador {

    private final byte[] contrato;

    public OpenApiControlador() {
        try (InputStream in = OpenApiControlador.class.getResourceAsStream("/contrato/openapi.json")) {
            if (in == null) {
                throw new IllegalStateException("falta contrato/openapi.json en la imagen");
            }
            this.contrato = in.readAllBytes();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    @GetMapping("/openapi.json")
    public ResponseEntity<byte[]> openapi() {
        return ResponseEntity.ok().contentType(MediaType.APPLICATION_JSON).body(contrato);
    }
}
