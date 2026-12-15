package pe.prototipo.movilbuscador.api.config;

import java.io.IOException;
import java.io.InputStream;
import java.util.Map;
import java.util.Properties;

import pe.prototipo.movilbuscador.api.util.Py;

/**
 * Configuracion por variables de entorno (ADR-0009), con los mismos nombres, valores por defecto y
 * formato que {@code app/config.py} (CONTRATO-API-JAVA 1.16). Nunca se registra en logs.
 */
public record Config(
        String databaseUrl,
        String simuladoresUrl,
        double timeoutSaludS,
        String fuentePlacasUrl,
        String fuenteRequisitoriasUrl,
        String fuenteGaleriaUrl,
        double fuenteTimeoutS,
        String authUrl,
        String authApikey,
        String authJwtSecreto,
        String jwtSecreto,
        long sesionInactividadS,
        long tokenAccesoVigenciaS,
        long bloqueoIntentos,
        long bloqueoDuracionS,
        double timeoutAuthS,
        String placaFormatoRegex,
        String placaFormatoDescripcion,
        String motorUrl,
        double motorTimeoutS,
        long capturaMaxBytes,
        String capturaLlave,
        long capturaRetencionS,
        long capturaPurgaCadaS,
        String version) {

    public static final String PLACA_REGEX_POR_DEFECTO = "^[A-Z0-9]{3}-[0-9]{3}$";
    public static final String PLACA_DESCRIPCION_POR_DEFECTO = "ABC-123 (3 letras o números, guion, 3 números)";

    @Override
    public String toString() {
        return "Config[...]"; // nunca se imprime la configuracion (ADR-0021 punto 7)
    }

    /** {@code obtener_config()}. */
    public static Config desdeEntorno() {
        return desde(System.getenv());
    }

    static Config desde(Map<String, String> env) {
        String simuladores = url(env, "SIMULADORES_URL", "http://simuladores:8001");
        return new Config(
                env.getOrDefault("DATABASE_URL", ""),
                simuladores,
                Py.flotante(env.getOrDefault("TIMEOUT_SALUD_S", "3")),
                url(env, "FUENTE_PLACAS_URL", simuladores),
                url(env, "FUENTE_REQUISITORIAS_URL", simuladores),
                url(env, "FUENTE_GALERIA_URL", simuladores),
                Py.flotante(textoO(env, "FUENTE_TIMEOUT_S", "3")),
                url(env, "AUTH_URL", "http://auth:9999"),
                Py.strip(env.getOrDefault("AUTH_APIKEY", "")),
                env.getOrDefault("AUTH_JWT_SECRETO", ""),
                env.getOrDefault("JWT_SECRETO", ""),
                entero(env, "SESION_INACTIVIDAD_S", 600),
                entero(env, "TOKEN_ACCESO_VIGENCIA_S", 900),
                entero(env, "BLOQUEO_INTENTOS", 5),
                entero(env, "BLOQUEO_DURACION_S", 900),
                Py.flotante(textoO(env, "TIMEOUT_AUTH_S", "5")),
                textoO(env, "PLACA_FORMATO_REGEX", PLACA_REGEX_POR_DEFECTO),
                textoO(env, "PLACA_FORMATO_DESCRIPCION", PLACA_DESCRIPCION_POR_DEFECTO),
                url(env, "MOTOR_URL", "http://motor:8002"),
                Py.flotante(textoO(env, "MOTOR_TIMEOUT_S", "8")),
                entero(env, "CAPTURA_MAX_BYTES", 1_048_576),
                Py.strip(env.getOrDefault("CAPTURA_LLAVE", "")),
                entero(env, "CAPTURA_RETENCION_S", 86_400),
                entero(env, "CAPTURA_PURGA_CADA_S", 300),
                versionPaquete());
    }

    /**
     * {@code url_migraciones()}: conexion del dueño de las tablas, solo para migraciones y la carga de
     * usuarios (ADR-0005 §1). La API en marcha usa DATABASE_URL (rol api_app).
     */
    public static String urlMigraciones() {
        String migracion = Py.strip(System.getenv().getOrDefault("MIGRACION_DATABASE_URL", ""));
        return migracion.isEmpty() ? System.getenv().getOrDefault("DATABASE_URL", "") : migracion;
    }

    /** {@code _url()}: el valor (o el respaldo) sin "/" al final. */
    private static String url(Map<String, String> env, String nombre, String respaldo) {
        String valor = Py.strip(env.getOrDefault(nombre, ""));
        String elegido = valor.isEmpty() ? respaldo : valor;
        int fin = elegido.length();
        while (fin > 0 && elegido.charAt(fin - 1) == '/') {
            fin--;
        }
        return elegido.substring(0, fin);
    }

    /** {@code os.environ.get(nombre, "").strip() or por_defecto}. */
    private static String textoO(Map<String, String> env, String nombre, String porDefecto) {
        String valor = Py.strip(env.getOrDefault(nombre, ""));
        return valor.isEmpty() ? porDefecto : valor;
    }

    /** {@code _entero()}. */
    private static long entero(Map<String, String> env, String nombre, long porDefecto) {
        String valor = Py.strip(env.getOrDefault(nombre, ""));
        return valor.isEmpty() ? porDefecto : Py.entero(valor);
    }

    /** Version del paquete (pom.xml), como {@code importlib.metadata.version}; "0.0.0" si falta. */
    private static String versionPaquete() {
        try (InputStream in = Config.class.getResourceAsStream("/version.properties")) {
            if (in == null) {
                return "0.0.0";
            }
            Properties p = new Properties();
            p.load(in);
            String v = p.getProperty("version", "");
            return v.isBlank() || v.startsWith("@") ? "0.0.0" : v.trim();
        } catch (IOException e) {
            return "0.0.0";
        }
    }
}
