package pe.prototipo.movilbuscador.api.rostro;

import java.io.IOException;
import java.io.InputStream;
import java.math.BigInteger;
import java.time.OffsetDateTime;
import java.util.LinkedHashMap;
import java.util.Map;

import jakarta.servlet.http.HttpServletRequest;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;

import pe.prototipo.movilbuscador.api.bd.Bitacora;
import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.placa.PlacaControlador;
import pe.prototipo.movilbuscador.api.seguridad.Acceso;
import pe.prototipo.movilbuscador.api.seguridad.UsuarioSesion;
import pe.prototipo.movilbuscador.api.util.Py;
import pe.prototipo.movilbuscador.api.web.ErrorApi;
import pe.prototipo.movilbuscador.api.web.FiltroTraza;

/**
 * POST /v1/consultas/rostro ({@code app/rostro.py}; CONTRATO-HU-05 v1.2, CONTRATO-API-JAVA §3.2 a §3.4;
 * ADR-0004, ADR-0008, ADR-0014, ADR-0019).
 *
 * <p>Orden: sesion y rol (401, 403), cuerpo (413 si pasa 4 × CAPTURA_MAX_BYTES), motivo (422
 * MOTIVO_REQUERIDO), captura (422 SOLICITUD_INVALIDA o 413 CAPTURA_DEMASIADO_GRANDE), motor (calidad y
 * comparacion, sin reintento) y, en una sola transaccion, consulta + candidatos + revision + captura
 * cifrada + bitacora (fail-closed, ADR-0005).
 *
 * <ul>
 *   <li>El agente nunca recibe el score ni datos del candidato: el score va solo a la bitacora y a la
 *       tabla {@code candidato}.</li>
 *   <li>Un error del motor nunca se convierte en un resultado (regla 7).</li>
 *   <li>El recorte vive solo en memoria; se guarda (cifrado) solo si hay candidato (R6).</li>
 * </ul>
 */
@RestController
public class RostroControlador {

    private static final Logger LOG = LoggerFactory.getLogger("api.rostro");

    static final String MENSAJE_MOTOR = "No se pudo completar la verificación; intente nuevamente";
    static final Map<String, String> MENSAJES_RECHAZO = Map.of(
            "sin_rostro", "No se detectó un rostro",
            "varios_rostros", "Hay más de una persona en la foto",
            "borrosa", "Imagen borrosa",
            "exposicion", "Más luz");
    // Tope para leer el cuerpo: el recorte (1 MB) mas el multipart, con holgura. NGINX corta en 2 MB.
    private static final int FACTOR_CUERPO = 4;

    private static final String INSERTAR_CONSULTA = """
            INSERT INTO consulta (tipo, agente_id, motivo_codigo, motivo_texto, resultado, estado,
                                  version_modelo, version_umbral)
            VALUES ('rostro', CAST(:agente_id AS uuid), :motivo_codigo, :motivo_texto, :resultado, :estado,
                    :version_modelo, :version_umbral)
            RETURNING id, creada_en""";
    private static final String INSERTAR_CANDIDATO = """
            INSERT INTO candidato (consulta_id, persona_ref_id, score, orden)
            VALUES (CAST(:consulta_id AS uuid), :persona, :score, :orden)""";
    private static final String INSERTAR_REVISION = """
            INSERT INTO revision (consulta_id, estado, vence_en, creada_en)
            VALUES (CAST(:consulta_id AS uuid), 'pendiente', :vence_en, :creada_en)""";
    private static final String INSERTAR_CAPTURA = """
            INSERT INTO captura_pendiente (consulta_id, imagen_cifrada, nonce, expira_en)
            VALUES (CAST(:consulta_id AS uuid), :imagen_cifrada, :nonce, :expira_en)
            RETURNING id""";

    private final Config config;
    private final JdbcClient jdbc;
    private final TransactionTemplate transacciones;
    private final Bitacora bitacora;
    private final Acceso acceso;
    private final PlacaControlador motivos;
    private final ClienteMotor motor;
    private final Captura captura;

    public RostroControlador(Config config, JdbcClient jdbc, TransactionTemplate transacciones, Bitacora bitacora,
            Acceso acceso, PlacaControlador motivos, ClienteMotor motor, Captura captura) {
        this.config = config;
        this.jdbc = jdbc;
        this.transacciones = transacciones;
        this.bitacora = bitacora;
        this.acceso = acceso;
        this.motivos = motivos;
        this.motor = motor;
        this.captura = captura;
    }

    private static ErrorApi demasiadoGrande() {
        return new ErrorApi(413, "CAPTURA_DEMASIADO_GRANDE", "La captura es demasiado grande");
    }

    /** {@code _leer_cuerpo}: corta por Content-Length o mientras lee, sin leer el resto (R1). */
    private static byte[] leerCuerpo(HttpServletRequest request, long tope) {
        String largo = request.getHeader("content-length");
        if (largo != null && !largo.isEmpty() && largo.chars().allMatch(c -> c >= '0' && c <= '9')
                && new BigInteger(largo).compareTo(BigInteger.valueOf(tope)) > 0) {
            throw demasiadoGrande();
        }
        try (InputStream in = request.getInputStream()) {
            byte[] datos = in.readNBytes((int) Math.min(Integer.MAX_VALUE - 8, tope + 1));
            if (datos.length > tope) {
                throw demasiadoGrande();
            }
            return datos;
        } catch (IOException e) {
            throw new IllegalStateException("cuerpo ilegible", e);
        }
    }

    /** {@code bytes.decode("utf-8", "replace")}, o null si la parte no vino. */
    private static String texto(byte[] valor) {
        return valor == null ? null : Py.utf8Reemplazo(valor);
    }

    private static boolean esJpeg(byte[] b) {
        return b.length >= 3 && (b[0] & 0xFF) == 0xFF && (b[1] & 0xFF) == 0xD8 && (b[2] & 0xFF) == 0xFF;
    }

    @PostMapping("/v1/consultas/rostro")
    public ResponseEntity<Object> consultarRostro(HttpServletRequest request) {
        UsuarioSesion usuario = acceso.requiereRol(request, "agente");
        byte[] cuerpo = leerCuerpo(request, config.capturaMaxBytes() * FACTOR_CUERPO);
        String tipo = request.getHeader("content-type");
        Map<String, byte[]> partes = Multipart.partes(tipo == null ? "" : tipo, cuerpo);

        String[] motivoValidado = motivos.validarMotivo(texto(partes.get("motivo_codigo")),
                texto(partes.get("motivo_texto")));
        String motivoCodigo = motivoValidado[0];
        String motivoTexto = motivoValidado[1];
        byte[] recorte = partes.getOrDefault("captura", new byte[0]);
        if (recorte.length == 0) {
            throw ErrorApi.solicitudInvalida();
        }
        if (recorte.length > config.capturaMaxBytes()) {
            throw demasiadoGrande();
        }
        if (!esJpeg(recorte)) { // se mira el contenido, no el nombre (R5)
            throw ErrorApi.solicitudInvalida();
        }

        String idTraza = FiltroTraza.idTraza(request);
        ClienteMotor.Comparacion comparacion = null;
        ClienteMotor.Rechazada rechazo = null;
        ErrorApi error = null;
        try {
            comparacion = motor.verificar(recorte, idTraza);
        } catch (ClienteMotor.Rechazada e) {
            rechazo = e;
        } catch (ClienteMotor.CapturaNoValida e) {
            throw ErrorApi.solicitudInvalida();
        } catch (ClienteMotor.MotorNoDisponible e) {
            error = new ErrorApi(503, "MOTOR_NO_DISPONIBLE", MENSAJE_MOTOR);
        } catch (ClienteMotor.MotorRespuestaInvalida e) {
            LOG.atWarn().addKeyValue("detalle", e.getMessage()).log("motor_respuesta_invalida");
            error = new ErrorApi(502, "MOTOR_RESPUESTA_INVALIDA", MENSAJE_MOTOR);
        }

        String resultado;
        String estado;
        if (error != null) {
            resultado = "error";
            estado = "error";
        } else if (rechazo != null) {
            resultado = "captura_rechazada";
            estado = "completada";
        } else {
            resultado = comparacion.banda();
            estado = resultado.equals("candidato") ? "pendiente_revision" : "completada";
        }

        String motivo = PlacaControlador.textoMotivo(motivoCodigo, motivoTexto);
        final ErrorApi falla = error;
        final ClienteMotor.Rechazada rechazada = rechazo;
        final ClienteMotor.Comparacion comp = comparacion;
        Object[] fila;
        try {
            fila = transacciones.execute(tx -> {
                Map<String, Object> valores = new LinkedHashMap<>();
                valores.put("agente_id", usuario.id());
                valores.put("motivo_codigo", motivoCodigo);
                valores.put("motivo_texto", motivoTexto);
                valores.put("resultado", resultado);
                valores.put("estado", estado);
                valores.put("version_modelo", comp != null ? comp.versionModelo()
                        : (rechazada != null ? rechazada.versionModelo() : null));
                valores.put("version_umbral", comp != null ? comp.versionUmbral() : null);
                Object[] f = jdbc.sql(INSERTAR_CONSULTA).params(valores)
                        .query((rs, n) -> new Object[] {rs.getObject("id").toString(),
                                rs.getObject("creada_en", OffsetDateTime.class)})
                        .single();
                String consultaId = (String) f[0];
                if (falla != null) {
                    bitacora.evento(request, "ERROR_FUENTE").usuario(usuario.id(), usuario.rol()).motivo(motivo)
                            .parametros(Map.of("fuente", "motor")).resultado("error").codigoError(falla.codigo())
                            .consulta(consultaId).registrar();
                } else if (rechazada != null) {
                    bitacora.evento(request, "CAPTURA_RECHAZADA").usuario(usuario.id(), usuario.rol())
                            .motivo(motivo).parametros(Map.of("rechazo", rechazada.codigo()))
                            .resultado("captura_rechazada").versiones(rechazada.versionModelo(), null)
                            .consulta(consultaId).registrar();
                } else {
                    String capturaId = null;
                    if (resultado.equals("candidato")) {
                        int orden = 1;
                        for (ClienteMotor.Candidato c : comp.candidatos()) {
                            Map<String, Object> cand = new LinkedHashMap<>();
                            cand.put("consulta_id", consultaId);
                            cand.put("persona", c.personaId());
                            cand.put("score", c.score());
                            cand.put("orden", orden++);
                            jdbc.sql(INSERTAR_CANDIDATO).params(cand).update();
                        }
                        OffsetDateTime creada = (OffsetDateTime) f[1];
                        OffsetDateTime venceEn = creada.plusSeconds(config.capturaRetencionS());
                        jdbc.sql(INSERTAR_REVISION).param("consulta_id", consultaId).param("vence_en", venceEn)
                                .param("creada_en", creada).update();
                        Captura.Cifrada cifrada = captura.cifrar(recorte, consultaId);
                        capturaId = jdbc.sql(INSERTAR_CAPTURA).param("consulta_id", consultaId)
                                .param("imagen_cifrada", cifrada.imagen()).param("nonce", cifrada.nonce())
                                .param("expira_en", venceEn)
                                .query((rs, n) -> rs.getObject("id").toString()).single();
                    }
                    bitacora.evento(request, "CONSULTA_ROSTRO").usuario(usuario.id(), usuario.rol()).motivo(motivo)
                            .parametros(Map.of("version_galeria", comp.versionGaleria())).resultado(resultado)
                            .score(comp.scoreMax()).versiones(comp.versionModelo(), comp.versionUmbral())
                            .captura(capturaId).consulta(consultaId).registrar();
                }
                return f;
            });
        } catch (Captura.LlaveNoDisponible e) {
            LOG.atWarn().log("captura_llave_no_disponible");
            throw ErrorApi.servicioNoDisponible();
        } catch (RuntimeException e) { // sin registro no hay resultado (ADR-0005 §2)
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("consulta_no_registrada");
            throw ErrorApi.servicioNoDisponible();
        }

        if (falla != null) {
            throw falla;
        }
        Map<String, Object> motivoRespuesta = new LinkedHashMap<>();
        motivoRespuesta.put("codigo", motivoCodigo);
        motivoRespuesta.put("texto", motivoTexto);
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("consulta_id", fila[0]);
        r.put("resultado", resultado);
        r.put("estado", estado);
        r.put("motivo", motivoRespuesta);
        r.put("consultado_en", Py.isoSegundosZ((OffsetDateTime) fila[1]));
        if (rechazada != null) {
            Map<String, Object> rec = new LinkedHashMap<>();
            rec.put("codigo", rechazada.codigo());
            rec.put("mensaje", MENSAJES_RECHAZO.get(rechazada.codigo()));
            r.put("rechazo", rec);
        }
        return ResponseEntity.ok().contentType(MediaType.APPLICATION_JSON).body(r);
    }
}
