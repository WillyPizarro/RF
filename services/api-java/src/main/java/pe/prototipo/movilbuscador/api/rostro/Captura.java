package pe.prototipo.movilbuscador.api.rostro;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.Base64;
import java.util.regex.Pattern;

import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

import org.springframework.stereotype.Component;

import pe.prototipo.movilbuscador.api.config.Config;

/**
 * Cifrado de la captura de un candidato ({@code app/captura.py}; ADR-0008, CONTRATO-API-JAVA §3.3).
 *
 * <ul>
 *   <li>AES-256-GCM con CAPTURA_LLAVE: base64 estandar estricto ({@code b64decode(validate=True)},
 *       que en Python 3.12 es {@code strict_mode}) de 32 bytes. La unica forma que cumple es 43
 *       caracteres del alfabeto y un {@code =}. Si no, {@link LlaveNoDisponible}.</li>
 *   <li>Nonce de 12 bytes aleatorios; {@code imagen_cifrada} = texto cifrado + etiqueta de 16 bytes,
 *       como {@code AESGCM.encrypt}.</li>
 *   <li>Dato asociado: el {@code consulta_id} en su forma canonica, como texto UTF-8.</li>
 * </ul>
 * La llave se lee en cada uso, como en Python, y nunca se imprime.
 */
@Component
public class Captura {

    private static final Pattern LLAVE = Pattern.compile("[A-Za-z0-9+/]{43}=");
    private static final SecureRandom AZAR = new SecureRandom();

    /** CAPTURA_LLAVE falta o no es una llave AES de 32 bytes en base64. */
    public static final class LlaveNoDisponible extends RuntimeException {
        LlaveNoDisponible() {
            super("llave no disponible", null, false, false);
        }
    }

    public record Cifrada(byte[] imagen, byte[] nonce) {
    }

    private final Config config;

    public Captura(Config config) {
        this.config = config;
    }

    private SecretKeySpec llave() {
        String texto = config.capturaLlave();
        if (!LLAVE.matcher(texto).matches()) {
            throw new LlaveNoDisponible();
        }
        return new SecretKeySpec(Base64.getDecoder().decode(texto), "AES");
    }

    public Cifrada cifrar(byte[] recorte, String consultaId) {
        SecretKeySpec llave = llave();
        byte[] nonce = new byte[12];
        AZAR.nextBytes(nonce);
        try {
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.ENCRYPT_MODE, llave, new GCMParameterSpec(128, nonce));
            c.updateAAD(consultaId.getBytes(StandardCharsets.UTF_8));
            return new Cifrada(c.doFinal(recorte), nonce);
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("cifrado", e);
        }
    }

    /** Para la vista del revisor (HU-06). Una etiqueta que no calza lanza (Python: InvalidTag). */
    public byte[] descifrar(byte[] imagenCifrada, byte[] nonce, String consultaId) {
        SecretKeySpec llave = llave();
        try {
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.DECRYPT_MODE, llave, new GCMParameterSpec(128, nonce));
            c.updateAAD(consultaId.getBytes(StandardCharsets.UTF_8));
            return c.doFinal(imagenCifrada);
        } catch (GeneralSecurityException | IllegalArgumentException e) {
            throw new IllegalStateException("descifrado", e);
        }
    }
}
