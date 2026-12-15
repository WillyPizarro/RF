package pe.prototipo.movilbuscador.api.rostro;

import java.util.List;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

import jakarta.annotation.PreDestroy;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import pe.prototipo.movilbuscador.api.bd.Bitacora;
import pe.prototipo.movilbuscador.api.config.Config;

/**
 * Vencimiento de las capturas a las 24 h ({@code purgar_vencidas} y {@code bucle_de_purga} de
 * {@code app/captura.py}; ADR-0008, CONTRATO-API-JAVA 1.13).
 *
 * <p>Cada CAPTURA_PURGA_CADA_S (minimo 1 s), en una sola transaccion: revisiones pendientes vencidas
 * ({@code FOR UPDATE SKIP LOCKED}, de a 100) → borra la captura, revision y consulta a
 * {@code vencida}, CAPTURA_ELIMINADA y REVISION_VENCIDA; despues, las capturas vencidas huerfanas.
 * Si falla: log {@code purga_fallida} sin datos y se reintenta en la pasada siguiente. La primera
 * pasada corre al arrancar.
 */
@Component
public class Purga {

    private static final Logger LOG = LoggerFactory.getLogger("api.captura");

    private static final String VENCIDAS = """
            SELECT id, consulta_id FROM revision
            WHERE estado = 'pendiente' AND vence_en <= now()
            ORDER BY vence_en
            LIMIT 100
            FOR UPDATE SKIP LOCKED""";
    private static final String BORRAR_CAPTURA =
            "DELETE FROM captura_pendiente WHERE consulta_id = CAST(:consulta_id AS uuid) RETURNING id";
    private static final String REVISION_VENCIDA = "UPDATE revision SET estado = 'vencida' WHERE id = CAST(:id AS uuid)";
    private static final String CONSULTA_VENCIDA =
            "UPDATE consulta SET estado = 'vencida' WHERE id = CAST(:consulta_id AS uuid)";
    // Capturas vencidas que ya no tienen una revision pendiente (por ejemplo, decidida sin borrar).
    private static final String HUERFANAS = """
            DELETE FROM captura_pendiente c
            WHERE c.expira_en <= now()
              AND NOT EXISTS (SELECT 1 FROM revision r WHERE r.consulta_id = c.consulta_id AND r.estado = 'pendiente')
            RETURNING c.id, c.consulta_id""";

    private final Config config;
    private final JdbcClient jdbc;
    private final TransactionTemplate transacciones;
    private final Bitacora bitacora;
    private ScheduledExecutorService ciclo;

    public Purga(Config config, JdbcClient jdbc, TransactionTemplate transacciones, Bitacora bitacora) {
        this.config = config;
        this.jdbc = jdbc;
        this.transacciones = transacciones;
        this.bitacora = bitacora;
    }

    @EventListener(ApplicationReadyEvent.class)
    public void arrancar() {
        long cada = Math.max(1, config.capturaPurgaCadaS());
        ciclo = Executors.newSingleThreadScheduledExecutor(r -> {
            Thread t = new Thread(r, "purga-capturas");
            t.setDaemon(true);
            return t;
        });
        ciclo.scheduleWithFixedDelay(this::pasada, 0, cada, TimeUnit.SECONDS);
    }

    @PreDestroy
    public void detener() {
        if (ciclo != null) {
            ciclo.shutdownNow();
        }
    }

    private void pasada() {
        try {
            int n = purgarVencidas();
            if (n > 0) {
                LOG.atInfo().addKeyValue("revisiones", n).log("capturas_vencidas");
            }
        } catch (RuntimeException e) { // se reintenta en la pasada siguiente
            LOG.atWarn().addKeyValue("tipo", e.getClass().getSimpleName()).log("purga_fallida");
        }
    }

    /** Una pasada. Devuelve cuantas revisiones vencio. */
    public int purgarVencidas() {
        Integer n = transacciones.execute(estado -> {
            int vencidas = 0;
            List<String[]> filas = jdbc.sql(VENCIDAS)
                    .query((rs, i) -> new String[] {rs.getString("id"), rs.getString("consulta_id")}).list();
            for (String[] f : filas) {
                List<String> borrada = jdbc.sql(BORRAR_CAPTURA).param("consulta_id", f[1])
                        .query((rs, i) -> rs.getString("id")).list();
                jdbc.sql(REVISION_VENCIDA).param("id", f[0]).update();
                jdbc.sql(CONSULTA_VENCIDA).param("consulta_id", f[1]).update();
                if (!borrada.isEmpty()) {
                    bitacora.evento(null, "CAPTURA_ELIMINADA").parametros(Map.of("causa", "vencimiento"))
                            .captura(borrada.get(0)).consulta(f[1]).registrar();
                }
                bitacora.evento(null, "REVISION_VENCIDA").consulta(f[1]).registrar();
                vencidas++;
            }
            List<String[]> huerfanas = jdbc.sql(HUERFANAS)
                    .query((rs, i) -> new String[] {rs.getString("id"), rs.getString("consulta_id")}).list();
            for (String[] h : huerfanas) {
                bitacora.evento(null, "CAPTURA_ELIMINADA").parametros(Map.of("causa", "vencimiento"))
                        .captura(h[0]).consulta(h[1]).registrar();
            }
            return vencidas;
        });
        return n == null ? 0 : n;
    }
}
