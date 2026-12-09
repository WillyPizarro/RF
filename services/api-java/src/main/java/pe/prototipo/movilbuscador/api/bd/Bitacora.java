package pe.prototipo.movilbuscador.api.bd;

import java.util.LinkedHashMap;
import java.util.Map;

import jakarta.servlet.http.HttpServletRequest;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import tools.jackson.databind.json.JsonMapper;

import pe.prototipo.movilbuscador.api.web.FiltroTraza;

/**
 * Escritura en la bitacora (ADR-0005; {@code app/bitacora.py}). Fail-closed: quien llama escribe
 * dentro de su transaccion y, si la escritura falla, no entrega el resultado (1.15).
 * Nunca se registran claves, tokens ni imagenes en {@code parametros}.
 */
@Component
public class Bitacora {

    private static final JsonMapper JSON = JsonMapper.builder().build();

    private static final String INSERTAR = """
            INSERT INTO bitacora
                (usuario_id, rol, tipo_evento, motivo, parametros, resultado, consulta_id, codigo_error, id_traza,
                 score, version_modelo, version_umbral, captura_id)
            VALUES (:usuario_id, :rol, :tipo_evento, :motivo, CAST(:parametros AS jsonb), :resultado,
                    CAST(:consulta_id AS uuid), :codigo_error, :id_traza,
                    :score, :version_modelo, :version_umbral, CAST(:captura_id AS uuid))
            """;

    private final JdbcClient jdbc;

    public Bitacora(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    /** Un evento. {@code request} es null en los eventos del proceso periodico (sin id de traza). */
    public Evento evento(HttpServletRequest request, String tipoEvento) {
        return new Evento(request, tipoEvento);
    }

    public final class Evento {
        private final Map<String, Object> valores = new LinkedHashMap<>();

        private Evento(HttpServletRequest request, String tipoEvento) {
            valores.put("usuario_id", null);
            valores.put("rol", null);
            valores.put("tipo_evento", tipoEvento);
            valores.put("motivo", null);
            valores.put("parametros", null);
            valores.put("resultado", null);
            valores.put("consulta_id", null);
            valores.put("codigo_error", null);
            String traza = request != null ? FiltroTraza.idTraza(request) : "";
            valores.put("id_traza", traza.isEmpty() ? null : traza);
            valores.put("score", null);
            valores.put("version_modelo", null);
            valores.put("version_umbral", null);
            valores.put("captura_id", null);
        }

        public Evento usuario(Object usuarioId, String rol) {
            valores.put("usuario_id", texto(usuarioId));
            valores.put("rol", rol);
            return this;
        }

        public Evento parametros(Map<String, ?> parametros) {
            valores.put("parametros", parametros == null ? null : JSON.writeValueAsString(parametros));
            return this;
        }

        public Evento codigoError(String codigo) {
            valores.put("codigo_error", codigo);
            return this;
        }

        public Evento motivo(String motivo) {
            valores.put("motivo", motivo);
            return this;
        }

        public Evento resultado(String resultado) {
            valores.put("resultado", resultado);
            return this;
        }

        public Evento consulta(Object consultaId) {
            valores.put("consulta_id", texto(consultaId));
            return this;
        }

        public Evento captura(Object capturaId) {
            valores.put("captura_id", texto(capturaId));
            return this;
        }

        public Evento score(Double score) {
            valores.put("score", score);
            return this;
        }

        public Evento versiones(String modelo, String umbral) {
            valores.put("version_modelo", modelo);
            valores.put("version_umbral", umbral);
            return this;
        }

        /** Escribe el evento en la transaccion en curso. */
        public void registrar() {
            jdbc.sql(INSERTAR).params(valores).update();
        }
    }

    // str(x) if x else None
    private static String texto(Object valor) {
        if (valor == null) {
            return null;
        }
        String s = valor.toString();
        return s.isEmpty() ? null : s;
    }
}
