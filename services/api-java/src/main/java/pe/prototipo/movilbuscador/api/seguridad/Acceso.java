package pe.prototipo.movilbuscador.api.seguridad;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

import jakarta.servlet.http.HttpServletRequest;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import pe.prototipo.movilbuscador.api.bd.Bitacora;
import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.web.ErrorApi;
import pe.prototipo.movilbuscador.api.web.FiltroTraza;

/**
 * Sesion y rol resueltos en el servidor ({@code app/sesion.py}, ADR-0003, ADR-0021 punto 3).
 *
 * <p>Se llama al principio de cada ruta, despues de resolverla (asi un camino o un metodo que no
 * existen dan 404 o 405 antes que 401, como en la API en Python) y antes de leer el cuerpo (1.9).
 * Primero se valida la firma del token con Nimbus; despues un control propio consulta la sesion en la
 * base: inactividad, estado, SESION_VENCIDA registrada una vez y rol desde usuario_perfil. El rol nunca
 * sale del token. El resultado queda en el SecurityContext de Spring Security.
 */
@Component
public class Acceso {

    private static final Logger LOG = LoggerFactory.getLogger("api.sesion");

    private static final String SESION = """
            SELECT s.id AS sesion_id, s.estado, s.token_renovacion_hash,
                   now() - s.ultima_actividad > make_interval(secs => :inactividad) AS inactiva,
                   p.id AS usuario_id, p.usuario, p.nombre, p.rol, p.activo
            FROM sesion s JOIN usuario_perfil p ON p.id = s.usuario_id
            WHERE %s
            FOR UPDATE OF s
            """;

    public static final String POR_ID = "s.id = CAST(:valor AS uuid)";
    public static final String POR_RENOVACION = "s.token_renovacion_hash = :valor";

    private final Config config;
    private final Tokens tokens;
    private final JdbcClient jdbc;
    private final TransactionTemplate transacciones;
    private final Bitacora bitacora;

    public Acceso(Config config, Tokens tokens, JdbcClient jdbc, TransactionTemplate transacciones, Bitacora bitacora) {
        this.config = config;
        this.tokens = tokens;
        this.jdbc = jdbc;
        this.transacciones = transacciones;
        this.bitacora = bitacora;
    }

    /** Resultado de {@code controlar_sesion}: el usuario, o el error a lanzar despues de confirmar. */
    public record Control(UsuarioSesion usuario, ErrorApi error) {
    }

    /**
     * {@code controlar_sesion}: valida la sesion y registra la actividad, dentro de la transaccion en
     * curso. El error se lanza despues de confirmar (la sesion vencida y su evento quedan guardados).
     */
    public Control controlarSesion(HttpServletRequest request, String filtro, String valor) {
        return controlarSesion(request, filtro, valor, null);
    }

    /** Igual, con el iat del token (segundos) solo para el log de diagnostico de la M-14. */
    Control controlarSesion(HttpServletRequest request, String filtro, String valor, Long iat) {
        Map<String, Object> params = new LinkedHashMap<>();
        params.put("valor", valor);
        params.put("inactividad", (double) config.sesionInactividadS());
        Optional<Map<String, Object>> encontrada = jdbc.sql(SESION.formatted(filtro)).params(params)
                .query((rs, n) -> {
                    Map<String, Object> f = new LinkedHashMap<>();
                    f.put("sesion_id", rs.getObject("sesion_id").toString());
                    f.put("estado", rs.getString("estado"));
                    f.put("inactiva", (Boolean) rs.getObject("inactiva"));
                    f.put("usuario_id", rs.getObject("usuario_id").toString());
                    f.put("usuario", rs.getString("usuario"));
                    f.put("nombre", rs.getString("nombre"));
                    f.put("rol", rs.getString("rol"));
                    f.put("activo", rs.getBoolean("activo"));
                    return f;
                }).optional();
        if (encontrada.isEmpty() || "cerrada".equals(encontrada.get().get("estado"))) {
            diagnostico(encontrada.isEmpty() ? Diagnostico401.SESION_NO_ENCONTRADA : Diagnostico401.SESION_CERRADA, iat);
            return new Control(null, ErrorApi.noAutenticado());
        }
        Map<String, Object> f = encontrada.get();
        String sesionId = (String) f.get("sesion_id");
        if ("vencida".equals(f.get("estado"))) {
            diagnostico(Diagnostico401.SESION_VENCIDA, iat);
            return new Control(null, ErrorApi.sesionVencida());
        }
        if (Boolean.TRUE.equals(f.get("inactiva"))) {
            diagnostico(Diagnostico401.SESION_INACTIVA, iat);
            jdbc.sql("UPDATE sesion SET estado = 'vencida' WHERE id = CAST(:id AS uuid)").param("id", sesionId).update();
            bitacora.evento(request, "SESION_VENCIDA").usuario(f.get("usuario_id"), (String) f.get("rol"))
                    .parametros(Map.of("sesion_id", sesionId)).registrar();
            return new Control(null, ErrorApi.sesionVencida());
        }
        if (!Boolean.TRUE.equals(f.get("activo"))) {
            diagnostico(Diagnostico401.USUARIO_INACTIVO, iat);
            jdbc.sql("UPDATE sesion SET estado = 'cerrada' WHERE id = CAST(:id AS uuid)").param("id", sesionId).update();
            return new Control(null, ErrorApi.noAutenticado());
        }
        jdbc.sql("UPDATE sesion SET ultima_actividad = now() WHERE id = CAST(:id AS uuid)").param("id", sesionId).update();
        return new Control(new UsuarioSesion((String) f.get("usuario_id"), (String) f.get("usuario"),
                (String) f.get("nombre"), (String) f.get("rol"), sesionId), null);
    }

    /** {@code usuario_actual}: 401 si no hay token valido o la sesion no sirve. */
    public UsuarioSesion usuarioActual(HttpServletRequest request) {
        Optional<String> credencial = bearer(request.getHeader("Authorization"));
        if (credencial.isEmpty()) {
            Diagnostico401.motivo(Diagnostico401.SIN_BEARER);
            throw ErrorApi.noAutenticado();
        }
        Tokens.Datos datos = tokens.validar(credencial.get()).orElseThrow(ErrorApi::noAutenticado);
        Control control;
        try {
            control = transacciones.execute(estado -> controlarSesion(request, POR_ID, datos.sesionId(), datos.iat()));
        } catch (ErrorApi e) {
            throw e;
        } catch (RuntimeException e) { // cualquier falla de la base: 503 (como `except Exception`)
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("sesion_no_verificada");
            throw ErrorApi.servicioNoDisponible();
        }
        if (control.error() != null) {
            throw control.error();
        }
        UsuarioSesion usuario = control.usuario();
        if (!usuario.id().equals(datos.sub())) {
            diagnostico(Diagnostico401.SUB_DISTINTO, datos.iat());
            throw ErrorApi.noAutenticado();
        }
        SecurityContextHolder.getContext().setAuthentication(UsernamePasswordAuthenticationToken.authenticated(
                usuario.id(), null, java.util.List.of(new SimpleGrantedAuthority("ROLE_" + usuario.rol()))));
        return usuario;
    }

    /**
     * {@code requiere_rol}: primero autentica (401). Si el rol no esta permitido: 403 SIN_PERMISO y
     * ACCESO_DENEGADO en la bitacora, sin ejecutar la ruta.
     */
    public UsuarioSesion requiereRol(HttpServletRequest request, String... roles) {
        UsuarioSesion usuario = usuarioActual(request);
        if (Set.of(roles).contains(usuario.rol())) {
            return usuario;
        }
        try {
            transacciones.executeWithoutResult(estado -> bitacora.evento(request, "ACCESO_DENEGADO")
                    .usuario(usuario.id(), usuario.rol())
                    .parametros(rutaYMetodo(request))
                    .codigoError("SIN_PERMISO")
                    .registrar());
        } catch (RuntimeException e) {
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("bitacora_no_escrita");
            throw ErrorApi.servicioNoDisponible();
        }
        throw ErrorApi.sinPermiso();
    }

    /** Log de diagnostico de la M-14 (apagado por defecto): motivo, iat del token y ahora, en ms. */
    private static void diagnostico(String motivo, Long iat) {
        if (iat == null) {
            Diagnostico401.motivo(motivo);
        } else {
            Diagnostico401.motivo(motivo, iat * 1000, null, System.currentTimeMillis());
        }
    }

    public static Map<String, Object> rutaYMetodo(HttpServletRequest request) {
        Map<String, Object> p = new LinkedHashMap<>();
        p.put("ruta", FiltroTraza.camino(request));
        p.put("metodo", request.getMethod());
        return p;
    }

    /** {@code HTTPBearer(auto_error=False)} de FastAPI: esquema "bearer" (sin importar mayusculas). */
    static Optional<String> bearer(String autorizacion) {
        if (autorizacion == null || autorizacion.isEmpty()) {
            return Optional.empty();
        }
        int espacio = autorizacion.indexOf(' ');
        String esquema = espacio < 0 ? autorizacion : autorizacion.substring(0, espacio);
        String credencial = espacio < 0 ? "" : pyStrip(autorizacion.substring(espacio + 1));
        if (esquema.isEmpty() || credencial.isEmpty() || !esquema.equalsIgnoreCase("bearer")) {
            return Optional.empty();
        }
        return Optional.of(credencial);
    }

    private static String pyStrip(String s) {
        return pe.prototipo.movilbuscador.api.util.Py.strip(s);
    }
}
