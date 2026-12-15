package pe.prototipo.movilbuscador.api.util;

import java.math.BigInteger;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * Lo que hace Python 3.12 (Unicode 15.0, el mismo que Java 21) con textos que vienen de afuera.
 *
 * <ul>
 *   <li>{@link #isdigit} y {@link #entero}: {@code s.isdigit()} y {@code int(s)} para un parametro de
 *       camino (p. ej. el {@code orden} de una referencia). Un caracter con valor de digito pero no
 *       decimal (superindices, circulados...) pasa {@code isdigit} y hace fallar {@code int}.</li>
 *   <li>{@link #str}: {@code str(x)} de un valor salido de {@code json.loads} (lo que pone una
 *       f-string), con {@code repr} dentro de listas y diccionarios.</li>
 * </ul>
 */
public final class PyTexto {

    // Code points con isdigit() y sin isdecimal() en Python 3.12 (generado en la imagen de la API en
    // Python; ver services/api-java/diferencial/README.md en la etiqueta api-python-referencia).
    private static final int[][] DIGITOS_NO_DECIMALES = {
        {0xB2, 0xB3}, {0xB9, 0xB9}, {0x1369, 0x1371}, {0x19DA, 0x19DA}, {0x2070, 0x2070}, {0x2074, 0x2079},
        {0x2080, 0x2089}, {0x2460, 0x2468}, {0x2474, 0x247C}, {0x2488, 0x2490}, {0x24EA, 0x24EA},
        {0x24F5, 0x24FD}, {0x24FF, 0x24FF}, {0x2776, 0x277E}, {0x2780, 0x2788}, {0x278A, 0x2792},
        {0x10A40, 0x10A43}, {0x10E60, 0x10E68}, {0x11052, 0x1105A}, {0x1F100, 0x1F10A},
    };

    private PyTexto() {
    }

    private static boolean decimal(int cp) {
        return Character.getType(cp) == Character.DECIMAL_DIGIT_NUMBER;
    }

    private static boolean digitoNoDecimal(int cp) {
        for (int[] r : DIGITOS_NO_DECIMALES) {
            if (cp >= r[0] && cp <= r[1]) {
                return true;
            }
        }
        return false;
    }

    /** {@code s.isdigit()}: no vacio y todo digito (decimal o no). */
    public static boolean isdigit(String s) {
        return !s.isEmpty() && s.codePoints().allMatch(cp -> decimal(cp) || digitoNoDecimal(cp));
    }

    /**
     * {@code int(s)} para un texto que ya paso {@link #isdigit}: vacio si Python lanzaria ValueError
     * (algun digito no decimal).
     */
    public static Optional<BigInteger> entero(String s) {
        if (s.codePointCount(0, s.length()) > 4300) {
            return Optional.empty(); // tope de conversion de Python 3.12
        }
        StringBuilder ascii = new StringBuilder();
        for (int cp : s.codePoints().toArray()) {
            if (!decimal(cp)) {
                return Optional.empty();
            }
            ascii.append((char) ('0' + Character.digit(cp, 10)));
        }
        return Optional.of(new BigInteger(ascii.toString()));
    }

    /** {@code str(x)} de un valor de {@link JsonPython}. */
    public static String str(Object x) {
        return x instanceof String s ? s : repr(x);
    }

    /** {@code repr(x)} de un valor de {@link JsonPython}. */
    public static String repr(Object x) {
        if (x == JsonPython.NULO) {
            return "None";
        }
        if (x instanceof Boolean b) {
            return b ? "True" : "False";
        }
        if (x instanceof BigInteger i) {
            return i.toString();
        }
        if (x instanceof Double d) {
            if (d.isNaN()) {
                return "nan";
            }
            if (d.isInfinite()) {
                return d > 0 ? "inf" : "-inf";
            }
            return Py.reprFloat(d);
        }
        if (x instanceof String s) {
            return reprTexto(s);
        }
        if (x instanceof List<?> l) {
            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i < l.size(); i++) {
                sb.append(i > 0 ? ", " : "").append(repr(l.get(i)));
            }
            return sb.append(']').toString();
        }
        if (x instanceof Map<?, ?> m) {
            StringBuilder sb = new StringBuilder("{");
            boolean primero = true;
            for (Map.Entry<?, ?> e : m.entrySet()) {
                sb.append(primero ? "" : ", ").append(repr(e.getKey())).append(": ").append(repr(e.getValue()));
                primero = false;
            }
            return sb.append('}').toString();
        }
        throw new IllegalArgumentException("valor JSON desconocido");
    }

    /** {@code repr(str)}: comillas simples salvo que haya ' y no ", y escapes de lo no imprimible. */
    static String reprTexto(String s) {
        char comilla = s.indexOf('\'') >= 0 && s.indexOf('"') < 0 ? '"' : '\'';
        StringBuilder sb = new StringBuilder().append(comilla);
        int i = 0;
        while (i < s.length()) {
            int cp = s.codePointAt(i);
            i += Character.charCount(cp);
            if (cp == comilla || cp == '\\') {
                sb.append('\\').appendCodePoint(cp);
            } else if (cp == '\t') {
                sb.append("\\t");
            } else if (cp == '\n') {
                sb.append("\\n");
            } else if (cp == '\r') {
                sb.append("\\r");
            } else if (cp < 0x20 || cp == 0x7F) {
                sb.append(String.format("\\x%02x", cp));
            } else if (cp < 0x7F || imprimible(cp)) {
                sb.appendCodePoint(cp);
            } else if (cp <= 0xFF) {
                sb.append(String.format("\\x%02x", cp));
            } else if (cp <= 0xFFFF) {
                sb.append(String.format("\\u%04x", cp));
            } else {
                sb.append(String.format("\\U%08x", cp));
            }
        }
        return sb.append(comilla).toString();
    }

    /** {@code str.isprintable()} de un caracter: ni Cc, Cf, Cs, Co, Cn, Zl, Zp ni Zs (salvo el espacio). */
    static boolean imprimible(int cp) {
        if (cp == ' ') {
            return true;
        }
        return switch (Character.getType(cp)) {
            case Character.CONTROL, Character.FORMAT, Character.SURROGATE, Character.PRIVATE_USE,
                    Character.UNASSIGNED, Character.LINE_SEPARATOR, Character.PARAGRAPH_SEPARATOR,
                    Character.SPACE_SEPARATOR -> false;
            default -> true;
        };
    }
}
