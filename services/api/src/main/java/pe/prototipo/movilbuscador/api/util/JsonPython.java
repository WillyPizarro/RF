package pe.prototipo.movilbuscador.api.util;

import java.math.BigDecimal;
import java.math.BigInteger;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * Lector de JSON con la gramatica de {@code json.loads} de Python (CONTRATO-API-JAVA V1, V8 y V21):
 *
 * <ul>
 *   <li>acepta {@code NaN}, {@code Infinity} y {@code -Infinity} (y nada mas fuera del estandar);</li>
 *   <li>con claves repetidas gana la ultima, en la posicion de la primera (como un dict);</li>
 *   <li>rechaza basura al final y caracteres de control sin escapar en los textos;</li>
 *   <li>con bytes, detecta la codificacion como {@code json.detect_encoding} (UTF-8 con o sin BOM,
 *       UTF-16 y UTF-32).</li>
 * </ul>
 *
 * Valores: {@link Map} (LinkedHashMap), {@link List}, {@link String}, {@link BigInteger},
 * {@link Double}, {@link Boolean} y {@link #NULO}.
 */
public final class JsonPython {

    /** El null de JSON (para distinguirlo de una clave ausente). */
    public static final Object NULO = new Object() {
        @Override
        public String toString() {
            return "None";
        }
    };

    /** JSON con error de sintaxis ({@code json.JSONDecodeError}). */
    public static final class ErrorSintaxis extends Exception {
        ErrorSintaxis(String mensaje) {
            super(mensaje, null, false, false);
        }
    }

    /** Bytes que no se pueden decodificar ({@code UnicodeDecodeError}). */
    public static final class ErrorCodificacion extends Exception {
        ErrorCodificacion() {
            super("codificacion", null, false, false);
        }
    }

    /**
     * {@code int} de mas de 4300 digitos: {@code json.loads} lanza ValueError (no JSONDecodeError) por
     * el tope de conversion de Python 3.12. jiter no tiene ese tope.
     */
    public static final class ErrorValor extends RuntimeException {
        ErrorValor() {
            super("entero de mas de 4300 digitos", null, false, false);
        }
    }

    /**
     * Anidamiento mas profundo que el tope de recursion de C de Python 3.12 ({@code RecursionError}),
     * que nadie atrapa: 500. En modo jiter es un error de sintaxis (jiter tiene su propio tope).
     */
    public static final class ErrorProfundidad extends RuntimeException {
        ErrorProfundidad() {
            super("anidamiento demasiado profundo", null, false, false);
        }
    }

    /** Mayor profundidad que acepta {@code json.loads} dentro de la API en Python (uvicorn), medida: ver informe. */
    static final int LIMITE_PROFUNDIDAD = 9986;
    private static final int LIMITE_DIGITOS = 4300;
    private static final int JIT_PROFUNDIDAD = 200;

    private final String texto;
    private final boolean comoJiter;
    private int pos;
    private int profundidad;

    private JsonPython(String texto, boolean comoJiter) {
        this.texto = texto;
        this.comoJiter = comoJiter;
    }

    /**
     * Lectura como {@code model_validate_json} de pydantic 2.14 (jiter): solo UTF-8 valido, sin BOM,
     * y un escape de un surrogado suelto (barra, u, D800) es un error. Lo demas igual que {@link #leer(byte[])} (NaN e
     * Infinity se aceptan, la ultima clave repetida gana).
     */
    public static Object leerComoPydantic(byte[] datos) throws ErrorSintaxis {
        Optional<String> texto = Py.decodificarEstricto(datos, 0, StandardCharsets.UTF_8);
        if (texto.isEmpty()) {
            throw new ErrorSintaxis("no es UTF-8");
        }
        return leer(texto.get(), true);
    }

    /** {@code json.loads(bytes)}. */
    public static Object leer(byte[] datos) throws ErrorSintaxis, ErrorCodificacion {
        String codificacion = detectarCodificacion(datos);
        int desde = 0;
        Charset juego;
        switch (codificacion) {
            case "utf-8-sig" -> {
                juego = StandardCharsets.UTF_8;
                desde = 3;
            }
            case "utf-16" -> juego = StandardCharsets.UTF_16;
            case "utf-16-be" -> juego = StandardCharsets.UTF_16BE;
            case "utf-16-le" -> juego = StandardCharsets.UTF_16LE;
            case "utf-32" -> juego = Charset.forName("UTF-32");
            case "utf-32-be" -> juego = Charset.forName("UTF-32BE");
            case "utf-32-le" -> juego = Charset.forName("UTF-32LE");
            default -> juego = StandardCharsets.UTF_8;
        }
        Optional<String> texto = Py.decodificarEstricto(datos, desde, juego);
        if (texto.isEmpty()) {
            throw new ErrorCodificacion();
        }
        return leer(texto.get());
    }

    /** {@code json.loads(str)}. */
    public static Object leer(String texto) throws ErrorSintaxis {
        return leer(texto, false);
    }

    private static Object leer(String texto, boolean comoJiter) throws ErrorSintaxis {
        if (muyAnidado(texto)) {
            return enPilaGrande(texto, comoJiter);
        }
        return leerAqui(texto, comoJiter);
    }

    /** Con miles de niveles la recursion necesita mas pila que la de un hilo de Tomcat. */
    private static boolean muyAnidado(String texto) {
        int abiertos = 0;
        for (int i = 0; i < texto.length(); i++) {
            char c = texto.charAt(i);
            if ((c == '[' || c == '{') && ++abiertos > 500) {
                return true;
            }
        }
        return false;
    }

    private static Object enPilaGrande(String texto, boolean comoJiter) throws ErrorSintaxis {
        Object[] salida = new Object[1];
        Throwable[] falla = new Throwable[1];
        Thread hilo = new Thread(null, () -> {
            try {
                salida[0] = leerAqui(texto, comoJiter);
            } catch (Throwable t) {
                falla[0] = t;
            }
        }, "json-profundo", 64L * 1024 * 1024);
        hilo.start();
        try {
            hilo.join();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("interrumpido", e);
        }
        if (falla[0] instanceof ErrorSintaxis e) {
            throw e;
        }
        if (falla[0] instanceof RuntimeException e) {
            throw e;
        }
        if (falla[0] != null) {
            throw new IllegalStateException(falla[0]);
        }
        return salida[0];
    }

    private static Object leerAqui(String texto, boolean comoJiter) throws ErrorSintaxis {
        if (texto.startsWith("﻿")) {
            throw new ErrorSintaxis("BOM");
        }
        JsonPython lector = new JsonPython(texto, comoJiter);
        lector.espacios();
        Object valor = lector.valor();
        lector.espacios();
        if (lector.pos != texto.length()) {
            throw new ErrorSintaxis("datos de mas");
        }
        return valor;
    }

    /** {@code json.detect_encoding}. */
    static String detectarCodificacion(byte[] b) {
        if (empieza(b, 0x00, 0x00, 0xFE, 0xFF) || empieza(b, 0xFF, 0xFE, 0x00, 0x00)) {
            return "utf-32";
        }
        if (empieza(b, 0xFE, 0xFF) || empieza(b, 0xFF, 0xFE)) {
            return "utf-16";
        }
        if (empieza(b, 0xEF, 0xBB, 0xBF)) {
            return "utf-8-sig";
        }
        if (b.length >= 4) {
            if (b[0] == 0) {
                return b[1] != 0 ? "utf-16-be" : "utf-32-be";
            }
            if (b[1] == 0) {
                return (b[2] != 0 || b[3] != 0) ? "utf-16-le" : "utf-32-le";
            }
        } else if (b.length == 2) {
            if (b[0] == 0) {
                return "utf-16-be";
            }
            if (b[1] == 0) {
                return "utf-16-le";
            }
        }
        return "utf-8";
    }

    private static boolean empieza(byte[] b, int... prefijo) {
        if (b.length < prefijo.length) {
            return false;
        }
        for (int i = 0; i < prefijo.length; i++) {
            if ((b[i] & 0xFF) != prefijo[i]) {
                return false;
            }
        }
        return true;
    }

    private void espacios() {
        while (pos < texto.length()) {
            char c = texto.charAt(pos);
            if (c == ' ' || c == '\t' || c == '\n' || c == '\r') {
                pos++;
            } else {
                break;
            }
        }
    }

    private Object valor() throws ErrorSintaxis {
        if (pos >= texto.length()) {
            throw new ErrorSintaxis("se esperaba un valor");
        }
        char c = texto.charAt(pos);
        switch (c) {
            case '{':
                return objeto();
            case '[':
                return lista();
            case '"':
                pos++;
                return cadena();
            default:
                break;
        }
        if (texto.startsWith("null", pos)) {
            pos += 4;
            return NULO;
        }
        if (texto.startsWith("true", pos)) {
            pos += 4;
            return Boolean.TRUE;
        }
        if (texto.startsWith("false", pos)) {
            pos += 5;
            return Boolean.FALSE;
        }
        if (texto.startsWith("NaN", pos)) {
            pos += 3;
            return Double.NaN;
        }
        if (texto.startsWith("Infinity", pos)) {
            pos += 8;
            return Double.POSITIVE_INFINITY;
        }
        if (texto.startsWith("-Infinity", pos)) {
            pos += 9;
            return Double.NEGATIVE_INFINITY;
        }
        return numero();
    }

    private Object numero() throws ErrorSintaxis {
        int inicio = pos;
        if (pos < texto.length() && texto.charAt(pos) == '-') {
            pos++;
        }
        if (pos >= texto.length()) {
            throw new ErrorSintaxis("se esperaba un valor");
        }
        char c = texto.charAt(pos);
        if (c == '0') {
            pos++;
        } else if (c >= '1' && c <= '9') {
            while (pos < texto.length() && Character.isDigit(texto.charAt(pos)) && texto.charAt(pos) <= '9') {
                pos++;
            }
        } else {
            throw new ErrorSintaxis("se esperaba un valor");
        }
        boolean real = false;
        if (pos + 1 < texto.length() && texto.charAt(pos) == '.' && esDigito(texto.charAt(pos + 1))) {
            real = true;
            pos++;
            while (pos < texto.length() && esDigito(texto.charAt(pos))) {
                pos++;
            }
        }
        if (pos < texto.length() && (texto.charAt(pos) == 'e' || texto.charAt(pos) == 'E')) {
            int marca = pos;
            int p = pos + 1;
            if (p < texto.length() && (texto.charAt(p) == '+' || texto.charAt(p) == '-')) {
                p++;
            }
            if (p < texto.length() && esDigito(texto.charAt(p))) {
                while (p < texto.length() && esDigito(texto.charAt(p))) {
                    p++;
                }
                real = true;
                pos = p;
            } else {
                pos = marca; // como el regex de Python: el exponente incompleto no es parte del numero
            }
        }
        String literal = texto.substring(inicio, pos);
        if (real) {
            double d = new BigDecimal(literal).doubleValue();
            // BigDecimal no tiene cero negativo; float("-0.0") si (y "-1e-400" tambien da -0.0).
            return d == 0 && literal.startsWith("-") ? -0.0 : d;
        }
        if (!comoJiter && literal.length() - (literal.startsWith("-") ? 1 : 0) > LIMITE_DIGITOS) {
            throw new ErrorValor();
        }
        return new BigInteger(literal);
    }

    private static boolean esDigito(char c) {
        return c >= '0' && c <= '9';
    }

    private String cadena() throws ErrorSintaxis {
        StringBuilder sb = new StringBuilder();
        while (true) {
            if (pos >= texto.length()) {
                throw new ErrorSintaxis("texto sin cerrar");
            }
            char c = texto.charAt(pos++);
            if (c == '"') {
                return sb.toString();
            }
            if (c < 0x20) {
                throw new ErrorSintaxis("caracter de control");
            }
            if (c != '\\') {
                sb.append(c);
                continue;
            }
            if (pos >= texto.length()) {
                throw new ErrorSintaxis("texto sin cerrar");
            }
            char e = texto.charAt(pos++);
            switch (e) {
                case '"' -> sb.append('"');
                case '\\' -> sb.append('\\');
                case '/' -> sb.append('/');
                case 'b' -> sb.append('\b');
                case 'f' -> sb.append('\f');
                case 'n' -> sb.append('\n');
                case 'r' -> sb.append('\r');
                case 't' -> sb.append('\t');
                case 'u' -> {
                    char alto = hex4();
                    if (Character.isHighSurrogate(alto) && texto.startsWith("\\u", pos)) {
                        int marca = pos;
                        pos += 2;
                        char bajo = hex4();
                        if (Character.isLowSurrogate(bajo)) {
                            sb.append(alto).append(bajo);
                        } else {
                            pos = marca;
                            sb.append(suelto(alto));
                        }
                    } else {
                        sb.append(Character.isSurrogate(alto) ? suelto(alto) : alto);
                    }
                }
                default -> throw new ErrorSintaxis("escape invalido");
            }
        }
    }

    /** Surrogado suelto: json.loads lo acepta; jiter no. */
    private char suelto(char c) throws ErrorSintaxis {
        if (comoJiter) {
            throw new ErrorSintaxis("surrogado suelto");
        }
        return c;
    }

    private char hex4() throws ErrorSintaxis {
        if (pos + 4 > texto.length()) {
            throw new ErrorSintaxis("escape \\u invalido");
        }
        int v = 0;
        for (int i = 0; i < 4; i++) {
            int d = Character.digit(texto.charAt(pos + i), 16);
            char c = texto.charAt(pos + i);
            if (d < 0 || !((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f') || (c >= 'A' && c <= 'F'))) {
                throw new ErrorSintaxis("escape \\u invalido");
            }
            v = v * 16 + d;
        }
        pos += 4;
        return (char) v;
    }

    private void entrar() throws ErrorSintaxis {
        profundidad++;
        if (comoJiter && profundidad > JIT_PROFUNDIDAD) {
            throw new ErrorSintaxis("recursion");
        }
        if (!comoJiter && profundidad > LIMITE_PROFUNDIDAD) {
            throw new ErrorProfundidad();
        }
    }

    private Map<String, Object> objeto() throws ErrorSintaxis {
        entrar();
        Map<String, Object> m = objetoAdentro();
        profundidad--;
        return m;
    }

    private List<Object> lista() throws ErrorSintaxis {
        entrar();
        List<Object> l = listaAdentro();
        profundidad--;
        return l;
    }

    private Map<String, Object> objetoAdentro() throws ErrorSintaxis {
        pos++; // {
        Map<String, Object> mapa = new LinkedHashMap<>();
        espacios();
        if (pos < texto.length() && texto.charAt(pos) == '}') {
            pos++;
            return mapa;
        }
        while (true) {
            if (pos >= texto.length() || texto.charAt(pos) != '"') {
                throw new ErrorSintaxis("se esperaba una clave");
            }
            pos++;
            String clave = cadena();
            espacios();
            if (pos >= texto.length() || texto.charAt(pos) != ':') {
                throw new ErrorSintaxis("se esperaba ':'");
            }
            pos++;
            espacios();
            Object v = valor();
            mapa.put(clave, v);
            espacios();
            if (pos < texto.length() && texto.charAt(pos) == ',') {
                pos++;
                espacios();
                continue;
            }
            if (pos < texto.length() && texto.charAt(pos) == '}') {
                pos++;
                return mapa;
            }
            throw new ErrorSintaxis("se esperaba ',' o '}'");
        }
    }

    private List<Object> listaAdentro() throws ErrorSintaxis {
        pos++; // [
        List<Object> lista = new ArrayList<>();
        espacios();
        if (pos < texto.length() && texto.charAt(pos) == ']') {
            pos++;
            return lista;
        }
        while (true) {
            lista.add(valor());
            espacios();
            if (pos < texto.length() && texto.charAt(pos) == ',') {
                pos++;
                espacios();
                continue;
            }
            if (pos < texto.length() && texto.charAt(pos) == ']') {
                pos++;
                return lista;
            }
            throw new ErrorSintaxis("se esperaba ',' o ']'");
        }
    }
}
