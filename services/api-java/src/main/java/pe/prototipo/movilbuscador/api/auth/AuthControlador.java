package pe.prototipo.movilbuscador.api.auth;

import java.time.OffsetDateTime;
import java.util.LinkedHashMap;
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
import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.seguridad.Acceso;
import pe.prototipo.movilbuscador.api.seguridad.Tokens;
import pe.prototipo.movilbuscador.api.seguridad.UsuarioSesion;
import pe.prototipo.movilbuscador.api.util.Py;
import pe.prototipo.movilbuscador.api.web.CuerpoJson;
import pe.prototipo.movilbuscador.api.web.ErrorApi;

/**
 * POST /v1/auth/login, /refresh y /logout, y GET /v1/me ({@code app/auth.py}, {@code app/perfil.py};
 * CONTRATO-HU-01 §1 a §3, CONTRATO-HU-02 §1, ADR-0003, ADR-0011).
 */
@RestController
public class AuthControlador {

    private static final Logger LOG = LoggerFactory.getLogger("api.auth");

    private final Config config;
    private final JdbcClient jdbc;
    private final TransactionTemplate transacciones;
    private final Bitacora bitacora;
    private final Acceso acceso;
    private final Tokens tokens;
    private final VerificadorCredenciales verificador;

    public AuthControlador(Config config, JdbcClient jdbc, TransactionTemplate transacciones, Bitacora bitacora,
            Acceso acceso, Tokens tokens, VerificadorCredenciales verificador) {
        this.config = config;
        this.jdbc = jdbc;
        this.transacciones = transacciones;
        this.bitacora = bitacora;
        this.acceso = acceso;
        this.tokens = tokens;
        this.verificador = verificador;
    }

    private static ErrorApi credencialesInvalidas() {
        return new ErrorApi(401, "CREDENCIALES_INVALIDAS", "Usuario o clave incorrectos");
    }

    private static ErrorApi bloqueada(OffsetDateTime hasta) {
        Map<String, Object> extra = new LinkedHashMap<>();
        extra.put("bloqueado_hasta", Py.isoSegundosZ(hasta));
        return new ErrorApi(423, "CUENTA_BLOQUEADA", "Cuenta bloqueada temporalmente", extra);
    }

    private record Resultado(UsuarioSesion usuario, String tokenRenovacion, ErrorApi error) {
    }

    @PostMapping("/v1/auth/login")
    public ResponseEntity<Object> login(HttpServletRequest request) {
        Map<String, Object> cuerpo = CuerpoJson.leer(request).objeto();
        Optional<String> usuarioTexto = CuerpoJson.textoNoVacio(cuerpo, "usuario");
        Optional<String> claveTexto = CuerpoJson.textoNoVacio(cuerpo, "clave");
        if (usuarioTexto.isEmpty() || claveTexto.isEmpty()) {
            throw ErrorApi.solicitudInvalida();
        }
        String usuario = usuarioTexto.get();
        String clave = claveTexto.get();
        String claveUsuario = SupabaseAuth.normalizarUsuario(usuario);
        Map<String, Object> parametros = new LinkedHashMap<>();
        parametros.put("usuario", usuario);

        Resultado resultado;
        try {
            resultado = transacciones.execute(estado -> intentarLogin(request, usuario, clave, claveUsuario, parametros));
        } catch (ErrorApi e) {
            throw e;
        } catch (RuntimeException e) { // sin registro no hay sesion (ADR-0005 §2)
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("login_no_completado");
            throw ErrorApi.servicioNoDisponible();
        }
        if (resultado.error() != null) {
            throw resultado.error();
        }
        return ok(respuestaSesion(resultado.usuario(), resultado.tokenRenovacion()));
    }

    private Resultado intentarLogin(HttpServletRequest request, String usuario, String clave, String claveUsuario,
            Map<String, Object> parametros) {
        jdbc.sql("INSERT INTO control_acceso (usuario) VALUES (:u) ON CONFLICT (usuario) DO NOTHING")
                .param("u", claveUsuario).update();
        Map<String, Object> control = jdbc.sql("""
                SELECT intentos_fallidos, bloqueado_hasta, bloqueado_hasta > now() AS bloqueado
                FROM control_acceso WHERE usuario = :u FOR UPDATE""")
                .param("u", claveUsuario)
                .query((rs, n) -> {
                    Map<String, Object> f = new LinkedHashMap<>();
                    f.put("intentos_fallidos", rs.getInt("intentos_fallidos"));
                    f.put("bloqueado_hasta", rs.getObject("bloqueado_hasta", OffsetDateTime.class));
                    f.put("bloqueado", rs.getObject("bloqueado"));
                    return f;
                }).single();
        Optional<Map<String, Object>> perfil = jdbc.sql(
                "SELECT id, usuario, nombre, rol, activo FROM usuario_perfil WHERE usuario = :u")
                .param("u", claveUsuario)
                .query((rs, n) -> {
                    Map<String, Object> f = new LinkedHashMap<>();
                    f.put("id", rs.getObject("id").toString());
                    f.put("usuario", rs.getString("usuario"));
                    f.put("nombre", rs.getString("nombre"));
                    f.put("rol", rs.getString("rol"));
                    f.put("activo", rs.getBoolean("activo"));
                    return f;
                }).optional();
        String usuarioId = perfil.map(p -> (String) p.get("id")).orElse(null);
        String rol = perfil.map(p -> (String) p.get("rol")).orElse(null);

        // Bloqueada: no se valida la clave y el bloqueo no se alarga (CONTRATO-HU-01 §2).
        if (Boolean.TRUE.equals(control.get("bloqueado"))) {
            bitacora.evento(request, "LOGIN_FALLIDO").usuario(usuarioId, rol).parametros(parametros)
                    .codigoError("CUENTA_BLOQUEADA").registrar();
            return new Resultado(null, null, bloqueada((OffsetDateTime) control.get("bloqueado_hasta")));
        }
        int intentos = control.get("bloqueado_hasta") == null ? (Integer) control.get("intentos_fallidos") : 0;
        boolean valida = verificador.claveValida(usuario, clave);
        if (valida && perfil.isPresent() && Boolean.TRUE.equals(perfil.get().get("activo"))) {
            jdbc.sql("""
                    UPDATE control_acceso SET intentos_fallidos = 0, bloqueado_hasta = NULL,
                    usuario_id = CAST(:id AS uuid) WHERE usuario = :u""")
                    .param("u", claveUsuario).param("id", usuarioId).update();
            String[] renovacion = Tokens.nuevoRenovacion();
            String sesionId = jdbc.sql("""
                    INSERT INTO sesion (usuario_id, token_renovacion_hash) VALUES (CAST(:id AS uuid), :h) RETURNING id""")
                    .param("id", usuarioId).param("h", renovacion[1])
                    .query((rs, n) -> rs.getObject(1).toString()).single();
            bitacora.evento(request, "LOGIN_OK").usuario(usuarioId, rol).parametros(parametros).registrar();
            Map<String, Object> p = perfil.get();
            return new Resultado(new UsuarioSesion(usuarioId, (String) p.get("usuario"), (String) p.get("nombre"),
                    (String) p.get("rol"), sesionId), renovacion[0], null);
        }
        intentos += 1;
        boolean bloquear = intentos >= config.bloqueoIntentos();
        Map<String, Object> valores = new LinkedHashMap<>();
        valores.put("u", claveUsuario);
        valores.put("id", usuarioId);
        valores.put("bloquear", bloquear);
        valores.put("intentos", intentos);
        valores.put("duracion", (double) config.bloqueoDuracionS());
        OffsetDateTime hasta = jdbc.sql("""
                UPDATE control_acceso SET usuario_id = CAST(:id AS uuid),
                intentos_fallidos = CASE WHEN :bloquear THEN 0 ELSE :intentos END,
                bloqueado_hasta = CASE WHEN :bloquear
                  THEN date_trunc('second', now()) + make_interval(secs => :duracion) END
                WHERE usuario = :u RETURNING bloqueado_hasta""")
                .params(valores)
                .query((rs, n) -> Optional.ofNullable(rs.getObject(1, OffsetDateTime.class))).single().orElse(null);
        bitacora.evento(request, "LOGIN_FALLIDO").usuario(usuarioId, rol).parametros(parametros)
                .codigoError("CREDENCIALES_INVALIDAS").registrar();
        if (bloquear) {
            Map<String, Object> conHasta = new LinkedHashMap<>(parametros);
            conHasta.put("bloqueado_hasta", Py.isoformat(hasta));
            bitacora.evento(request, "CUENTA_BLOQUEADA").usuario(usuarioId, rol).parametros(conHasta)
                    .codigoError("CUENTA_BLOQUEADA").registrar();
            return new Resultado(null, null, bloqueada(hasta));
        }
        return new Resultado(null, null, credencialesInvalidas());
    }

    @PostMapping("/v1/auth/refresh")
    public ResponseEntity<Object> renovar(HttpServletRequest request) {
        Map<String, Object> cuerpo = CuerpoJson.leer(request).objeto();
        String token = CuerpoJson.textoNoVacio(cuerpo, "token_renovacion").orElseThrow(ErrorApi::solicitudInvalida);
        Acceso.Control control;
        try {
            control = transacciones.execute(
                    estado -> acceso.controlarSesion(request, Acceso.POR_RENOVACION, Tokens.hash(token)));
        } catch (ErrorApi e) {
            throw e;
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("renovacion_no_completada");
            throw ErrorApi.servicioNoDisponible();
        }
        if (control.error() != null) {
            throw control.error();
        }
        return ok(respuestaSesion(control.usuario(), token));
    }

    @PostMapping("/v1/auth/logout")
    public ResponseEntity<Object> cerrarSesion(HttpServletRequest request) {
        UsuarioSesion usuario = acceso.usuarioActual(request);
        try {
            transacciones.executeWithoutResult(estado -> {
                jdbc.sql("UPDATE sesion SET estado = 'cerrada' WHERE id = CAST(:id AS uuid)")
                        .param("id", usuario.sesionId()).update();
                bitacora.evento(request, "LOGOUT").usuario(usuario.id(), usuario.rol()).registrar();
            });
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("logout_no_completado");
            throw ErrorApi.servicioNoDisponible();
        }
        return ResponseEntity.noContent().build();
    }

    @GetMapping("/v1/me")
    public ResponseEntity<Object> miPerfil(HttpServletRequest request) {
        return ok(acceso.usuarioActual(request).perfil());
    }

    /** {@code respuesta_sesion}. */
    private Map<String, Object> respuestaSesion(UsuarioSesion usuario, String tokenRenovacion) {
        Map<String, Object> r = new LinkedHashMap<>();
        r.put("token_acceso", tokens.crearAcceso(usuario.id(), usuario.sesionId()));
        r.put("token_renovacion", tokenRenovacion);
        r.put("expira_en", config.tokenAccesoVigenciaS());
        r.put("inactividad_s", config.sesionInactividadS());
        r.put("usuario", usuario.perfil());
        return r;
    }

    private static ResponseEntity<Object> ok(Object cuerpo) {
        return ResponseEntity.ok().contentType(MediaType.APPLICATION_JSON).body(cuerpo);
    }
}
