package pe.prototipo.movilbuscador.api.bd;

import javax.sql.DataSource;

import com.zaxxer.hikari.HikariConfig;
import com.zaxxer.hikari.HikariDataSource;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.config.UrlBase;

/**
 * Acceso a Postgres con JDBC y SQL explicito, sin JPA (ADR-0021 punto 1, reglas de fondo del ADR-0012).
 * La API en marcha se conecta con DATABASE_URL (rol api_app). No se conecta al arrancar: si la base no
 * esta, la API arranca igual y cada operacion responde su 503, como la API en Python.
 */
@Configuration
public class ConfigBd {

    @Bean
    public Config config() {
        return Config.desdeEntorno();
    }

    @Bean(destroyMethod = "close")
    public DataSource dataSource(Config config) {
        HikariConfig h = new HikariConfig();
        h.setPoolName("api");
        h.setMaximumPoolSize(10);
        h.setInitializationFailTimeout(-1);
        long espera = Math.max(250L, Math.round(config.timeoutSaludS() * 1000));
        h.setConnectionTimeout(espera);
        h.setValidationTimeout(Math.max(250L, Math.min(espera, 5000L)));
        if (!config.databaseUrl().isEmpty()) {
            UrlBase base = UrlBase.desde(config.databaseUrl());
            h.setJdbcUrl(base.jdbc());
            if (base.usuario() != null) {
                h.setUsername(base.usuario());
            }
            if (base.clave() != null) {
                h.setPassword(base.clave());
            }
        } else {
            h.setJdbcUrl("jdbc:postgresql://localhost:5432/");
        }
        // Los UUID y los jsonb viajan como texto y la base infiere el tipo, como con asyncpg.
        h.addDataSourceProperty("stringtype", "unspecified");
        h.addDataSourceProperty("connectTimeout", String.valueOf(Math.max(1L, (long) Math.ceil(config.timeoutSaludS()))));
        h.addDataSourceProperty("ApplicationName", "movil-buscador-api");
        return new HikariDataSource(h);
    }

    @Bean
    public JdbcClient jdbcClient(DataSource dataSource) {
        return JdbcClient.create(dataSource);
    }

    @Bean
    public PlatformTransactionManager transactionManager(DataSource dataSource) {
        return new DataSourceTransactionManager(dataSource);
    }

    @Bean
    public TransactionTemplate transacciones(PlatformTransactionManager tm) {
        return new TransactionTemplate(tm);
    }
}
