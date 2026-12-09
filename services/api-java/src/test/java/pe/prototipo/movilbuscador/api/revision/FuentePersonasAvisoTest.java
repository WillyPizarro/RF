package pe.prototipo.movilbuscador.api.revision;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.nio.charset.StandardCharsets;

import org.junit.jupiter.api.Test;

/** Validacion de la persona para el aviso al 105 (CONTRATO-HU-09 v1.4 §1.1). Datos sinteticos. */
class FuentePersonasAvisoTest {

    private static final String BUENA = """
            {"persona_id":"SIM-P-0001","nombres":"Ana","apellidos":"Prueba Muestra","documento":"SIM-00000001",
             "requisitoria":{"codigo":"SIM-RQP-0001","motivo":"m","autoridad":"a","fecha_emision":"2023-06-09"},
             "foto_ids":["SIM-P-0001__1"],"es_sintetico":true}""";

    private static FuentePersonas.Persona leer(String json) throws Exception {
        return FuentePersonas.interpretarPersona("SIM-P-0001", json.getBytes(StandardCharsets.UTF_8));
    }

    private static void fuera(String json) {
        assertThrows(FuentePersonas.FueraDeContrato.class, () -> leer(json));
    }

    @Test
    void personaValida() throws Exception {
        FuentePersonas.Persona p = leer(BUENA);
        assertEquals("SIM-RQP-0001", p.codigoRequisitoria());
        assertEquals("Ana Prueba Muestra", p.nombre());
    }

    @Test
    void fueraDeContrato() {
        fuera("no es json");
        fuera("[]");
        fuera(BUENA.replace("\"SIM-P-0001\",\"nombres\"", "\"SIM-P-0002\",\"nombres\""));
        fuera(BUENA.replace("\"nombres\":\"Ana\"", "\"nombres\":\"  \""));
        fuera(BUENA.replace("\"apellidos\":\"Prueba Muestra\"", "\"apellidos\":7"));
        fuera(BUENA.replace("\"codigo\":\"SIM-RQP-0001\",", ""));
        fuera(BUENA.replace("\"requisitoria\":{", "\"requisitoria\":null,\"x\":{"));
        fuera(BUENA.replace("\"es_sintetico\":true", "\"es_sintetico\":false"));
        fuera(BUENA.replace("\"es_sintetico\":true", "\"es_sintetico\":1"));
    }
}
