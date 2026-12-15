package pe.prototipo.movilbuscador.api.util;

import java.io.ByteArrayOutputStream;
import java.math.BigInteger;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CharsetDecoder;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.Locale;
import java.util.Optional;

/**
 * Equivalentes exactos de las funciones de Python que usa la API de referencia (CONTRATO-API-JAVA §1:
 * la referencia es Python en e0cc4f3). Cada metodo dice que funcion de Python copia.
 */
public final class Py {

    private static final BigInteger LIMITE_UUID = BigInteger.ONE.shiftLeft(128);
    private static final DateTimeFormatter SEGUNDOS = DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss", Locale.ROOT);

    private Py() {
    }

    /** {@code str.isspace()} para un punto de codigo. */
    public static boolean esEspacio(int cp) {
        return cp == 0x85 || Character.isWhitespace(cp) || Character.isSpaceChar(cp);
    }

    /** {@code str.strip()} sin argumentos (espacios de Unicode, como Python). */
    public static String strip(String s) {
        int inicio = 0;
        int fin = s.length();
        while (inicio < fin) {
            int cp = s.codePointAt(inicio);
            if (!esEspacio(cp)) {
                break;
            }
            inicio += Character.charCount(cp);
        }
        while (fin > inicio) {
            int cp = s.codePointBefore(fin);
            if (!esEspacio(cp)) {
                break;
            }
            fin -= Character.charCount(cp);
        }
        return s.substring(inicio, fin);
    }

    /** {@code len(str)}: puntos de codigo, no unidades UTF-16. */
    public static int len(String s) {
        return s.codePointCount(0, s.length());
    }

    /** {@code str.lower()}. */
    public static String lower(String s) {
        return s.toLowerCase(Locale.ROOT);
    }

    /** {@code str.upper()}. */
    public static String upper(String s) {
        return s.toUpperCase(Locale.ROOT);
    }

    /**
     * {@code str(uuid.UUID(valor))}: acepta las mismas formas que Python (con o sin guiones, con llaves,
     * {@code urn:uuid:}, mayusculas, y lo que acepta {@code int(x, 16)}) y devuelve la forma canonica.
     * Vacio si Python lanzaria ValueError.
     */
    public static Optional<String> uuid(String valor) {
        if (valor == null) {
            return Optional.empty();
        }
        String hex = valor.replace("urn:", "").replace("uuid:", "");
        hex = stripCaracteres(hex, "{}").replace("-", "");
        if (len(hex) != 32) {
            return Optional.empty();
        }
        Optional<BigInteger> numero = intBase16(hex);
        if (numero.isEmpty() || numero.get().signum() < 0 || numero.get().compareTo(LIMITE_UUID) >= 0) {
            return Optional.empty();
        }
        String h = String.format("%032x", numero.get());
        return Optional.of(h.substring(0, 8) + "-" + h.substring(8, 12) + "-" + h.substring(12, 16) + "-"
                + h.substring(16, 20) + "-" + h.substring(20));
    }

    /**
     * Hay un surrogado suelto (de un escape barra-u-D800 de {@code json.loads}). asyncpg no lo puede
     * codificar en UTF-8 y la escritura falla; el driver JDBC lo cambiaria por '?' sin avisar.
     */
    public static boolean surrogadoSuelto(String s) {
        if (s == null) {
            return false;
        }
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (Character.isHighSurrogate(c) && i + 1 < s.length() && Character.isLowSurrogate(s.charAt(i + 1))) {
                i++;
            } else if (Character.isSurrogate(c)) {
                return true;
            }
        }
        return false;
    }

    /** Lo que asyncpg no puede escribir: un surrogado suelto (UnicodeEncodeError). */
    public static void comoAsyncpg(String s) {
        if (surrogadoSuelto(s)) {
            throw new IllegalArgumentException("UnicodeEncodeError");
        }
    }

    /** {@code str.strip(chars)}. */
    public static String stripCaracteres(String s, String chars) {
        int inicio = 0;
        int fin = s.length();
        while (inicio < fin && chars.indexOf(s.charAt(inicio)) >= 0) {
            inicio++;
        }
        while (fin > inicio && chars.indexOf(s.charAt(fin - 1)) >= 0) {
            fin--;
        }
        return s.substring(inicio, fin);
    }

    /** {@code int(s, 16)}: espacios, signo, prefijo 0x y guiones bajos entre digitos. */
    static Optional<BigInteger> intBase16(String s) {
        return intBase(s, 16);
    }

    /** {@code int(s)} (base 10): espacios, signo y guiones bajos entre digitos. */
    public static Optional<BigInteger> intBase10(String s) {
        return intBase(s, 10);
    }

    private static Optional<BigInteger> intBase(String texto, int base) {
        String s = strip(texto);
        if (s.isEmpty()) {
            return Optional.empty();
        }
        int i = 0;
        boolean negativo = false;
        if (s.charAt(0) == '+' || s.charAt(0) == '-') {
            negativo = s.charAt(0) == '-';
            i = 1;
        }
        boolean guionPermitido = false;
        if (base == 16 && s.length() >= i + 2 && s.charAt(i) == '0' && (s.charAt(i + 1) == 'x' || s.charAt(i + 1) == 'X')) {
            i += 2;
            guionPermitido = true; // Python acepta "0x_ff"
        }
        StringBuilder digitos = new StringBuilder();
        boolean ultimoGuion = false;
        while (i < s.length()) {
            int cp = s.codePointAt(i);
            i += Character.charCount(cp);
            if (cp == '_') {
                if (ultimoGuion || (digitos.isEmpty() && !guionPermitido)) {
                    return Optional.empty();
                }
                ultimoGuion = true;
                continue;
            }
            int d = digito(cp, base);
            if (d < 0) {
                return Optional.empty();
            }
            digitos.append(Character.forDigit(d, base));
            ultimoGuion = false;
        }
        if (digitos.isEmpty() || ultimoGuion) {
            return Optional.empty();
        }
        BigInteger n = new BigInteger(digitos.toString(), base);
        return Optional.of(negativo ? n.negate() : n);
    }

    private static int digito(int cp, int base) {
        if (cp >= '0' && cp <= '9') {
            return cp - '0';
        }
        if (base == 16 && cp >= 'a' && cp <= 'f') {
            return cp - 'a' + 10;
        }
        if (base == 16 && cp >= 'A' && cp <= 'F') {
            return cp - 'A' + 10;
        }
        if (Character.getType(cp) == Character.DECIMAL_DIGIT_NUMBER) {
            return Character.digit(cp, 10);
        }
        return -1;
    }

    /** {@code float(s)} para los valores de configuracion. Lanza NumberFormatException como Python ValueError. */
    public static double flotante(String texto) {
        String s = strip(texto);
        String sinSigno = s.startsWith("+") || s.startsWith("-") ? s.substring(1) : s;
        String minus = sinSigno.toLowerCase(Locale.ROOT);
        if (minus.equals("inf") || minus.equals("infinity")) {
            return s.startsWith("-") ? Double.NEGATIVE_INFINITY : Double.POSITIVE_INFINITY;
        }
        if (minus.equals("nan")) {
            return Double.NaN;
        }
        if (!s.matches("[+-]?((\\d(_?\\d)*)(\\.(\\d(_?\\d)*)?)?|\\.\\d(_?\\d)*)([eE][+-]?\\d(_?\\d)*)?")) {
            throw new NumberFormatException("no es un numero");
        }
        return Double.parseDouble(s.replace("_", ""));
    }

    /** {@code int(s)}. Lanza NumberFormatException como Python ValueError. */
    public static long entero(String texto) {
        return intBase10(texto).orElseThrow(() -> new NumberFormatException("no es un entero")).longValueExact();
    }

    /** {@code dt.astimezone(UTC).isoformat()}: microsegundos solo si no son cero, zona +00:00. */
    public static String isoformat(OffsetDateTime fecha) {
        OffsetDateTime utc = fecha.withOffsetSameInstant(ZoneOffset.UTC);
        String base = SEGUNDOS.format(utc);
        int micro = utc.getNano() / 1000;
        if (micro != 0) {
            base += String.format(Locale.ROOT, ".%06d", micro);
        }
        return base + "+00:00";
    }

    /** {@code dt.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")}. */
    public static String isoSegundosZ(OffsetDateTime fecha) {
        return SEGUNDOS.format(fecha.withOffsetSameInstant(ZoneOffset.UTC)) + "Z";
    }

    /** {@code dt.astimezone(UTC).isoformat().replace("+00:00", "Z")}. */
    public static String isoZ(OffsetDateTime fecha) {
        String iso = isoformat(fecha);
        return iso.substring(0, iso.length() - "+00:00".length()) + "Z";
    }

    /**
     * {@code urllib.parse.unquote(s)}: decodifica %XX como UTF-8; una secuencia invalida queda tal cual y
     * los bytes que no son UTF-8 valido se reemplazan por U+FFFD (errors="replace").
     */
    public static String unquote(String s) {
        if (s.indexOf('%') < 0) {
            return s;
        }
        StringBuilder salida = new StringBuilder();
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        int i = 0;
        while (i < s.length()) {
            char c = s.charAt(i);
            if (c == '%' && i + 2 < s.length() && esHex(s.charAt(i + 1)) && esHex(s.charAt(i + 2))) {
                bytes.write(Integer.parseInt(s.substring(i + 1, i + 3), 16));
                i += 3;
                continue;
            }
            if (bytes.size() > 0) {
                salida.append(utf8Reemplazo(bytes.toByteArray()));
                bytes.reset();
            }
            salida.append(c);
            i++;
        }
        if (bytes.size() > 0) {
            salida.append(utf8Reemplazo(bytes.toByteArray()));
        }
        return salida.toString();
    }

    private static boolean esHex(char c) {
        return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F');
    }

    /**
     * {@code bytes.decode("utf-8", "replace")} de CPython: un U+FFFD por cada "subparte maxima" mal
     * formada (Unicode, tabla 3-7). El decodificador de Java junta en un solo U+FFFD algunas secuencias
     * que Python cuenta aparte (p. ej. ED A0 80, un surrogado codificado: Python da tres).
     */
    public static String utf8Reemplazo(byte[] b) {
        StringBuilder sb = new StringBuilder(b.length);
        int i = 0;
        while (i < b.length) {
            int c = b[i] & 0xFF;
            if (c < 0x80) {
                sb.append((char) c);
                i++;
                continue;
            }
            int largo;
            int min2 = 0x80;
            int max2 = 0xBF;
            if (c >= 0xC2 && c <= 0xDF) {
                largo = 2;
            } else if (c >= 0xE0 && c <= 0xEF) {
                largo = 3;
                if (c == 0xE0) {
                    min2 = 0xA0;
                } else if (c == 0xED) {
                    max2 = 0x9F;
                }
            } else if (c >= 0xF0 && c <= 0xF4) {
                largo = 4;
                if (c == 0xF0) {
                    min2 = 0x90;
                } else if (c == 0xF4) {
                    max2 = 0x8F;
                }
            } else {
                sb.append('�');
                i++;
                continue;
            }
            int cp = c & (largo == 2 ? 0x1F : largo == 3 ? 0x0F : 0x07);
            int j = 1;
            boolean bien = true;
            for (; j < largo; j++) {
                if (i + j >= b.length) {
                    bien = false;
                    break;
                }
                int d = b[i + j] & 0xFF;
                int lo = j == 1 ? min2 : 0x80;
                int hi = j == 1 ? max2 : 0xBF;
                if (d < lo || d > hi) {
                    bien = false;
                    break;
                }
                cp = (cp << 6) | (d & 0x3F);
            }
            if (bien) {
                sb.appendCodePoint(cp);
                i += largo;
            } else {
                sb.append('�');
                i += j; // el lider y las continuaciones validas forman una sola subparte
            }
        }
        return sb.toString();
    }

    /** Decodificacion estricta; vacio si los bytes no son validos en ese juego de caracteres. */
    public static Optional<String> decodificarEstricto(byte[] datos, int desde, java.nio.charset.Charset juego) {
        CharsetDecoder decodificador = juego.newDecoder()
                .onMalformedInput(CodingErrorAction.REPORT)
                .onUnmappableCharacter(CodingErrorAction.REPORT);
        try {
            return Optional.of(decodificador.decode(ByteBuffer.wrap(datos, desde, datos.length - desde)).toString());
        } catch (CharacterCodingException e) {
            return Optional.empty();
        }
    }

    /**
     * Un {@code int} de pydantic 2.14 en modo laxo desde texto: espacios alrededor, signo, ceros a la
     * izquierda, guiones bajos entre digitos y una parte decimal hecha solo de ceros ("5.0").
     */
    public static Optional<BigInteger> enteroPydantic(String texto) {
        String t = strip(texto);
        java.util.regex.Matcher m = java.util.regex.Pattern
                .compile("([+-]?)([0-9]+(?:_[0-9]+)*)(?:[.](0+))?").matcher(t);
        if (!m.matches()) {
            return Optional.empty();
        }
        BigInteger v = new BigInteger(m.group(2).replace("_", ""));
        return Optional.of(m.group(1).equals("-") ? v.negate() : v);
    }

    /** {@code repr(float)} de Python (lo que escribe json.dumps para un float). */
    public static String reprFloat(double d) {
        if (Double.isNaN(d) || Double.isInfinite(d)) {
            throw new IllegalArgumentException("JSON sin NaN ni Infinity (allow_nan=False)");
        }
        if (d == 0) {
            return (1 / d < 0) ? "-0.0" : "0.0";
        }
        // Los digitos mas cortos que vuelven al mismo double, como repr: el redondeo mas cercano con
        // 1, 2, ... 17 digitos.
        java.math.BigDecimal exacto = new java.math.BigDecimal(d);
        java.math.BigDecimal bd = exacto;
        for (int p = 1; p <= 17; p++) {
            java.math.BigDecimal r = exacto.round(new java.math.MathContext(p, java.math.RoundingMode.HALF_EVEN));
            if (r.doubleValue() == d) {
                bd = r;
                break;
            }
        }
        bd = bd.stripTrailingZeros();
        String signo = bd.signum() < 0 ? "-" : "";
        String digitos = bd.unscaledValue().abs().toString();
        int punto = digitos.length() - bd.scale(); // valor = 0.digitos x 10^punto
        if (punto > 16 || punto < -3) {
            String mantisa = digitos.length() > 1 ? digitos.charAt(0) + "." + digitos.substring(1) : digitos;
            int exp = punto - 1;
            return signo + mantisa + "e" + (exp < 0 ? "-" : "+") + String.format(Locale.ROOT, "%02d", Math.abs(exp));
        }
        if (punto <= 0) {
            return signo + "0." + "0".repeat(-punto) + digitos;
        }
        if (punto >= digitos.length()) {
            return signo + digitos + "0".repeat(punto - digitos.length()) + ".0";
        }
        return signo + digitos.substring(0, punto) + "." + digitos.substring(punto);
    }
}
