package pe.prototipo.movilbuscador.api.comandos;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.Properties;

import org.flywaydb.core.Flyway;

import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.config.UrlBase;

/**
 * Comando {@code migrar} (CONTRATO-API-JAVA §3.6), igual que {@code python -m app.migrar}:
 *
 * <ul>
 *   <li>aplica las migraciones V1 a V4 con Flyway como el dueño de las tablas
 *       (MIGRACION_DATABASE_URL, o DATABASE_URL si falta);</li>
 *   <li>si hay API_APP_CLAVE, le da login a api_app con esa clave. La clave viaja como parametro y nunca
 *       aparece en el texto de una sentencia ni en los logs.</li>
 * </ul>
 *
 * La API en marcha se conecta con DATABASE_URL, que usa api_app.
 */
public final class Migrar {

    private Migrar() {
    }

    /** Codigo de salida: 0 si todo salio bien. */
    public static int ejecutar() {
        String url = Config.urlMigraciones();
        if (url.isEmpty()) {
            System.err.println("Falta MIGRACION_DATABASE_URL (o DATABASE_URL)");
            return 1;
        }
        try {
            aplicarMigraciones();
            String clave = System.getenv().getOrDefault("API_APP_CLAVE", "");
            if (!clave.isEmpty()) {
                fijarClaveApiApp(clave);
                System.out.println("api_app: clave fijada");
            }
            return 0;
        } catch (Exception e) {
            // Sin el mensaje: podria traer la URL de la base (ADR-0021 punto 7).
            System.err.println("migracion_fallida: " + e.getClass().getSimpleName());
            return 1;
        }
    }

    /** Flyway V1 a V4 como el dueño de las tablas (ADR-0005 §1, ADR-0021 punto 4). */
    public static void aplicarMigraciones() {
        UrlBase base = UrlBase.desde(Config.urlMigraciones());
        Flyway.configure()
                .dataSource(base.jdbc(), base.usuario(), base.clave())
                .locations("classpath:db/migration")
                .cleanDisabled(true)
                .load()
                .migrate();
    }

    /** Conexion JDBC del dueño de las tablas. */
    public static Connection conexionDueno() throws SQLException {
        UrlBase base = UrlBase.desde(Config.urlMigraciones());
        Properties p = new Properties();
        if (base.usuario() != null) {
            p.setProperty("user", base.usuario());
        }
        if (base.clave() != null) {
            p.setProperty("password", base.clave());
        }
        p.setProperty("stringtype", "unspecified");
        return DriverManager.getConnection(base.jdbc(), p);
    }

    private static void fijarClaveApiApp(String clave) throws SQLException {
        try (Connection cx = conexionDueno()) {
            cx.setAutoCommit(false);
            try (PreparedStatement fijar = cx.prepareStatement("SELECT set_config('movil.clave_api_app', ?, true)")) {
                fijar.setString(1, clave);
                fijar.execute();
            }
            try (Statement st = cx.createStatement()) {
                st.execute("DO $$ BEGIN EXECUTE format('ALTER ROLE api_app LOGIN PASSWORD %L', "
                        + "current_setting('movil.clave_api_app')); END $$");
            }
            cx.commit();
        }
    }
}
