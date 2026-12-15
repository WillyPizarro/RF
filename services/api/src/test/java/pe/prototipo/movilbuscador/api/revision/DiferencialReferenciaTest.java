package pe.prototipo.movilbuscador.api.revision;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;

import org.junit.jupiter.api.Test;

import pe.prototipo.movilbuscador.api.util.PyTexto;

/**
 * Prueba diferencial propia de DEV-B (no cuenta para el veredicto): la foto de referencia contra lo que
 * hacen Python 3.12 y httpx 0.28.1 en la imagen de la API en Python ({@code diferencial-referencia.tsv},
 * generado por {@code services/api-java/diferencial/genera_referencia.py}, en la etiqueta api-python-referencia).
 */
class DiferencialReferenciaTest {

    private static final String BASE = "http://sim:8001";

    private static String desenlace(Paso paso) {
        try {
            String url = paso.url();
            String ruta = FuentePersonas.rutaHttpx(url);
            URI.create(FuentePersonas.paraJava(url)); // java.net.URI la acepta
            return "URL\t" + HexFormat.of().formatHex(ruta.getBytes(StandardCharsets.ISO_8859_1));
        } catch (FuentePersonas.Falla f) {
            return f.estado() + "\t" + f.nombre();
        }
    }

    interface Paso {
        String url() throws FuentePersonas.Falla;
    }

    /** {@code bytes.decode("utf-8", "surrogatepass")}. */
    static String surrogatepass(byte[] b) {
        StringBuilder sb = new StringBuilder();
        int i = 0;
        while (i < b.length) {
            int c = b[i] & 0xFF;
            int cp;
            if (c < 0x80) {
                cp = c;
                i += 1;
            } else if (c < 0xE0) {
                cp = ((c & 0x1F) << 6) | (b[i + 1] & 0x3F);
                i += 2;
            } else if (c < 0xF0) {
                cp = ((c & 0x0F) << 12) | ((b[i + 1] & 0x3F) << 6) | (b[i + 2] & 0x3F);
                i += 3;
            } else {
                cp = ((c & 0x07) << 18) | ((b[i + 1] & 0x3F) << 12) | ((b[i + 2] & 0x3F) << 6) | (b[i + 3] & 0x3F);
                i += 4;
            }
            if (cp >= 0xD800 && cp <= 0xDFFF) {
                sb.append((char) cp);
            } else {
                sb.appendCodePoint(cp);
            }
        }
        return sb.toString();
    }

    @Test
    void referenciaComoPython() throws Exception {
        List<String> diferencias = new ArrayList<>();
        int casos = 0;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(
                getClass().getResourceAsStream("/diferencial-referencia.tsv"), StandardCharsets.UTF_8))) {
            String linea;
            while ((linea = r.readLine()) != null) {
                String[] c = linea.split("\t", -1);
                byte[] entrada = HexFormat.of().parseHex(c[1]);
                String esperado = c[2] + "\t" + c[3];
                String obtenido;
                if (c[0].equals("F")) {
                    obtenido = desenlace(() -> BASE + "/personas/p1/fotos/"
                            + PyTexto.str(FuentePersonas.primeraFoto(entrada)));
                } else {
                    String persona = surrogatepass(entrada);
                    obtenido = desenlace(() -> BASE + "/personas/" + persona);
                }
                casos++;
                if (!esperado.equals(obtenido)) {
                    diferencias.add(c[0] + " " + c[1] + ": python=" + esperado + " java=" + obtenido);
                }
            }
        }
        assertTrue(casos > 1000, "casos: " + casos);
        assertEquals(List.of(), diferencias.subList(0, Math.min(25, diferencias.size())),
                diferencias.size() + " diferencias de " + casos);
    }
}
