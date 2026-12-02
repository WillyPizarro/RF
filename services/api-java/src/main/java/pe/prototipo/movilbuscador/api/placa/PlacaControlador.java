package pe.prototipo.movilbuscador.api.placa;

import java.time.OffsetDateTime;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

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
import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.seguridad.Acceso;
import pe.prototipo.movilbuscador.api.seguridad.UsuarioSesion;
import pe.prototipo.movilbuscador.api.util.JsonPython;
import pe.prototipo.movilbuscador.api.util.Py;
import pe.prototipo.movilbuscador.api.web.CuerpoJson;
import pe.prototipo.movilbuscador.api.web.ErrorApi;

/**
 * GET /v1/motivos y POST /v1/consultas/placa ({@code app/placas.py}; CONTRATO-HU-03 v3, ADR-0005,
 * ADR-0011, ADR-0014).
 *
 * <p>Orden de validacion: motivo, formato, fuente. Los rechazos 422 no consultan la fuente ni dejan
 * evento. La consulta y su evento se guardan en una sola transaccion: sin registro no hay resultado
 * (fail-closed, ADR-0005 §2).
 */
@RestController
public class PlacaControlador {

    private static final Logger LOG = LoggerFactory.getLogger("api.placas");

    static final String MOTIVO_OTRO = "otro";
    static final int MOTIVO_OTRO_MINIMO = 10;
    static final String MENSAJE_FUENTE = "No se pudo completar la consulta; intente nuevamente";

    private static final String MOTIVOS_ACTIVOS = """
            SELECT codigo, descripcion FROM motivo_catalogo WHERE activo
            ORDER BY codigo = 'otro', orden, codigo""";

    private static final String INSERTAR_CONSULTA = """
            INSERT INTO consulta (tipo, agente_id, motivo_codigo, motivo_texto, placa, resultado, estado)
            VALUES ('placa', CAST(:agente_id AS uuid), :motivo_codigo, :motivo_texto, :placa, :resultado, :estado)
            RETURNING id, creada_en""";

    private final Config config;
    private final JdbcClient jdbc;
    private final TransactionTemplate transacciones;
    private final Bitacora bitacora;
    private final Acceso acceso;
    private final FuentePlacas fuente;

    public PlacaControlador(Config config, JdbcClient jdbc, TransactionTemplate transacciones, Bitacora bitacora,
            Acceso acceso, FuentePlacas fuente) {
        this.config = config;
        this.jdbc = jdbc;
        this.transacciones = transacciones;
        this.bitacora = bitacora;
        this.acceso = acceso;
        this.fuente = fuente;
    }

    private List<Map<String, Object>> motivosActivos() {
        return jdbc.sql(MOTIVOS_ACTIVOS).query((rs, n) -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("codigo", rs.getString("codigo"));
            m.put("descripcion", rs.getString("descripcion"));
            return m;
        }).list();
    }

    @GetMapping("/v1/motivos")
    public ResponseEntity<Object> listarMotivos(HttpServletRequest request) {
        acceso.requiereRol(request, "agente");
        List<Map<String, Object>> motivos;
        try {
            motivos = motivosActivos();
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("motivos_no_leidos");
            throw ErrorApi.servicioNoDisponible();
        }
        Map<String, Object> formato = new LinkedHashMap<>();
        formato.put("regex", config.placaFormatoRegex());
        formato.put("descripcion", config.placaFormatoDescripcion());
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("motivos", motivos);
        r.put("formato_placa", formato);
        return ok(r);
    }

    private static ErrorApi motivoRequerido(String mensaje) {
        return new ErrorApi(422, "MOTIVO_REQUERIDO", mensaje);
    }

    /** Columna {@code motivo} de la bitacora: el codigo y, si es "Otro", su texto (CONTRATO-HU-07 §2). */
    public static String textoMotivo(String codigo, String texto) {
        return codigo.equals(MOTIVO_OTRO) && texto != null && !texto.isEmpty() ? codigo + ": " + texto : codigo;
    }

    /** {@code _validar_motivo}: devuelve {codigo, texto o null}. */
    public String[] validarMotivo(String codigoRecibido, String textoRecibido) {
        String codigo = Py.strip(codigoRecibido == null ? "" : codigoRecibido);
        if (codigo.isEmpty()) {
            throw motivoRequerido("Indique el motivo de la consulta");
        }
        Set<String> activos;
        try {
            activos = motivosActivos().stream().map(m -> (String) m.get("codigo")).collect(Collectors.toSet());
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("motivos_no_leidos");
            throw ErrorApi.servicioNoDisponible();
        }
        if (!activos.contains(codigo)) {
            throw motivoRequerido("Indique el motivo de la consulta");
        }
        if (codigo.equals(MOTIVO_OTRO)) {
            String texto = Py.strip(textoRecibido == null ? "" : textoRecibido);
            if (Py.len(texto) < MOTIVO_OTRO_MINIMO) {
                throw motivoRequerido("Describa el motivo (mínimo 10 caracteres)");
            }
            return new String[] {codigo, texto};
        }
        return new String[] {codigo, null};
    }

    private void validarFormato(String placa) {
        Pattern regex = Pattern.compile(config.placaFormatoRegex(), Pattern.UNICODE_CHARACTER_CLASS);
        if (!regex.matcher(placa).matches()) {
            throw new ErrorApi(422, "PLACA_FORMATO_INVALIDO",
                    "El formato de placa no es válido. Formato esperado: " + config.placaFormatoDescripcion());
        }
    }

    /** {@code SolicitudConsultaPlaca} estricta: placa texto; motivo_codigo y motivo_texto texto o null. */
    private static String textoOpcional(Map<String, Object> cuerpo, String campo) {
        Object v = cuerpo.get(campo);
        if (v == null || v == JsonPython.NULO) {
            return null;
        }
        if (v instanceof String s) {
            return s;
        }
        throw ErrorApi.solicitudInvalida();
    }

    @PostMapping("/v1/consultas/placa")
    public ResponseEntity<Object> consultarPlaca(HttpServletRequest request) {
        CuerpoJson.Cuerpo leido = CuerpoJson.leer(request);
        UsuarioSesion usuario = acceso.requiereRol(request, "agente");
        Map<String, Object> cuerpo = leido.objeto();
        if (!(cuerpo.get("placa") instanceof String placaRecibida)) {
            throw ErrorApi.solicitudInvalida();
        }
        String codigoRecibido = textoOpcional(cuerpo, "motivo_codigo");
        String textoRecibido = textoOpcional(cuerpo, "motivo_texto");

        String placa = Py.upper(Py.strip(placaRecibida));
        String[] motivoValidado = validarMotivo(codigoRecibido, textoRecibido);
        String motivoCodigo = motivoValidado[0];
        String motivoTexto = motivoValidado[1];
        validarFormato(placa);

        ErrorApi error = null;
        String resultado;
        try {
            resultado = fuente.consultar(placa);
        } catch (FuentePlacas.FuenteNoDisponible e) {
            error = new ErrorApi(503, "FUENTE_NO_DISPONIBLE", MENSAJE_FUENTE);
            resultado = "error";
        } catch (FuentePlacas.FuenteRespuestaInvalida e) {
            error = new ErrorApi(502, "FUENTE_RESPUESTA_INVALIDA", MENSAJE_FUENTE);
            resultado = "error";
        }

        String motivo = textoMotivo(motivoCodigo, motivoTexto);
        final ErrorApi falla = error;
        final String res = resultado;
        Object[] fila;
        try {
            fila = transacciones.execute(estado -> {
                Py.comoAsyncpg(motivoTexto); // asyncpg no escribe un surrogado suelto: 503 como en Python
                Map<String, Object> valores = new LinkedHashMap<>();
                valores.put("agente_id", usuario.id());
                valores.put("motivo_codigo", motivoCodigo);
                valores.put("motivo_texto", motivoTexto);
                valores.put("placa", placa);
                valores.put("resultado", res);
                valores.put("estado", falla != null ? "error" : "completada");
                Object[] f = jdbc.sql(INSERTAR_CONSULTA).params(valores)
                        .query((rs, n) -> new Object[] {rs.getObject("id").toString(),
                                rs.getObject("creada_en", OffsetDateTime.class)})
                        .single();
                Map<String, Object> parametros = new LinkedHashMap<>();
                parametros.put("placa", placa);
                if (falla != null) {
                    parametros.put("fuente", "placas");
                    bitacora.evento(request, "ERROR_FUENTE").usuario(usuario.id(), usuario.rol()).motivo(motivo)
                            .parametros(parametros).resultado("error").codigoError(falla.codigo())
                            .consulta(f[0]).registrar();
                } else {
                    bitacora.evento(request, "CONSULTA_PLACA").usuario(usuario.id(), usuario.rol()).motivo(motivo)
                            .parametros(parametros).resultado(res).consulta(f[0]).registrar();
                }
                return f;
            });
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
        r.put("placa", placa);
        r.put("resultado", resultado);
        r.put("motivo", motivoRespuesta);
        r.put("consultado_en", Py.isoSegundosZ((OffsetDateTime) fila[1]));
        return ok(r);
    }

    private static ResponseEntity<Object> ok(Object cuerpo) {
        return ResponseEntity.ok().contentType(MediaType.APPLICATION_JSON).body(cuerpo);
    }
}
