package pe.prototipo.movilbuscador.api.seguridad;

import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.Base64;
import java.util.HexFormat;
import java.util.Map;
import java.util.Optional;

import javax.crypto.spec.SecretKeySpec;

import com.nimbusds.jose.JOSEException;
import com.nimbusds.jose.JOSEObjectType;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.MACSigner;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.SignedJWT;
import org.springframework.security.oauth2.core.OAuth2Error;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidatorResult;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtException;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.stereotype.Component;

import pe.prototipo.movilbuscador.api.config.Config;
import pe.prototipo.movilbuscador.api.util.Py;

/**
 * Tokens de la API ({@code app/sesion.py}, ADR-0003, ADR-0021 punto 3).
 *
 * <ul>
 *   <li>Acceso: JWT HS256 firmado con JWT_SECRETO, emisor {@code movil-buscador-api}, con usuario,
 *       sesion, emision y vencimiento, sin el rol. Se valida con {@link NimbusJwtDecoder} y una llave
 *       simetrica, con las mismas reglas que PyJWT, salvo V27: 5 s de margen en iat y nbf.</li>
 *   <li>Renovacion: valor aleatorio; en la base solo se guarda su sha256.</li>
 * </ul>
 */
@Component
public class Tokens {

    public static final String EMISOR = "movil-buscador-api";

    private static final SecureRandom AZAR = new SecureRandom();

    private final Config config;

    public Tokens(Config config) {
        this.config = config;
    }

    /** {@code _secreto()}: falta o tiene menos de 32 caracteres → error interno (como Python). */
    private byte[] secreto() {
        String secreto = config.jwtSecreto();
        if (Py.len(secreto) < 32) {
            throw new IllegalStateException("JWT_SECRETO falta o tiene menos de 32 caracteres");
        }
        return secreto.getBytes(StandardCharsets.UTF_8);
    }

    /** {@code crear_token_acceso}. */
    public String crearAcceso(String usuarioId, String sesionId) {
        long ahora = Instant.now().getEpochSecond();
        JWTClaimsSet claims = new JWTClaimsSet.Builder()
                .claim("iss", EMISOR)
                .claim("sub", usuarioId)
                .claim("sid", sesionId)
                .claim("iat", ahora)
                .claim("exp", ahora + config.tokenAccesoVigenciaS())
                .build();
        SignedJWT jwt = new SignedJWT(new JWSHeader.Builder(JWSAlgorithm.HS256).type(JOSEObjectType.JWT).build(), claims);
        try {
            jwt.sign(new MACSigner(secreto()));
        } catch (JOSEException e) {
            throw new IllegalStateException("no se pudo firmar el token", e);
        }
        return jwt.serialize();
    }

    /** {@code nuevo_token_renovacion}: {@code secrets.token_urlsafe(48)} y su sha256. */
    public static String[] nuevoRenovacion() {
        byte[] azar = new byte[48];
        AZAR.nextBytes(azar);
        String token = Base64.getUrlEncoder().withoutPadding().encodeToString(azar);
        return new String[] {token, hash(token)};
    }

    /** {@code hash_token}: sha256 en hexadecimal del texto en UTF-8. */
    public static String hash(String token) {
        try {
            byte[] h = MessageDigest.getInstance("SHA-256").digest(token.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(h);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    private volatile NimbusJwtDecoder decodificador;

    /** Decodificador con la llave simetrica (se arma una vez; antes se comprueba el secreto). */
    private NimbusJwtDecoder decodificador() {
        byte[] llave = secreto();
        NimbusJwtDecoder d = decodificador;
        if (d == null) {
            d = NimbusJwtDecoder
                    .withSecretKey(new SecretKeySpec(llave, "HmacSHA256"))
                    .macAlgorithm(MacAlgorithm.HS256)
                    .jwtProcessorCustomizer(p -> p.setJWSTypeVerifier((tipo, contexto) -> { }))
                    .build();
            d.setJwtValidator(new ComoPyJwt());
            decodificador = d;
        }
        return d;
    }

    /** Lo que se lee de un token valido: usuario y sesion (en forma canonica). */
    public record Datos(String sub, String sesionId) {
    }

    /**
     * Valida firma, emisor y tiempos como {@code jwt.decode(..., algorithms=["HS256"], issuer=EMISOR,
     * options={"require": ["exp", "iat", "iss", "sub", "sid"]})} y el sid como UUID. Vacio → 401.
     * Si JWT_SECRETO no sirve, lanza IllegalStateException (500, como Python).
     */
    public Optional<Datos> validar(String token) {
        NimbusJwtDecoder decodificador = decodificador();
        Jwt jwt;
        try {
            jwt = decodificador.decode(token);
        } catch (JwtException | IllegalArgumentException e) {
            return Optional.empty();
        }
        Object sid = jwt.getClaims().get("sid");
        Optional<String> sesion = Py.uuid(textoPython(sid));
        return sesion.map(s -> new Datos((String) jwt.getClaims().get("sub"), s));
    }

    /** {@code str(valor)} de Python para los tipos que llegan de un JSON. */
    private static String textoPython(Object valor) {
        if (valor instanceof String s) {
            return s;
        }
        if (valor instanceof Boolean b) {
            return b ? "True" : "False";
        }
        return valor == null ? "None" : valor.toString();
    }

    /**
     * Reglas de PyJWT 2.15 (_validate_claims), con una sola diferencia admitida: V27 (CONTRATO-API-JAVA
     * v1.11). {@code iat} y {@code nbf} admiten hasta {@link #MARGEN_S} segundos en el futuro, por si el
     * reloj retrocede; {@code exp} sigue sin margen.
     */
    static final class ComoPyJwt implements OAuth2TokenValidator<Jwt> {
        /** Margen de V27 para iat y nbf, en segundos. Constante: no es configurable. */
        static final long MARGEN_S = 5;

        private static final OAuth2TokenValidatorResult FALLA =
                OAuth2TokenValidatorResult.failure(new OAuth2Error("invalid_token"));

        @Override
        public OAuth2TokenValidatorResult validate(Jwt jwt) {
            Map<String, Object> c = jwt.getClaims();
            for (String requerido : new String[] {"exp", "iat", "iss", "sub", "sid"}) {
                if (c.get(requerido) == null) {
                    return FALLA;
                }
            }
            long ahoraMs = Instant.now().toEpochMilli();
            double ahora = ahoraMs / 1000.0;
            Optional<Long> iat = segundos(c.get("iat"));
            if (iat.isEmpty()) {
                return FALLA;
            }
            if (iat.get() > ahora + MARGEN_S) {
                return FALLA;
            }
            if (c.containsKey("nbf")) {
                Optional<Long> nbf = segundos(c.get("nbf"));
                if (nbf.isEmpty()) {
                    return FALLA;
                }
                if (nbf.get() > ahora + MARGEN_S) {
                    return FALLA;
                }
            }
            Optional<Long> exp = segundos(c.get("exp"));
            if (exp.isEmpty()) {
                return FALLA;
            }
            if (exp.get() <= ahora) {
                return FALLA;
            }
            if (!(c.get("iss") instanceof String iss) || !iss.equals(EMISOR)) {
                return FALLA;
            }
            if (!(c.get("sub") instanceof String)) {
                return FALLA;
            }
            if (c.containsKey("jti") && !(c.get("jti") instanceof String)) {
                return FALLA;
            }
            return OAuth2TokenValidatorResult.success();
        }

        /** {@code int(valor)} de un instante o un numero. */
        static Optional<Long> segundos(Object valor) {
            if (valor instanceof Instant i) {
                return Optional.of(i.getEpochSecond());
            }
            if (valor instanceof Number n) {
                return Optional.of(new BigDecimal(n.toString()).longValue());
            }
            return Optional.empty();
        }
    }
}
