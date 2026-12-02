package pe.prototipo.movilbuscador.api;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.Optional;
import java.util.function.Function;

import org.junit.jupiter.api.Test;

import pe.prototipo.movilbuscador.api.bitacora.BitacoraAcceso;
import pe.prototipo.movilbuscador.api.placa.FuenteAcceso;
import pe.prototipo.movilbuscador.api.util.Base64Python;
import pe.prototipo.movilbuscador.api.util.FechaIso;
import pe.prototipo.movilbuscador.api.util.FechaPydantic;
import pe.prototipo.movilbuscador.api.util.JsonPython;
import pe.prototipo.movilbuscador.api.util.Py;
import pe.prototipo.movilbuscador.api.web.ErrorApi;

/**
 * Prueba propia de DEV-B (no es la suite del TESTER): compara las utilidades que copian a Python con
 * los resultados de Python 3.12 + pydantic 2.14.4 de la imagen de la API en Python
 * ({@code diferencial-python.tsv}, generado con entradas fijas y aleatorias).
 */
class DiferencialPythonTest {

    private static String fecha(Function<String, Optional<OffsetDateTime>> f, String v) {
        try {
            return f.apply(v).map(Py::isoformat).orElse("ERR");
        } catch (FechaPydantic.Desborde e) {
            return "500";
        }
    }

    private static String obtenido(String tipo, String v) {
        return switch (tipo) {
            case "dt" -> fecha(FechaPydantic::utc, v);
            case "iso" -> fecha(FechaIso::utc, v);
            case "b64" -> Base64Python.urlsafe(v).map(b -> HexFormat.of().formatHex(b)).orElse("ERR");
            case "int" -> Py.enteroPydantic(v).map(Object::toString).orElse("ERR");
            case "repr" -> Py.reprFloat(Double.parseDouble(v));
            case "cursor" -> {
                try {
                    Object[] c = BitacoraAcceso.decodificarCursor(v);
                    yield Py.isoformat((OffsetDateTime) c[0]) + "|" + c[1];
                } catch (ErrorApi e) {
                    yield String.valueOf(e.estado());
                } catch (RuntimeException e) {
                    yield "500";
                }
            }
            case "fuente" -> {
                int dos = v.indexOf(':');
                yield FuenteAcceso.interpretar(Integer.parseInt(v.substring(0, dos)),
                        java.util.Base64.getDecoder().decode(v.substring(dos + 1)));
            }
            default -> throw new IllegalArgumentException(tipo);
        };
    }

    @Test
    void utilidadesComoPython() throws Exception {
        comparar("/diferencial-python.tsv");
    }

    @Test
    void fuenteDePlacasComoPython() throws Exception {
        comparar("/diferencial-fuente.tsv");
    }

    private void comparar(String archivo) throws Exception {
        List<String> fallas = new ArrayList<>();
        int total = 0;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(
                getClass().getResourceAsStream(archivo), StandardCharsets.UTF_8))) {
            String linea;
            while ((linea = r.readLine()) != null) {
                String[] p = linea.split("\t", -1);
                String entrada = (String) JsonPython.leer(p[1]);
                String obtenido = obtenido(p[0], entrada);
                total++;
                if (!obtenido.equals(p[2])) {
                    fallas.add(p[0] + " " + p[1] + " esperado=" + p[2] + " obtenido=" + obtenido);
                }
            }
        }
        fallas.forEach(System.out::println);
        assertTrue(fallas.isEmpty(), fallas.size() + " de " + total + " casos distintos de Python");
    }
}
