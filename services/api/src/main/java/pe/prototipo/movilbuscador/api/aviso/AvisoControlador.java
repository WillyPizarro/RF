package pe.prototipo.movilbuscador.api.aviso;

import java.math.BigInteger;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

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
import pe.prototipo.movilbuscador.api.revision.FuentePersonas;
import pe.prototipo.movilbuscador.api.seguridad.Acceso;
import pe.prototipo.movilbuscador.api.seguridad.UsuarioSesion;
import pe.prototipo.movilbuscador.api.util.Py;
import pe.prototipo.movilbuscador.api.util.PyTexto;
import pe.prototipo.movilbuscador.api.web.CuerpoJson;
import pe.prototipo.movilbuscador.api.web.ErrorApi;
import pe.prototipo.movilbuscador.api.web.FiltroTraza;

/**
 * Aviso simulado al 105 (HU-09; CONTRATO-HU-09 v1.4 §1 y §2; ADR-0016).
 *
 * <ul>
 *   <li>Solo el rol agente y solo sobre sus consultas: otro rol, 403 con ACCESO_DENEGADO; una consulta
 *       ajena, inexistente o con un id que no es UUID, 404 CONSULTA_NO_ENCONTRADA.</li>
 *   <li>El aviso registrado ES el evento AVISO_105_SIMULADO de la bitacora (sin tabla ni migracion
 *       nueva): si la bitacora no se puede escribir, no queda aviso (E8). {@code registrado_en} es su
 *       {@code ocurrido_en}.</li>
 *   <li>Un aviso por consulta: el POST bloquea la fila de la consulta ({@code FOR UPDATE}) antes de mirar
 *       si ya hay aviso, asi dos POST a la vez se ordenan y el segundo ve el evento del primero.</li>
 *   <li>La API no llama ni envia nada fuera del sistema. Nunca recibe ni guarda coordenadas: el cuerpo
 *       solo admite {@code ubicacion_disponible}.</li>
 * </ul>
 */
@RestController
public class AvisoControlador {

    private static final Logger LOG = LoggerFactory.getLogger("api.aviso");

    static final String EVENTO = "AVISO_105_SIMULADO";
    private static final String MENSAJE_FUENTE = "No se pudo completar la consulta; intente nuevamente";

    private static final String CONSULTA = """
            SELECT c.id, c.tipo, c.placa, c.resultado, c.estado, r.estado AS r_estado, r.decision
            FROM consulta c
            LEFT JOIN revision r ON r.consulta_id = c.id
            WHERE c.id = CAST(:id AS uuid) AND c.agente_id = CAST(:agente_id AS uuid)""";
    private static final String BLOQUEAR = """
            SELECT id FROM consulta
            WHERE id = CAST(:id AS uuid) AND agente_id = CAST(:agente_id AS uuid)
            FOR UPDATE""";
    private static final String AVISO = """
            SELECT ocurrido_en FROM bitacora
            WHERE tipo_evento = 'AVISO_105_SIMULADO' AND consulta_id = CAST(:id AS uuid)
            ORDER BY ocurrido_en, id LIMIT 1""";
    private static final String CANDIDATOS = """
            SELECT orden, persona_ref_id FROM candidato
            WHERE consulta_id = CAST(:id AS uuid) ORDER BY orden""";
    private static final String PERSONA_DEL_CANDIDATO = """
            SELECT persona_ref_id FROM candidato
            WHERE consulta_id = CAST(:id AS uuid) AND orden = :orden""";

    private final JdbcClient jdbc;
    private final TransactionTemplate transacciones;
    private final Acceso acceso;
    private final Bitacora bitacora;
    private final FuentePersonas fuente;

    public AvisoControlador(JdbcClient jdbc, TransactionTemplate transacciones, Acceso acceso, Bitacora bitacora,
            FuentePersonas fuente) {
        this.jdbc = jdbc;
        this.transacciones = transacciones;
        this.acceso = acceso;
        this.bitacora = bitacora;
        this.fuente = fuente;
    }

    /** La consulta y su revision, tal como las ve el aviso. */
    record Consulta(String id, String tipo, String placa, String resultado, String estado, String revisionEstado,
            String decision) {

        /** §1, "Consulta habilitada". */
        boolean habilitada() {
            if (tipo.equals("placa")) {
                return "con_requisitoria".equals(resultado) && "completada".equals(estado);
            }
            return rostroConfirmado();
        }

        boolean rostroConfirmado() {
            return tipo.equals("rostro") && "decidida".equals(revisionEstado) && "confirmar".equals(decision);
        }
    }

    private static ErrorApi noEncontrada() {
        return new ErrorApi(404, "CONSULTA_NO_ENCONTRADA", "La consulta no existe");
    }

    /** El {@code {id}} del camino (como Starlette) en forma canonica, o 404 (V15). */
    private static String idDe(HttpServletRequest request) {
        return Py.uuid(FiltroTraza.camino(request).split("/", -1)[3]).orElseThrow(AvisoControlador::noEncontrada);
    }

    private Optional<Consulta> consulta(String id, String agenteId) {
        return jdbc.sql(CONSULTA).param("id", id).param("agente_id", agenteId)
                .query((rs, n) -> new Consulta(rs.getString("id"), rs.getString("tipo"), rs.getString("placa"),
                        rs.getString("resultado"), rs.getString("estado"), rs.getString("r_estado"),
                        rs.getString("decision")))
                .optional();
    }

    private Optional<OffsetDateTime> avisoRegistrado(String id) {
        return jdbc.sql(AVISO).param("id", id).query((rs, n) -> rs.getObject("ocurrido_en", OffsetDateTime.class))
                .optional();
    }

    @GetMapping("/v1/consultas/{id}/referencia/{orden}")
    public ResponseEntity<byte[]> verReferencia(HttpServletRequest request) {
        UsuarioSesion agente = acceso.requiereRol(request, "agente");
        String id = idDe(request);
        int orden;
        String persona;
        try {
            Consulta c = consulta(id, agente.id()).orElseThrow(AvisoControlador::noEncontrada);
            if (!c.rostroConfirmado()) {
                throw new ErrorApi(409, "REFERENCIA_NO_HABILITADA", "Esta consulta no permite ver la foto de referencia");
            }
            orden = PyTexto.entero(FiltroTraza.camino(request).split("/", -1)[5])
                    .filter(n -> n.signum() > 0 && n.bitLength() <= 31)
                    .map(BigInteger::intValue)
                    .orElseThrow(AvisoControlador::candidatoNoEncontrado);
            persona = jdbc.sql(PERSONA_DEL_CANDIDATO).param("id", c.id()).param("orden", orden)
                    .query(String.class).optional().orElseThrow(AvisoControlador::candidatoNoEncontrado);
        } catch (ErrorApi e) {
            throw e;
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("referencia_no_leida");
            throw ErrorApi.servicioNoDisponible();
        }

        FuentePersonas.Imagen imagen;
        try {
            imagen = fuente.fotoParaAgente(persona);
        } catch (FuentePersonas.Falla e) {
            LOG.atWarn().addKeyValue("tipo", e.nombre()).log("referencia_no_disponible");
            registrarReferencia(request, agente, id, "ERROR_FUENTE", Map.of("fuente", "requisitorias-personas"));
            throw new ErrorApi(503, "FUENTE_NO_DISPONIBLE", "No se pudo cargar la imagen; intente nuevamente");
        }
        registrarReferencia(request, agente, id, "REFERENCIA_VISTA", Map.of("orden", orden));
        return ResponseEntity.ok().contentType(MediaType.parseMediaType(imagen.tipo())).body(imagen.contenido());
    }

    private static ErrorApi candidatoNoEncontrado() {
        return new ErrorApi(404, "CANDIDATO_NO_ENCONTRADO", "El candidato no existe");
    }

    private void registrarReferencia(HttpServletRequest request, UsuarioSesion agente, String id, String tipo,
            Map<String, Object> parametros) {
        try {
            transacciones.executeWithoutResult(tx -> {
                var evento = bitacora.evento(request, tipo).usuario(agente.id(), agente.rol())
                        .consulta(id).parametros(parametros);
                if ("ERROR_FUENTE".equals(tipo)) {
                    evento.resultado("error").codigoError("FUENTE_NO_DISPONIBLE");
                }
                evento.registrar();
            });
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("referencia_no_registrada");
            throw ErrorApi.servicioNoDisponible();
        }
    }

    // --- §1.1 GET: vista previa (no registra nada) ------------------------------------------------

    @GetMapping("/v1/consultas/{id}/aviso-105")
    public ResponseEntity<Object> vistaPrevia(HttpServletRequest request) {
        UsuarioSesion agente = acceso.requiereRol(request, "agente");
        String id = idDe(request);
        Consulta c;
        Optional<OffsetDateTime> registrado;
        List<Map<String, Object>> filas = List.of();
        try {
            c = consulta(id, agente.id()).orElse(null);
            if (c == null) {
                throw noEncontrada();
            }
            registrado = avisoRegistrado(c.id());
            if (c.habilitada() && c.tipo().equals("rostro")) {
                filas = jdbc.sql(CANDIDATOS).param("id", c.id()).query((rs, n) -> {
                    Map<String, Object> f = new LinkedHashMap<>();
                    f.put("orden", rs.getInt("orden"));
                    f.put("persona_ref_id", rs.getString("persona_ref_id"));
                    return f;
                }).list();
            }
        } catch (ErrorApi e) {
            throw e;
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("aviso_no_leido");
            throw ErrorApi.servicioNoDisponible();
        }

        Map<String, Object> mensaje = null;
        if (c.habilitada()) {
            mensaje = new LinkedHashMap<>();
            if (c.tipo().equals("placa")) {
                mensaje.put("placa", c.placa());
                mensaje.put("candidatos", null);
            } else {
                mensaje.put("placa", null);
                mensaje.put("candidatos", candidatos(filas));
            }
        }
        Map<String, Object> cuerpo = new LinkedHashMap<>();
        cuerpo.put("consulta_id", c.id());
        cuerpo.put("tipo", c.tipo());
        cuerpo.put("habilitado", c.habilitada() && registrado.isEmpty());
        cuerpo.put("registrado_en", registrado.map(Py::isoSegundosZ).orElse(null));
        cuerpo.put("mensaje", mensaje);
        return ResponseEntity.ok().contentType(MediaType.APPLICATION_JSON).body(cuerpo);
    }

    /** Codigo y nombre de cada candidato desde la fuente; si una falla, error y nunca un mensaje a medias. */
    private List<Map<String, Object>> candidatos(List<Map<String, Object>> filas) {
        List<Map<String, Object>> salida = new ArrayList<>();
        for (Map<String, Object> f : filas) {
            FuentePersonas.Persona p;
            try {
                p = fuente.persona((String) f.get("persona_ref_id"));
            } catch (FuentePersonas.Falla e) {
                LOG.atWarn().addKeyValue("fuente", "personas").addKeyValue("tipo", e.nombre()).log("fuente_falla");
                throw new ErrorApi(503, "FUENTE_NO_DISPONIBLE", MENSAJE_FUENTE);
            } catch (FuentePersonas.FueraDeContrato e) {
                LOG.atWarn().addKeyValue("fuente", "personas").addKeyValue("detalle", e.getMessage())
                        .log("fuente_respuesta_invalida");
                throw new ErrorApi(502, "FUENTE_RESPUESTA_INVALIDA", MENSAJE_FUENTE);
            }
            Map<String, Object> cand = new LinkedHashMap<>();
            cand.put("orden", f.get("orden"));
            cand.put("codigo_requisitoria", p.codigoRequisitoria());
            cand.put("nombre", p.nombre());
            salida.add(cand);
        }
        return salida;
    }

    // --- §1.2 POST: registrar el aviso simulado ---------------------------------------------------

    /** Cuerpo: exactamente {@code {"ubicacion_disponible": true|false}}; cualquier otra cosa, 422. */
    static boolean ubicacionDisponible(Map<String, Object> cuerpo) {
        if (!cuerpo.keySet().equals(Set.of("ubicacion_disponible"))
                || !(cuerpo.get("ubicacion_disponible") instanceof Boolean b)) {
            throw ErrorApi.solicitudInvalida();
        }
        return b;
    }

    @PostMapping("/v1/consultas/{id}/aviso-105")
    public ResponseEntity<Object> registrar(HttpServletRequest request) {
        // Mismo orden que las demas rutas con cuerpo JSON (POST /v1/consultas/placa, como FastAPI): el JSON
        // roto da 422 antes de la sesion; despues rol (401/403), forma del cuerpo (422) y el {id} (404).
        CuerpoJson.Cuerpo leido = CuerpoJson.leer(request);
        UsuarioSesion agente = acceso.requiereRol(request, "agente");
        boolean ubicacion = ubicacionDisponible(leido.objeto());
        String id = idDe(request);
        OffsetDateTime registradoEn;
        String consultaId;
        try {
            Map.Entry<String, OffsetDateTime> hecho = transacciones.execute(tx -> {
                if (jdbc.sql(BLOQUEAR).param("id", id).param("agente_id", agente.id())
                        .query((rs, n) -> rs.getString(1)).optional().isEmpty()) {
                    throw noEncontrada();
                }
                Consulta c = consulta(id, agente.id()).orElseThrow(AvisoControlador::noEncontrada);
                if (avisoRegistrado(c.id()).isPresent()) {
                    throw new ErrorApi(409, "AVISO_YA_REGISTRADO",
                            "Esta consulta ya tiene un aviso simulado registrado");
                }
                if (!c.habilitada()) {
                    throw new ErrorApi(409, "AVISO_NO_HABILITADO", "Esta consulta no permite el aviso simulado");
                }
                Map<String, Object> parametros = new LinkedHashMap<>();
                parametros.put("ubicacion_disponible", ubicacion);
                parametros.put("tipo", c.tipo());
                bitacora.evento(request, EVENTO).usuario(agente.id(), agente.rol()).consulta(c.id())
                        .parametros(parametros).registrar();
                OffsetDateTime en = avisoRegistrado(c.id()).orElseThrow(IllegalStateException::new);
                return Map.entry(c.id(), en);
            });
            consultaId = hecho.getKey();
            registradoEn = hecho.getValue();
        } catch (ErrorApi e) {
            throw e;
        } catch (RuntimeException e) { // sin bitacora no hay aviso (E8; ADR-0005 §2)
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("aviso_no_registrado");
            throw ErrorApi.servicioNoDisponible();
        }
        Map<String, Object> cuerpo = new LinkedHashMap<>();
        cuerpo.put("consulta_id", consultaId);
        cuerpo.put("registrado_en", Py.isoSegundosZ(registradoEn));
        return ResponseEntity.status(201).contentType(MediaType.APPLICATION_JSON).body(cuerpo);
    }
}
