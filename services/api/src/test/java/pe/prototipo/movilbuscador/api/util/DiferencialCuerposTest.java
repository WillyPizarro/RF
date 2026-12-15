package pe.prototipo.movilbuscador.api.util;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.http.HttpHeaders;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;

/**
 * Prueba diferencial propia de DEV-B (no cuenta para el veredicto): Content-Encoding como httpx 0.28.1
 * ({@code diferencial-cuerpos.tsv}, de {@code services/api-java/diferencial/genera_cuerpos.py} en la
 * etiqueta api-python-referencia), y la decodificacion
 * UTF-8 con reemplazo como CPython.
 */
class DiferencialCuerposTest {

    @Test
    void contentEncodingComoHttpx() throws Exception {
        List<String> diferencias = new ArrayList<>();
        int casos = 0;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(
                getClass().getResourceAsStream("/diferencial-cuerpos.tsv"), StandardCharsets.UTF_8))) {
            String linea;
            while ((linea = r.readLine()) != null) {
                String[] c = linea.split("\t", -1);
                HttpHeaders cab = HttpHeaders.of(Map.of("content-encoding", List.of(c[0])), (a, b) -> true);
                String obtenido;
                try {
                    obtenido = "OK\t" + HexFormat.of().formatHex(HttpxCuerpo.contenido(cab, HexFormat.of().parseHex(c[1])));
                } catch (HttpxCuerpo.ErrorDecodificacion e) {
                    obtenido = "ERROR\t";
                }
                casos++;
                String esperado = c[2] + "\t" + c[3];
                if (!esperado.equals(obtenido)) {
                    diferencias.add(c[0] + " " + c[1] + ": python=" + esperado + " java=" + obtenido);
                }
            }
        }
        assertTrue(casos > 500, "casos: " + casos);
        assertEquals(List.of(), diferencias.subList(0, Math.min(10, diferencias.size())),
                diferencias.size() + " diferencias de " + casos);
    }

    @Test
    void utf8ConReemplazoComoCPython() {
        // Esperados de bytes.decode("utf-8", "replace") en Python 3.12.
        assertEquals("���", Py.utf8Reemplazo(new byte[] {(byte) 0xED, (byte) 0xA0, (byte) 0x80}));
        assertEquals("��", Py.utf8Reemplazo(new byte[] {(byte) 0xFF, (byte) 0xE9}));
        assertEquals("�", Py.utf8Reemplazo(new byte[] {(byte) 0xE2, (byte) 0x82}));
        assertEquals("�a", Py.utf8Reemplazo(new byte[] {(byte) 0xF0, (byte) 0x9F, (byte) 0x98, 'a'}));
        assertEquals("����", Py.utf8Reemplazo(new byte[] {(byte) 0xF4, (byte) 0x90, (byte) 0x80,
                (byte) 0x80}));
        assertEquals("��", Py.utf8Reemplazo(new byte[] {(byte) 0xC0, (byte) 0xAF}));
        assertEquals("é😀", Py.utf8Reemplazo("é😀".getBytes(StandardCharsets.UTF_8)));
    }
}
