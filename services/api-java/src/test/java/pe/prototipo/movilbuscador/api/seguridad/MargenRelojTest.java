package pe.prototipo.movilbuscador.api.seguridad;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Map;
import java.util.UUID;

import com.nimbusds.jose.JOSEObjectType;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.MACSigner;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.SignedJWT;
import org.junit.jupiter.api.Test;

import pe.prototipo.movilbuscador.api.config.Config;

/**
 * V27 (CONTRATO-API-JAVA v1.11): margen de 5 s solo en iat y nbf; exp sin margen. Prueba propia de DEV-B
 * (no cuenta para el veredicto; la del contrato es N10 del TESTER). Pasa por Tokens.validar completo:
 * decodificador de Nimbus, firma HS256 y ComoPyJwt. El secreto es sintetico, solo de esta prueba.
 */
class MargenRelojTest {

    private static final String SECRETO = "secreto-sintetico-de-prueba-unitaria-0123456789abcdef";

    private final Tokens tokens = new Tokens(config());

    private static Config config() {
        try {
            Method desde = Config.class.getDeclaredMethod("desde", Map.class);
            desde.setAccessible(true);
            return (Config) desde.invoke(null, Map.of("JWT_SECRETO", SECRETO));
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Token firmado con iat, exp y, si no es null, nbf, en segundos relativos a ahora. */
    private static String token(long iatRel, Long nbfRel, long expRel) throws Exception {
        long ahora = Instant.now().getEpochSecond();
        JWTClaimsSet.Builder c = new JWTClaimsSet.Builder()
                .claim("iss", Tokens.EMISOR)
                .claim("sub", UUID.randomUUID().toString())
                .claim("sid", UUID.randomUUID().toString())
                .claim("iat", ahora + iatRel)
                .claim("exp", ahora + expRel);
        if (nbfRel != null) {
            c.claim("nbf", ahora + nbfRel);
        }
        SignedJWT jwt = new SignedJWT(new JWSHeader.Builder(JWSAlgorithm.HS256).type(JOSEObjectType.JWT).build(), c.build());
        jwt.sign(new MACSigner(SECRETO.getBytes(StandardCharsets.UTF_8)));
        return jwt.serialize();
    }

    private boolean valido(long iatRel, Long nbfRel, long expRel) throws Exception {
        return tokens.validar(token(iatRel, nbfRel, expRel)).isPresent();
    }

    @Test
    void margenEsUnaConstanteDeCincoSegundos() {
        assertEquals(5, Tokens.ComoPyJwt.MARGEN_S);
    }

    @Test
    void iatActualPasa() throws Exception {
        assertTrue(valido(0, null, 900));
    }

    @Test
    void iatTresSegundosEnElFuturoPasa() throws Exception {
        assertTrue(valido(3, null, 900));
    }

    @Test
    void iatDiezSegundosEnElFuturoFalla() throws Exception {
        assertFalse(valido(10, null, 900));
    }

    @Test
    void nbfTresSegundosEnElFuturoPasa() throws Exception {
        assertTrue(valido(0, 3L, 900));
    }

    @Test
    void nbfDiezSegundosEnElFuturoFalla() throws Exception {
        assertFalse(valido(0, 10L, 900));
    }

    @Test
    void expVencidoFallaSinMargen() throws Exception {
        assertFalse(valido(-60, null, -1));
    }

    @Test
    void expIgualAAhoraFalla() throws Exception {
        // exp <= ahora → 401, como PyJWT: en el mismo segundo de exp ya no vale.
        assertFalse(valido(-60, null, 0));
    }
}
