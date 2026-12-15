package pe.prototipo.movilbuscador.api.comandos;

import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.time.Duration;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.nimbusds.jose.JOSEObjectType;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.MACSigner;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.SignedJWT;
import tools.jackson.databind.json.JsonMapper;

import pe.prototipo.movilbuscador.api.auth.SupabaseAuth;
import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.util.JsonPython;
import pe.prototipo.movilbuscador.api.util.Py;

/**
 * Comando {@code cargar-usuarios} (CONTRATO-API-JAVA §3.6), igual que {@code python -m app.cargar_usuarios}
 * (ADR-0003 §2, CONTRATO-HU-01 §6):
 *
 * <p>Aplica las migraciones pendientes (como dueño de las tablas), crea o actualiza cada usuario en
 * Supabase Auth con la clave de CLAVE_USUARIOS_PRUEBA y crea o actualiza su perfil (nombre, rol y si
 * esta activo). Nunca imprime la clave. AUTH_ADMIN_CLAVE se lee del entorno solo aqui (1.16).
 */
public final class CargarUsuarios {

    record Usuario(String usuario, String nombre, String rol, boolean activo) {
    }

    static final List<Usuario> USUARIOS = List.of(
            new Usuario("agente1", "A. Prueba", "agente", true),
            new Usuario("agente2", "B. Ensayo", "agente", true),
            new Usuario("revisor1", "R. Muestra", "revisor", true),
            new Usuario("supervisor1", "S. Ejemplo", "supervisor", true),
            new Usuario("inactivo1", "I. Ficticio", "agente", false));

    private static final String UPSERT = """
            INSERT INTO usuario_perfil (id, usuario, nombre, rol, activo)
            VALUES (CAST(? AS uuid), ?, ?, ?, ?)
            ON CONFLICT (usuario) DO UPDATE
            SET id = EXCLUDED.id, nombre = EXCLUDED.nombre, rol = EXCLUDED.rol, activo = EXCLUDED.activo
            """;

    private static final JsonMapper JSON = JsonMapper.builder().build();

    private CargarUsuarios() {
    }

    /** Error con un mensaje que se puede mostrar (sin secretos). */
    static final class ErrorCarga extends RuntimeException {
        ErrorCarga(String mensaje) {
            super(mensaje, null, false, false);
        }
    }

    public static int ejecutar() {
        String clave = System.getenv().getOrDefault("CLAVE_USUARIOS_PRUEBA", "");
        if (Py.len(clave) < 8) {
            System.err.println("Falta CLAVE_USUARIOS_PRUEBA (minimo 8 caracteres) en infra/.env");
            return 1;
        }
        try {
            Migrar.aplicarMigraciones();
            Config config = Config.desdeEntorno();
            Map<String, String> ids = new LinkedHashMap<>();
            for (Usuario u : USUARIOS) {
                ids.put(u.usuario(), asegurarUsuarioAuth(config, u.usuario(), clave));
            }
            guardarPerfiles(ids);
            for (Usuario u : USUARIOS) {
                System.out.println(u.usuario() + ": rol=" + u.rol() + " activo=" + (u.activo() ? "si" : "no"));
            }
            return 0;
        } catch (ErrorCarga e) {
            System.err.println(e.getMessage());
            return 1;
        } catch (Exception e) {
            System.err.println("carga_fallida: " + e.getClass().getSimpleName());
            return 1;
        }
    }

    // Los perfiles los escribe el dueño de las tablas: api_app solo los lee (ADR-0005 §1).
    private static void guardarPerfiles(Map<String, String> ids) throws Exception {
        try (Connection cx = Migrar.conexionDueno()) {
            cx.setAutoCommit(false);
            try (PreparedStatement ps = cx.prepareStatement(UPSERT)) {
                for (Usuario u : USUARIOS) {
                    ps.setString(1, ids.get(u.usuario()));
                    ps.setString(2, u.usuario());
                    ps.setString(3, u.nombre());
                    ps.setString(4, u.rol());
                    ps.setBoolean(5, u.activo());
                    ps.executeUpdate();
                }
            }
            cx.commit();
        }
    }

    /** {@code _token_servicio()}: token service_role firmado con AUTH_JWT_SECRETO (Auth local). */
    private static String tokenServicio(Config config) throws Exception {
        if (Py.len(config.authJwtSecreto()) < 32) {
            throw new ErrorCarga("Falta la credencial de administración de Auth: defina AUTH_ADMIN_CLAVE "
                    + "(o AUTH_JWT_SECRETO con 32 caracteres o más, para el Auth local)");
        }
        long ahora = Instant.now().getEpochSecond();
        JWTClaimsSet claims = new JWTClaimsSet.Builder()
                .claim("role", "service_role").claim("iss", "supabase").claim("iat", ahora).claim("exp", ahora + 300)
                .build();
        SignedJWT jwt = new SignedJWT(new JWSHeader.Builder(JWSAlgorithm.HS256).type(JOSEObjectType.JWT).build(), claims);
        jwt.sign(new MACSigner(config.authJwtSecreto().getBytes(StandardCharsets.UTF_8)));
        return jwt.serialize();
    }

    /** {@code _cabeceras_admin()} (DESPLIEGUE-01, decision 1). */
    private static Map<String, String> cabecerasAdmin(Config config) throws Exception {
        String claveAdmin = Py.strip(System.getenv().getOrDefault("AUTH_ADMIN_CLAVE", ""));
        Map<String, String> c = new LinkedHashMap<>();
        if (!claveAdmin.isEmpty()) {
            c.put("apikey", claveAdmin);
            c.put("Authorization", "Bearer " + claveAdmin);
            return c;
        }
        String token = tokenServicio(config);
        if (!config.authApikey().isEmpty()) {
            c.put("apikey", config.authApikey());
        }
        c.put("Authorization", "Bearer " + token);
        return c;
    }

    /** {@code asegurar_usuario_auth}: crea o actualiza el usuario en Supabase Auth y devuelve su id. */
    @SuppressWarnings("unchecked")
    static String asegurarUsuarioAuth(Config config, String usuario, String clave) throws Exception {
        String correo = SupabaseAuth.correoDe(usuario);
        Map<String, String> cabeceras = cabecerasAdmin(config);
        Duration tope = Duration.ofMillis(Math.round(config.timeoutAuthS() * 1000));
        try (HttpClient cliente = HttpClient.newBuilder().connectTimeout(tope).build()) {
            HttpResponse<byte[]> existentes = enviar(cliente, cabeceras, tope, "GET",
                    config.authUrl() + "/admin/users?page=1&per_page=1000", null);
            Object datos = JsonPython.leer(existentes.body());
            Object lista = datos instanceof Map<?, ?> m ? m.get("users") : null;
            if (lista instanceof List<?> filas) {
                for (Object fila : filas) {
                    if (fila instanceof Map<?, ?> f && correo.equals(f.get("email"))) {
                        Map<String, Object> cuerpo = new LinkedHashMap<>();
                        cuerpo.put("password", clave);
                        cuerpo.put("email_confirm", true);
                        String id = String.valueOf(f.get("id"));
                        enviar(cliente, cabeceras, tope, "PUT",
                                config.authUrl() + "/admin/users/" + URLEncoder.encode(id, StandardCharsets.UTF_8), cuerpo);
                        return id;
                    }
                }
            }
            Map<String, Object> cuerpo = new LinkedHashMap<>();
            cuerpo.put("email", correo);
            cuerpo.put("password", clave);
            cuerpo.put("email_confirm", true);
            HttpResponse<byte[]> creado = enviar(cliente, cabeceras, tope, "POST", config.authUrl() + "/admin/users", cuerpo);
            Map<String, Object> respuesta = (Map<String, Object>) JsonPython.leer(creado.body());
            return String.valueOf(respuesta.get("id"));
        }
    }

    /** Un pedido con {@code raise_for_status()}: un estado que no es 2xx es error. */
    private static HttpResponse<byte[]> enviar(HttpClient cliente, Map<String, String> cabeceras, Duration tope,
            String metodo, String url, Map<String, Object> cuerpo) throws Exception {
        HttpRequest.Builder b = HttpRequest.newBuilder(URI.create(url)).timeout(tope);
        cabeceras.forEach(b::header);
        if (cuerpo == null) {
            b.method(metodo, HttpRequest.BodyPublishers.noBody());
        } else {
            b.header("Content-Type", "application/json");
            b.method(metodo, HttpRequest.BodyPublishers.ofByteArray(JSON.writeValueAsBytes(cuerpo)));
        }
        HttpResponse<byte[]> r = cliente.send(b.build(), HttpResponse.BodyHandlers.ofByteArray());
        if (r.statusCode() < 200 || r.statusCode() >= 300) {
            throw new ErrorCarga("Auth respondio " + r.statusCode() + " en " + metodo + " /admin/users");
        }
        return r;
    }
}
