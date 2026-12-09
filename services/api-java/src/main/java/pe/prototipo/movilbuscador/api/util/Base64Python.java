package pe.prototipo.movilbuscador.api.util;

import java.io.ByteArrayOutputStream;
import java.util.Optional;

/**
 * {@code base64.urlsafe_b64decode(texto)} de Python 3.12: no es estricto (como
 * {@code binascii.a2b_base64(..., strict_mode=False)}). Los caracteres que no son del alfabeto se
 * saltan, {@code -_} y {@code +/} valen igual, y el relleno corta la lectura. Vacio = error
 * (binascii.Error o ValueError, que la bitacora responde con 422).
 */
public final class Base64Python {

    private static final String ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

    private Base64Python() {
    }

    public static Optional<byte[]> urlsafe(String texto) {
        ByteArrayOutputStream salida = new ByteArrayOutputStream();
        int cuarteto = 0;
        int resto = 0;
        int rellenos = 0;
        for (int i = 0; i < texto.length(); i++) {
            char c = texto.charAt(i);
            if (c > 0x7F) {
                return Optional.empty(); // "string argument should contain only ASCII characters"
            }
            if (c == '-') {
                c = '+';
            } else if (c == '_') {
                c = '/';
            }
            if (c == '=') {
                if (cuarteto >= 2 && cuarteto + ++rellenos >= 4) {
                    return Optional.of(salida.toByteArray());
                }
                continue;
            }
            int v = ALFABETO.indexOf(c);
            if (v < 0) {
                continue;
            }
            rellenos = 0;
            switch (cuarteto) {
                case 0 -> {
                    cuarteto = 1;
                    resto = v;
                }
                case 1 -> {
                    cuarteto = 2;
                    salida.write((resto << 2) | (v >> 4));
                    resto = v & 0x0F;
                }
                case 2 -> {
                    cuarteto = 3;
                    salida.write((resto << 4) | (v >> 2));
                    resto = v & 0x03;
                }
                default -> {
                    cuarteto = 0;
                    salida.write((resto << 6) | v);
                    resto = 0;
                }
            }
        }
        if (cuarteto != 0) {
            return Optional.empty(); // "Incorrect padding" o "1 more than a multiple of 4"
        }
        return Optional.of(salida.toByteArray());
    }
}
