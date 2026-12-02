package pe.prototipo.movilbuscador.api.revision;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.time.OffsetDateTime;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import jakarta.servlet.http.HttpServletRequest;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import pe.prototipo.movilbuscador.api.seguridad.Acceso;
import pe.prototipo.movilbuscador.api.seguridad.UsuarioSesion;
import pe.prototipo.movilbuscador.api.util.Py;
import pe.prototipo.movilbuscador.api.web.ErrorApi;
import pe.prototipo.movilbuscador.api.web.FiltroTraza;
import pe.prototipo.movilbuscador.api.web.ParametrosConsulta;

/**
 * Lo que ve el agente de sus verificaciones ({@code app/consultas.py}; CONTRATO-HU-06 v1.1 §4).
 *
 * <ul>
 *   <li>Solo las consultas propias. Una ajena responde 404 CONSULTA_NO_ENCONTRADA (no revela que
 *       existe).</li>
 *   <li>Nunca trae score, candidatos ni la imagen, ni el motivo o el nombre del revisor.</li>
 *   <li>Una revision cuya hora de vencimiento ya paso se informa como vencida aunque la purga no haya
 *       corrido.</li>
 * </ul>
 */
@RestController
public class ConsultasControlador {

    private static final Logger LOG = LoggerFactory.getLogger("api.consultas");

    private static final String COLUMNAS = """
            SELECT c.id, c.creada_en, c.estado,
                   r.estado AS r_estado, r.decision, r.decidida_en,
                   (r.estado = 'pendiente' AND r.vence_en <= now()) AS r_vencida_sin_purgar
            FROM consulta c
            LEFT JOIN revision r ON r.consulta_id = c.id
            """;
    private static final String LISTA = COLUMNAS + """
            WHERE c.agente_id = CAST(:agente_id AS uuid) AND c.tipo = 'rostro' AND r.id IS NOT NULL
            ORDER BY c.creada_en DESC, c.id DESC
            LIMIT 200""";
    private static final String UNA = COLUMNAS
            + " WHERE c.id = CAST(:id AS uuid) AND c.agente_id = CAST(:agente_id AS uuid)";

    private final JdbcClient jdbc;
    private final Acceso acceso;

    public ConsultasControlador(JdbcClient jdbc, Acceso acceso) {
        this.jdbc = jdbc;
        this.acceso = acceso;
    }

    private static String iso(OffsetDateTime valor) {
        return valor == null ? null : Py.isoSegundosZ(valor);
    }

    /** {@code _forma}. */
    private static Map<String, Object> forma(ResultSet rs, int n) throws SQLException {
        String estado = rs.getString("estado");
        Map<String, Object> revision = null;
        String rEstado = rs.getString("r_estado");
        if (rEstado != null) {
            if (rs.getBoolean("r_vencida_sin_purgar")) {
                rEstado = "vencida";
                estado = "vencida";
            }
            boolean decidida = rEstado.equals("decidida");
            revision = new LinkedHashMap<>();
            revision.put("estado", rEstado);
            revision.put("decision", decidida ? rs.getString("decision") : null);
            revision.put("decidida_en", decidida ? iso(rs.getObject("decidida_en", OffsetDateTime.class)) : null);
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("consulta_id", rs.getString("id"));
        m.put("consultado_en", iso(rs.getObject("creada_en", OffsetDateTime.class)));
        m.put("estado", estado);
        m.put("revision", revision);
        return m;
    }

    @GetMapping("/v1/consultas")
    public ResponseEntity<Object> misConsultas(HttpServletRequest request) {
        UsuarioSesion agente = acceso.requiereRol(request, "agente");
        // tipo: Literal["rostro"], obligatorio (el ultimo valor gana, como en Starlette).
        Optional<String> tipo = ParametrosConsulta.de(request).valor("tipo");
        if (tipo.isEmpty() || !tipo.get().equals("rostro")) {
            throw ErrorApi.solicitudInvalida();
        }
        List<Map<String, Object>> consultas;
        try {
            consultas = jdbc.sql(LISTA).param("agente_id", agente.id()).query(ConsultasControlador::forma).list();
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("consultas_no_leidas");
            throw ErrorApi.servicioNoDisponible();
        }
        return json(Map.of("consultas", consultas));
    }

    @GetMapping("/v1/consultas/{id}")
    public ResponseEntity<Object> miConsulta(HttpServletRequest request) {
        UsuarioSesion agente = acceso.requiereRol(request, "agente");
        ErrorApi noEncontrada = new ErrorApi(404, "CONSULTA_NO_ENCONTRADA", "La consulta no existe");
        Optional<String> cid = Py.uuid(FiltroTraza.camino(request).split("/", -1)[3]);
        if (cid.isEmpty()) {
            throw noEncontrada;
        }
        Optional<Map<String, Object>> fila;
        try {
            fila = jdbc.sql(UNA).param("id", cid.get()).param("agente_id", agente.id())
                    .query(ConsultasControlador::forma).optional();
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("consulta_no_leida");
            throw ErrorApi.servicioNoDisponible();
        }
        return json(fila.orElseThrow(() -> noEncontrada));
    }

    private static ResponseEntity<Object> json(Object cuerpo) {
        return ResponseEntity.ok().contentType(MediaType.APPLICATION_JSON).body(cuerpo);
    }
}
