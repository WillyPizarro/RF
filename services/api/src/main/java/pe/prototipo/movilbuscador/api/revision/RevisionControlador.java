package pe.prototipo.movilbuscador.api.revision;

import java.io.IOException;
import java.math.BigInteger;
import java.time.OffsetDateTime;
import java.util.ArrayList;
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
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

import pe.prototipo.movilbuscador.api.bd.Bitacora;
import pe.prototipo.movilbuscador.api.rostro.Captura;
import pe.prototipo.movilbuscador.api.seguridad.Acceso;
import pe.prototipo.movilbuscador.api.seguridad.UsuarioSesion;
import pe.prototipo.movilbuscador.api.util.JsonPython;
import pe.prototipo.movilbuscador.api.util.Py;
import pe.prototipo.movilbuscador.api.util.PyTexto;
import pe.prototipo.movilbuscador.api.web.ErrorApi;
import pe.prototipo.movilbuscador.api.web.FiltroTraza;

/**
 * Revision humana de una posible coincidencia ({@code app/revisiones.py}; CONTRATO-HU-06 v1.1 §1 a §3;
 * ADR-0003, ADR-0005, ADR-0008, ADR-0004 §5).
 *
 * <ul>
 *   <li>Solo el rol {@code revisor}. Sin score y sin datos de la persona de referencia: solo las dos
 *       fotos.</li>
 *   <li>{@code GET .../captura} registra CAPTURA_VISTA en cada apertura, antes de responder; si la
 *       bitacora falla, no se entrega la imagen.</li>
 *   <li>La decision, el borrado fisico de la captura y los dos eventos van en una sola transaccion. Con
 *       dos decisiones a la vez solo una gana: el UPDATE exige {@code estado = 'pendiente'} y bloquea la
 *       fila; la otra recibe 409 REVISION_NO_PENDIENTE.</li>
 *   <li>Nada automatico despues de decidir. Las imagenes nunca se registran ni se escriben en disco.</li>
 * </ul>
 * Los parametros de camino salen del camino como lo ve Starlette ({@link FiltroTraza#camino}).
 */
@RestController
public class RevisionControlador {

    private static final Logger LOG = LoggerFactory.getLogger("api.revisiones");

    private static final List<String> DECISIONES = List.of("confirmar", "descartar", "no_concluyente");
    private static final int MOTIVO_MINIMO = 10;
    private static final String FUENTE_PERSONAS = "requisitorias-personas";

    // Una revision cuya hora de vencimiento ya paso cuenta como vencida aunque la purga no haya corrido.
    private static final String PENDIENTE = "r.estado = 'pendiente' AND r.vence_en > now()";

    private static final String COLA = """
            SELECT r.id, r.consulta_id, r.creada_en, r.vence_en, p.nombre, c.motivo_codigo, c.motivo_texto,
                   (SELECT count(*) FROM candidato k WHERE k.consulta_id = r.consulta_id) AS candidatos
            FROM revision r
            JOIN consulta c ON c.id = r.consulta_id
            JOIN usuario_perfil p ON p.id = c.agente_id
            WHERE %s AND c.agente_id <> CAST(:revisor_id AS uuid)
            ORDER BY r.creada_en, r.id""".formatted(PENDIENTE);
    private static final String DETALLE = """
            SELECT r.id, r.consulta_id, r.estado, (%s) AS vigente, r.creada_en, r.vence_en,
                   p.nombre, c.motivo_codigo, c.motivo_texto, c.agente_id
            FROM revision r
            JOIN consulta c ON c.id = r.consulta_id
            JOIN usuario_perfil p ON p.id = c.agente_id
            WHERE r.id = CAST(:id AS uuid)""".formatted(PENDIENTE);
    private static final String ORDENES =
            "SELECT orden FROM candidato WHERE consulta_id = CAST(:consulta_id AS uuid) ORDER BY orden";
    private static final String CAPTURA =
            "SELECT id, imagen_cifrada, nonce FROM captura_pendiente WHERE consulta_id = CAST(:consulta_id AS uuid)";
    private static final String PERSONA_DEL_CANDIDATO =
            "SELECT persona_ref_id FROM candidato WHERE consulta_id = CAST(:consulta_id AS uuid) AND orden = :orden";
    private static final String DECIDIR = """
            UPDATE revision r
            SET estado = 'decidida', revisor_id = CAST(:revisor_id AS uuid), decision = :decision,
                motivo_decision = :motivo, decidida_en = now()
            WHERE r.id = CAST(:id AS uuid) AND %s
            RETURNING r.decidida_en""".formatted(PENDIENTE);
    private static final String CONSULTA_REVISADA =
            "UPDATE consulta SET estado = 'revisada' WHERE id = CAST(:consulta_id AS uuid)";
    private static final String BORRAR_CAPTURA =
            "DELETE FROM captura_pendiente WHERE consulta_id = CAST(:consulta_id AS uuid) RETURNING id";

    private record Detalle(String id, String consultaId, String estado, boolean vigente, OffsetDateTime creadaEn,
            OffsetDateTime venceEn, String nombre, String motivoCodigo, String motivoTexto, String agenteId,
            List<Integer> ordenes) {

        String estadoVisible() {
            return estado.equals("pendiente") && !vigente ? "vencida" : estado;
        }
    }

    private final JdbcClient jdbc;
    private final TransactionTemplate transacciones;
    private final Bitacora bitacora;
    private final Acceso acceso;
    private final Captura captura;
    private final FuentePersonas personas;

    public RevisionControlador(JdbcClient jdbc, TransactionTemplate transacciones, Bitacora bitacora, Acceso acceso,
            Captura captura, FuentePersonas personas) {
        this.jdbc = jdbc;
        this.transacciones = transacciones;
        this.bitacora = bitacora;
        this.acceso = acceso;
        this.captura = captura;
        this.personas = personas;
    }

    /** Un segmento del camino de Starlette: /v1/revisiones/{id}/... → 3, {orden} → 5. */
    private static String segmento(HttpServletRequest request, int i) {
        return FiltroTraza.camino(request).split("/", -1)[i];
    }

    private static ErrorApi noEncontrada() {
        return new ErrorApi(404, "REVISION_NO_ENCONTRADA", "La revisión no existe");
    }

    private static ErrorApi capturaEliminada() {
        return new ErrorApi(410, "CAPTURA_ELIMINADA", "La captura ya no existe");
    }

    private static Map<String, Object> motivo(String codigo, String texto) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("codigo", codigo);
        m.put("texto", texto);
        return m;
    }

    private static Map<String, Object> agente(String nombre) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("nombre", nombre);
        return m;
    }

    private Detalle detalle(HttpServletRequest request, UsuarioSesion revisor) {
        Optional<String> rid = Py.uuid(segmento(request, 3));
        if (rid.isEmpty()) {
            throw noEncontrada();
        }
        Optional<Detalle> fila;
        try {
            fila = jdbc.sql(DETALLE).param("id", rid.get()).query((rs, n) -> new Detalle(
                    rs.getString("id"), rs.getString("consulta_id"), rs.getString("estado"), rs.getBoolean("vigente"),
                    rs.getObject("creada_en", OffsetDateTime.class), rs.getObject("vence_en", OffsetDateTime.class),
                    rs.getString("nombre"), rs.getString("motivo_codigo"), rs.getString("motivo_texto"),
                    rs.getString("agente_id"), List.of())).optional();
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("revision_no_leida");
            throw ErrorApi.servicioNoDisponible();
        }
        Detalle d = fila.orElseThrow(RevisionControlador::noEncontrada);
        if (d.agenteId().equals(revisor.id())) {
            try {
                transacciones.executeWithoutResult(tx -> bitacora.evento(request, "ACCESO_DENEGADO")
                        .usuario(revisor.id(), revisor.rol()).parametros(Acceso.rutaYMetodo(request))
                        .codigoError("SIN_PERMISO").consulta(d.consultaId()).registrar());
            } catch (RuntimeException e) {
                throw ErrorApi.servicioNoDisponible();
            }
            throw ErrorApi.sinPermiso();
        }
        try {
            List<Integer> ordenes = jdbc.sql(ORDENES).param("consulta_id", d.consultaId())
                    .query((rs, n) -> rs.getInt("orden")).list();
            return new Detalle(d.id(), d.consultaId(), d.estado(), d.vigente(), d.creadaEn(),
                    d.venceEn(), d.nombre(), d.motivoCodigo(), d.motivoTexto(), d.agenteId(), ordenes);
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("revision_no_leida");
            throw ErrorApi.servicioNoDisponible();
        }
    }

    // --- cola y detalle (§1) ---------------------------------------------------------------------------

    @GetMapping("/v1/revisiones")
    public ResponseEntity<Object> cola(HttpServletRequest request) {
        UsuarioSesion revisor = acceso.requiereRol(request, "revisor");
        List<Map<String, Object>> revisiones;
        try {
            revisiones = jdbc.sql(COLA).param("revisor_id", revisor.id()).query((rs, n) -> {
                Map<String, Object> m = new LinkedHashMap<>();
                m.put("revision_id", rs.getString("id"));
                m.put("consulta_id", rs.getString("consulta_id"));
                m.put("creada_en", Py.isoSegundosZ(rs.getObject("creada_en", OffsetDateTime.class)));
                m.put("vence_en", Py.isoSegundosZ(rs.getObject("vence_en", OffsetDateTime.class)));
                m.put("agente", agente(rs.getString("nombre")));
                m.put("motivo", motivo(rs.getString("motivo_codigo"), rs.getString("motivo_texto")));
                m.put("candidatos", rs.getLong("candidatos"));
                return m;
            }).list();
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("cola_no_leida");
            throw ErrorApi.servicioNoDisponible();
        }
        return json(Map.of("revisiones", revisiones));
    }

    @GetMapping("/v1/revisiones/{id}")
    public ResponseEntity<Object> verDetalle(HttpServletRequest request) {
        UsuarioSesion revisor = acceso.requiereRol(request, "revisor");
        Detalle f = detalle(request, revisor);
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("revision_id", f.id());
        r.put("consulta_id", f.consultaId());
        r.put("estado", f.estadoVisible());
        r.put("creada_en", Py.isoSegundosZ(f.creadaEn()));
        r.put("vence_en", Py.isoSegundosZ(f.venceEn()));
        r.put("agente", agente(f.nombre()));
        r.put("motivo", motivo(f.motivoCodigo(), f.motivoTexto()));
        List<Map<String, Object>> candidatos = new ArrayList<>();
        for (int o : f.ordenes()) {
            candidatos.add(Map.of("orden", o));
        }
        r.put("candidatos", candidatos);
        return json(r);
    }

    // --- imagenes (§2) ---------------------------------------------------------------------------------

    @GetMapping("/v1/revisiones/{id}/captura")
    public ResponseEntity<byte[]> verCaptura(HttpServletRequest request) {
        UsuarioSesion revisor = acceso.requiereRol(request, "revisor");
        Detalle f = detalle(request, revisor);
        if (!f.estadoVisible().equals("pendiente")) {
            throw capturaEliminada();
        }
        byte[] imagen;
        try {
            imagen = transacciones.execute(tx -> {
                Optional<Object[]> fila = jdbc.sql(CAPTURA).param("consulta_id", f.consultaId())
                        .query((rs, n) -> new Object[] {rs.getString("id"), rs.getBytes("imagen_cifrada"),
                                rs.getBytes("nonce")})
                        .optional();
                if (fila.isEmpty()) {
                    throw capturaEliminada();
                }
                Object[] c = fila.get();
                byte[] claro = captura.descifrar((byte[]) c[1], (byte[]) c[2], f.consultaId());
                // Cada apertura queda registrada ANTES de responder; sin registro, sin imagen.
                bitacora.evento(request, "CAPTURA_VISTA").usuario(revisor.id(), revisor.rol())
                        .consulta(f.consultaId()).captura(c[0]).registrar();
                return claro;
            });
        } catch (ErrorApi e) {
            throw e;
        } catch (Captura.LlaveNoDisponible e) {
            LOG.atWarn().log("captura_llave_no_disponible");
            throw ErrorApi.servicioNoDisponible();
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("captura_no_entregada");
            throw ErrorApi.servicioNoDisponible();
        }
        return ResponseEntity.ok().contentType(MediaType.IMAGE_JPEG).body(imagen);
    }

    @GetMapping("/v1/revisiones/{id}/referencia/{orden}")
    public ResponseEntity<byte[]> verReferencia(HttpServletRequest request) {
        UsuarioSesion revisor = acceso.requiereRol(request, "revisor");
        Detalle f = detalle(request, revisor);
        if (!f.estadoVisible().equals("pendiente")) {
            throw capturaEliminada();
        }
        String orden = segmento(request, 5);
        if (!PyTexto.isdigit(orden)) {
            throw candidatoNoEncontrado();
        }
        // int() de un digito no decimal o de mas de 4300 digitos: ValueError sin atrapar (500).
        BigInteger numero = PyTexto.entero(orden).orElseThrow(() -> new IllegalArgumentException("ValueError"));
        if (numero.bitLength() > 31 || !f.ordenes().contains(numero.intValue())) {
            throw candidatoNoEncontrado();
        }
        String persona;
        try {
            persona = jdbc.sql(PERSONA_DEL_CANDIDATO).param("consulta_id", f.consultaId())
                    .param("orden", numero.intValue()).query((rs, n) -> rs.getString("persona_ref_id")).single();
        } catch (RuntimeException e) {
            throw ErrorApi.servicioNoDisponible();
        }
        FuentePersonas.Imagen imagen;
        try {
            imagen = personas.foto(persona);
        } catch (FuentePersonas.Falla e) {
            if (e.estado() == 500) {
                throw new IllegalStateException(e.nombre()); // Python no la atrapa
            }
            LOG.atWarn().addKeyValue("tipo", e.nombre()).log("referencia_no_disponible");
            try {
                transacciones.executeWithoutResult(tx -> bitacora.evento(request, "ERROR_FUENTE")
                        .usuario(revisor.id(), revisor.rol()).parametros(Map.of("fuente", FUENTE_PERSONAS))
                        .resultado("error").codigoError("FUENTE_NO_DISPONIBLE").consulta(f.consultaId())
                        .registrar());
            } catch (RuntimeException eb) {
                throw ErrorApi.servicioNoDisponible();
            }
            throw new ErrorApi(503, "FUENTE_NO_DISPONIBLE", "No se pudo cargar la imagen; intente nuevamente");
        }
        return ResponseEntity.ok().contentType(MediaType.parseMediaType(imagen.tipo())).body(imagen.contenido());
    }

    private static ErrorApi candidatoNoEncontrado() {
        return new ErrorApi(404, "CANDIDATO_NO_ENCONTRADO", "El candidato no existe");
    }

    // --- decidir (§3) ------------------------------------------------------------------------------------

    /** {@code await request.json()}: cualquier ValueError da {}; RecursionError no se atrapa (500). */
    private static Map<?, ?> cuerpoDecision(HttpServletRequest request) {
        byte[] bytes;
        try {
            bytes = request.getInputStream().readAllBytes();
        } catch (IOException e) {
            throw new IllegalStateException("cuerpo ilegible", e);
        }
        Object valor;
        try {
            valor = JsonPython.leer(bytes);
        } catch (JsonPython.ErrorSintaxis | JsonPython.ErrorCodificacion | JsonPython.ErrorValor e) {
            return Map.of();
        }
        return valor instanceof Map<?, ?> m ? m : Map.of();
    }

    @PostMapping("/v1/revisiones/{id}/decision")
    public ResponseEntity<Object> decidir(HttpServletRequest request) {
        UsuarioSesion revisor = acceso.requiereRol(request, "revisor");
        Map<?, ?> cuerpo = cuerpoDecision(request);
        Object decisionRecibida = cuerpo.get("decision");
        Object motivoRecibido = cuerpo.get("motivo");
        if (!(decisionRecibida instanceof String decision) || !DECISIONES.contains(decision)) {
            throw new ErrorApi(422, "DECISION_REQUERIDA", "Elija una decisión");
        }
        String motivo = motivoRecibido instanceof String s ? Py.strip(s) : "";
        if (Py.len(motivo) < MOTIVO_MINIMO) {
            throw new ErrorApi(422, "MOTIVO_REQUERIDO", "Escriba el motivo de su decisión");
        }

        Detalle f = detalle(request, revisor);

        OffsetDateTime decididaEn;
        try {
            decididaEn = transacciones.execute(tx -> {
                Py.comoAsyncpg(motivo);
                Optional<OffsetDateTime> hecha = jdbc.sql(DECIDIR).param("id", f.id()).param("revisor_id", revisor.id())
                        .param("decision", decision).param("motivo", motivo)
                        .query((rs, n) -> rs.getObject("decidida_en", OffsetDateTime.class)).optional();
                if (hecha.isEmpty()) {
                    throw new ErrorApi(409, "REVISION_NO_PENDIENTE", "Esta revisión ya no está pendiente");
                }
                jdbc.sql(CONSULTA_REVISADA).param("consulta_id", f.consultaId()).update();
                List<String> borrada = jdbc.sql(BORRAR_CAPTURA).param("consulta_id", f.consultaId())
                        .query((rs, n) -> rs.getString("id")).list();
                String capturaId = borrada.isEmpty() ? null : borrada.get(0);
                bitacora.evento(request, "DECISION_REVISION").usuario(revisor.id(), revisor.rol()).motivo(motivo)
                        .parametros(Map.of("decision", decision)).resultado(decision).consulta(f.consultaId())
                        .captura(capturaId).registrar();
                if (capturaId != null) {
                    bitacora.evento(request, "CAPTURA_ELIMINADA").usuario(revisor.id(), revisor.rol())
                            .parametros(Map.of("causa", "decision")).consulta(f.consultaId()).captura(capturaId)
                            .registrar();
                }
                return hecha.get();
            });
        } catch (ErrorApi e) {
            throw e;
        } catch (RuntimeException e) { // sin registro no se guarda la decision ni se borra la captura
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("decision_no_registrada");
            throw ErrorApi.servicioNoDisponible();
        }
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("revision_id", f.id());
        r.put("decision", decision);
        r.put("decidida_en", Py.isoSegundosZ(decididaEn));
        return json(r);
    }

    private static ResponseEntity<Object> json(Object cuerpo) {
        return ResponseEntity.ok().contentType(MediaType.APPLICATION_JSON).body(cuerpo);
    }
}
