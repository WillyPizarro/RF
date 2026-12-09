package pe.prototipo.movilbuscador.api.seguridad;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.spi.LoggingEventBuilder;

/**
 * Log de diagnostico del motivo de cada 401 NO_AUTENTICADO o SESION_VENCIDA (ENCARGO-API-JAVA M-14 y
 * su adenda). Solo el motivo, con un codigo fijo, y si sirve, iat, nbf y "ahora" en milisegundos. Nunca
 * el token, la firma, el sid, la clave, un secreto ni datos personales. No cambia la respuesta HTTP ni
 * la bitacora; los logs de la aplicacion no son parte del contrato.
 *
 * <p><b>Apagado por defecto</b>: el logger {@code api.diagnostico} esta en OFF en logback.xml. Se
 * enciende con el nivel DEBUG, por ejemplo con la variable de entorno de Spring Boot
 * {@code LOGGING_LEVEL_API_DIAGNOSTICO=DEBUG}. Se quita, o queda apagado, antes del corte.
 */
final class Diagnostico401 {

    private static final Logger LOG = LoggerFactory.getLogger("api.diagnostico");

    /** Codigos fijos del motivo. */
    static final String SIN_BEARER = "sin_bearer";
    static final String TOKEN_MALFORMADO = "token_malformado";
    static final String FIRMA = "firma";
    static final String CLAIMS_NIMBUS = "claims_nimbus";
    static final String CLAIM_FALTANTE = "claim_faltante";
    static final String CLAIM_INVALIDO = "claim_invalido";
    static final String IAT_FUTURO = "iat_futuro";
    static final String NBF_FUTURO = "nbf_futuro";
    static final String EXP = "exp";
    static final String SID_INVALIDO = "sid_invalido";
    static final String SESION_NO_ENCONTRADA = "sesion_no_encontrada";
    static final String SESION_CERRADA = "sesion_cerrada";
    static final String SESION_VENCIDA = "sesion_vencida";
    static final String SESION_INACTIVA = "sesion_inactiva";
    static final String USUARIO_INACTIVO = "usuario_inactivo";
    static final String SUB_DISTINTO = "sub_distinto";

    private Diagnostico401() {
    }

    static boolean encendido() {
        return LOG.isDebugEnabled();
    }

    /** Solo el motivo. */
    static void motivo(String motivo) {
        if (encendido()) {
            LOG.atDebug().addKeyValue("motivo", motivo).log("rechazo_401");
        }
    }

    /** Motivo con los instantes, en milisegundos desde 1970 (null = no se pudo leer o no aplica). */
    static void motivo(String motivo, Long iatMs, Long nbfMs, long ahoraMs) {
        if (!encendido()) {
            return;
        }
        LoggingEventBuilder e = LOG.atDebug().addKeyValue("motivo", motivo);
        if (iatMs != null) {
            e = e.addKeyValue("iat_ms", iatMs);
        }
        if (nbfMs != null) {
            e = e.addKeyValue("nbf_ms", nbfMs);
        }
        e.addKeyValue("ahora_ms", ahoraMs).log("rechazo_401");
    }
}
