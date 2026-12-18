package pe.prototipo.movilbuscador.api.bitacora;

import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Iterator;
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
import org.springframework.web.bind.annotation.RestController;

import pe.prototipo.movilbuscador.api.bd.Bitacora;
import pe.prototipo.movilbuscador.api.seguridad.Acceso;
import pe.prototipo.movilbuscador.api.seguridad.UsuarioSesion;
import pe.prototipo.movilbuscador.api.util.Base64Python;
import pe.prototipo.movilbuscador.api.util.FechaIso;
import pe.prototipo.movilbuscador.api.util.FechaPydantic;
import pe.prototipo.movilbuscador.api.util.JsonPython;
import pe.prototipo.movilbuscador.api.util.Py;
import pe.prototipo.movilbuscador.api.web.ErrorApi;
import pe.prototipo.movilbuscador.api.web.ParametrosConsulta;

/**
 * GET /v1/bitacora: consulta de la bitacora por el supervisor ({@code app/consulta_bitacora.py};
 * CONTRATO-HU-07 §4, ADR-0005 §3).
 *
 * <ul>
 *   <li>Filtros por usuario, rango de fechas (desde &lt;= ocurrido_en &lt; hasta), tipo y resultado,
 *       combinados con Y.</li>
 *   <li>Orden: ocurrido_en y luego id, descendentes. Paginacion por cursor (keyset).</li>
 *   <li>Cada consulta exitosa deja CONSULTA_BITACORA con los filtros usados, en la misma transaccion,
 *       despues de leer (no aparece en su propia respuesta).</li>
 *   <li>No hay rutas para modificar ni borrar: cualquier otro metodo sobre /v1/bitacora* da 405.</li>
 *   <li>{@code score} va siempre en null (CONTRATO-HU-07 v6).</li>
 * </ul>
 */
@RestController
public class BitacoraControlador {

    private static final Logger LOG = LoggerFactory.getLogger("api.consulta_bitacora");

    static final int LIMITE_POR_DEFECTO = 50;
    static final int LIMITE_MAXIMO = 100;

    static final Set<String> TIPOS = Set.of("LOGIN_OK", "LOGIN_FALLIDO", "CUENTA_BLOQUEADA", "LOGOUT",
            "SESION_VENCIDA", "ACCESO_DENEGADO", "CONSULTA_PLACA", "CONSULTA_ROSTRO", "CAPTURA_RECHAZADA",
            "DECISION_REVISION", "REVISION_VENCIDA", "CAPTURA_ELIMINADA", "ERROR_FUENTE", "CONSULTA_BITACORA",
            "CAPTURA_VISTA", "AVISO_105_SIMULADO", "REFERENCIA_VISTA");

    private static final String SELECT = """
            SELECT b.id, b.ocurrido_en, p.usuario, b.rol, b.tipo_evento, b.motivo, b.parametros::text AS parametros,
                   b.resultado, b.captura_id, b.consulta_id, b.codigo_error, b.es_sintetico
            FROM bitacora b LEFT JOIN usuario_perfil p ON p.id = b.usuario_id
            WHERE %s
            ORDER BY b.ocurrido_en DESC, b.id DESC
            LIMIT :limite""";

    private final JdbcClient jdbc;
    private final TransactionTemplate transacciones;
    private final Bitacora bitacora;
    private final Acceso acceso;

    public BitacoraControlador(JdbcClient jdbc, TransactionTemplate transacciones, Bitacora bitacora, Acceso acceso) {
        this.jdbc = jdbc;
        this.transacciones = transacciones;
        this.bitacora = bitacora;
        this.acceso = acceso;
    }

    /** Una fila leida, con lo necesario para el cursor. */
    private record Fila(String id, OffsetDateTime ocurridoEn, Map<String, Object> registro) {
    }

    @GetMapping("/v1/bitacora")
    public ResponseEntity<Object> consultar(HttpServletRequest request) {
        UsuarioSesion supervisor = acceso.requiereRol(request, "supervisor");

        // Parametros de la query: se validan todos y cualquier error da 422 (como FastAPI).
        ParametrosConsulta q = ParametrosConsulta.de(request);
        Optional<String> usuario = q.valor("usuario");
        Optional<String> desdeTexto = q.valor("desde");
        Optional<String> hastaTexto = q.valor("hasta");
        Optional<String> tipo = q.valor("tipo");
        Optional<String> resultado = q.valor("resultado");
        Optional<String> limiteTexto = q.valor("limite");
        Optional<String> cursor = q.valor("cursor");
        boolean invalida = false;
        Optional<OffsetDateTime> desde = Optional.empty();
        Optional<OffsetDateTime> hasta = Optional.empty();
        // El desborde al pasar a UTC (500 en Python) ocurre despues de validar todo: se guarda aparte.
        RuntimeException desborde = null;
        try {
            if (desdeTexto.isPresent()) {
                desde = FechaPydantic.utc(desdeTexto.get());
                invalida |= desde.isEmpty();
            }
        } catch (FechaPydantic.Desborde e) {
            desborde = e;
        }
        try {
            if (hastaTexto.isPresent()) {
                hasta = FechaPydantic.utc(hastaTexto.get());
                invalida |= hasta.isEmpty();
            }
        } catch (FechaPydantic.Desborde e) {
            desborde = desborde != null ? desborde : e;
        }
        if (tipo.isPresent() && !TIPOS.contains(tipo.get())) {
            invalida = true;
        }
        int limite = LIMITE_POR_DEFECTO;
        if (limiteTexto.isPresent()) {
            Optional<BigInteger> l = Py.enteroPydantic(limiteTexto.get());
            if (l.isEmpty() || l.get().compareTo(BigInteger.ONE) < 0
                    || l.get().compareTo(BigInteger.valueOf(LIMITE_MAXIMO)) > 0) {
                invalida = true;
            } else {
                limite = l.get().intValue();
            }
        }
        if (invalida) {
            throw ErrorApi.solicitudInvalida();
        }
        if (desborde != null) {
            throw desborde;
        }

        List<String> condiciones = new ArrayList<>(List.of("true"));
        Map<String, Object> valores = new LinkedHashMap<>();
        valores.put("limite", limite + 1);
        Map<String, Object> filtros = new LinkedHashMap<>();
        if (usuario.isPresent()) {
            condiciones.add("p.usuario = :usuario");
            valores.put("usuario", usuario.get());
            filtros.put("usuario", usuario.get());
        }
        if (desde.isPresent()) {
            condiciones.add("b.ocurrido_en >= :desde");
            valores.put("desde", desde.get());
            filtros.put("desde", Py.isoZ(desde.get()));
        }
        if (hasta.isPresent()) {
            condiciones.add("b.ocurrido_en < :hasta");
            valores.put("hasta", hasta.get());
            filtros.put("hasta", Py.isoZ(hasta.get()));
        }
        if (tipo.isPresent()) {
            condiciones.add("b.tipo_evento = :tipo");
            valores.put("tipo", tipo.get());
            filtros.put("tipo", tipo.get());
        }
        if (resultado.isPresent()) {
            condiciones.add("b.resultado = :resultado");
            valores.put("resultado", resultado.get());
            filtros.put("resultado", resultado.get());
        }
        if (cursor.isPresent()) {
            Object[] c = decodificarCursor(cursor.get());
            valores.put("cursor_fecha", c[0]);
            valores.put("cursor_id", c[1]);
            condiciones.add("(b.ocurrido_en, b.id) < (:cursor_fecha, CAST(:cursor_id AS uuid))");
        }
        filtros.put("limite", limite);
        if (cursor.isPresent()) {
            filtros.put("pagina_siguiente", true);
        }

        String sql = SELECT.formatted(String.join(" AND ", condiciones));
        List<Fila> filas;
        try {
            filas = transacciones.execute(estado -> {
                List<Fila> leidas = jdbc.sql(sql).params(valores).query((rs, n) -> {
                    OffsetDateTime ocurrido = rs.getObject("ocurrido_en", OffsetDateTime.class);
                    String id = rs.getObject("id").toString();
                    Map<String, Object> r = new LinkedHashMap<>();
                    r.put("id", id);
                    r.put("ocurrido_en", Py.isoZ(ocurrido));
                    r.put("usuario", rs.getString("usuario"));
                    r.put("rol", rs.getString("rol"));
                    r.put("tipo_evento", rs.getString("tipo_evento"));
                    r.put("motivo", rs.getString("motivo"));
                    r.put("parametros", parametros(rs.getString("parametros")));
                    r.put("resultado", rs.getString("resultado"));
                    r.put("score", null);
                    Object captura = rs.getObject("captura_id");
                    Object consulta = rs.getObject("consulta_id");
                    r.put("captura_id", captura != null ? captura.toString() : null);
                    r.put("consulta_id", consulta != null ? consulta.toString() : null);
                    r.put("codigo_error", rs.getString("codigo_error"));
                    r.put("es_sintetico", rs.getBoolean("es_sintetico"));
                    return new Fila(id, ocurrido, r);
                }).list();
                bitacora.evento(request, "CONSULTA_BITACORA").usuario(supervisor.id(), supervisor.rol())
                        .parametros(filtros).registrar();
                return leidas;
            });
        } catch (RuntimeException e) { // sin registro no hay resultado (ADR-0005 §2)
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("bitacora_no_consultada");
            throw ErrorApi.servicioNoDisponible();
        }

        List<Fila> pagina = filas.subList(0, Math.min(limite, filas.size()));
        String siguiente = filas.size() > limite && !pagina.isEmpty()
                ? codificarCursor(pagina.get(pagina.size() - 1)) : null;
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("registros", pagina.stream().map(Fila::registro).toList());
        r.put("siguiente_cursor", siguiente);
        return ResponseEntity.ok().contentType(MediaType.APPLICATION_JSON).body(r);
    }

    /**
     * Solo existe para que PUT, PATCH, DELETE o POST sobre /v1/bitacora/&lt;id&gt; respondan 405 y no
     * 404 (V20). No hay lectura individual: GET responde 404, sin pedir sesion.
     */
    @GetMapping("/v1/bitacora/{registro}")
    public ResponseEntity<Object> registroInexistente() {
        throw new ErrorApi(404, "NO_ENCONTRADO", "El recurso solicitado no existe.");
    }

    /** jsonb leido como texto y convertido como json.loads (el orden de las claves es el de jsonb). */
    private static Object parametros(String texto) {
        if (texto == null) {
            return null;
        }
        try {
            return JsonPython.leer(texto);
        } catch (JsonPython.ErrorSintaxis e) {
            throw new IllegalStateException("parametros ilegibles", e);
        }
    }

    /** {@code _codificar_cursor}: base64 url de {@code json.dumps([iso, id])}, sin relleno. */
    static String codificarCursor(Fila f) {
        String json = "[\"" + Py.isoZ(f.ocurridoEn()) + "\", \"" + f.id() + "\"]";
        return Base64.getUrlEncoder().withoutPadding().encodeToString(json.getBytes(StandardCharsets.UTF_8));
    }

    /**
     * {@code _decodificar_cursor}: lo que Python responde con 422 (binascii.Error, ValueError,
     * TypeError, UnicodeDecodeError) da 422; lo que no atrapa (un id que no es texto ni null, o una
     * fecha que se desborda al pasar a UTC) da 500.
     */
    static Object[] decodificarCursor(String cursor) {
        int largo = cursor.codePointCount(0, cursor.length());
        String relleno = "=".repeat(Math.floorMod(-largo, 4));
        byte[] crudo = Base64Python.urlsafe(cursor + relleno).orElseThrow(ErrorApi::solicitudInvalida);
        Object valor;
        try {
            valor = JsonPython.leer(crudo);
        } catch (JsonPython.ErrorSintaxis | JsonPython.ErrorCodificacion e) {
            throw ErrorApi.solicitudInvalida();
        }
        Object[] par = desempacar(valor);
        if (!(par[0] instanceof String fecha)) {
            throw ErrorApi.solicitudInvalida(); // TypeError de fromisoformat
        }
        OffsetDateTime cuando = FechaIso.utc(fecha).orElseThrow(ErrorApi::solicitudInvalida);
        Object id = par[1];
        if (id == JsonPython.NULO) {
            throw ErrorApi.solicitudInvalida(); // uuid.UUID(None): TypeError
        }
        if (!(id instanceof String texto)) {
            throw new IllegalStateException("cursor con id que no es texto"); // AttributeError en Python
        }
        String uuid = Py.uuid(texto).orElseThrow(ErrorApi::solicitudInvalida);
        return new Object[] {cuando, uuid};
    }

    /** {@code fecha, registro_id = valor}: lista o texto de 2 elementos, u objeto de 2 claves. */
    private static Object[] desempacar(Object valor) {
        List<Object> elementos = new ArrayList<>();
        if (valor instanceof List<?> l) {
            elementos.addAll(l);
        } else if (valor instanceof String s) {
            s.codePoints().forEach(cp -> elementos.add(new String(Character.toChars(cp))));
        } else if (valor instanceof Map<?, ?> m) {
            for (Iterator<?> it = m.keySet().iterator(); it.hasNext();) {
                elementos.add(it.next());
            }
        } else {
            throw ErrorApi.solicitudInvalida(); // TypeError: no se puede desempacar
        }
        if (elementos.size() != 2) {
            throw ErrorApi.solicitudInvalida(); // ValueError
        }
        return elementos.toArray();
    }
}
