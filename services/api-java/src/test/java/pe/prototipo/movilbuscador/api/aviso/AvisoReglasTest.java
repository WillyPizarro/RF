package pe.prototipo.movilbuscador.api.aviso;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.LinkedHashMap;
import java.util.Map;

import org.junit.jupiter.api.Test;

import pe.prototipo.movilbuscador.api.web.ErrorApi;

/** Reglas puras del aviso simulado al 105 (CONTRATO-HU-09 v1.4 §1). Prueba propia de DEV-B. */
class AvisoReglasTest {

    private static AvisoControlador.Consulta placa(String resultado, String estado) {
        return new AvisoControlador.Consulta("x", "placa", "ABC-123", resultado, estado, null, null);
    }

    private static AvisoControlador.Consulta rostro(String revision, String decision) {
        return new AvisoControlador.Consulta("x", "rostro", null, "candidato", "revisada", revision, decision);
    }

    @Test
    void placaHabilitadaSoloConRequisitoriaYCompletada() {
        assertTrue(placa("con_requisitoria", "completada").habilitada());
        assertFalse(placa("sin_requisitoria", "completada").habilitada());
        assertFalse(placa("placa_no_registrada", "completada").habilitada());
        assertFalse(placa("error", "error").habilitada());
        assertFalse(placa("con_requisitoria", "error").habilitada());
    }

    @Test
    void rostroHabilitadoSoloConRevisionDecididaYConfirmada() {
        assertTrue(rostro("decidida", "confirmar").habilitada());
        assertFalse(rostro("decidida", "descartar").habilitada());
        assertFalse(rostro("decidida", "no_concluyente").habilitada());
        assertFalse(rostro("pendiente", null).habilitada());
        assertFalse(rostro("vencida", null).habilitada());
        assertFalse(rostro(null, null).habilitada()); // sin coincidencia, rechazada o no concluyente sin revision
    }

    private static Map<String, Object> cuerpo(Object... pares) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i < pares.length; i += 2) {
            m.put((String) pares[i], pares[i + 1]);
        }
        return m;
    }

    private static void invalido(Map<String, Object> c) {
        ErrorApi e = assertThrows(ErrorApi.class, () -> AvisoControlador.ubicacionDisponible(c));
        assertEquals(422, e.estado());
    }

    @Test
    void cuerpoEstricto() {
        assertTrue(AvisoControlador.ubicacionDisponible(cuerpo("ubicacion_disponible", true)));
        assertFalse(AvisoControlador.ubicacionDisponible(cuerpo("ubicacion_disponible", false)));
        invalido(cuerpo());
        invalido(cuerpo("ubicacion_disponible", "true"));
        invalido(cuerpo("ubicacion_disponible", 1));
        invalido(cuerpo("ubicacion_disponible", null));
        // cualquier campo de mas, incluidas unas coordenadas (ADR-0016 punto 4)
        invalido(cuerpo("ubicacion_disponible", true, "latitud", -12.04));
        invalido(cuerpo("ubicacion_disponible", true, "extra", null));
    }
}
