package pe.prototipo.movilbuscador.api.rostro;

import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import pe.prototipo.movilbuscador.api.util.Py;

/**
 * {@code _partes} de {@code app/rostro.py}: el multipart se lee en memoria, sin el del servlet (R6).
 *
 * <ul>
 *   <li>Content-Type que no empieza con {@code multipart/form-data} o sin {@code boundary}: sin partes
 *       (R2).</li>
 *   <li>El cuerpo se corta por {@code --boundary}; se descarta lo anterior al primero y se termina en
 *       el que sigue con {@code --}. Cada trozo pierde un CRLF al principio y otro al final; las
 *       cabeceras van hasta el primer CRLF CRLF.</li>
 *   <li>El nombre sale de {@code Content-Disposition: ... name="..."}; con nombres repetidos gana la
 *       primera parte (R4). Ni el nombre de archivo ni el tipo declarado se miran (R5).</li>
 *   <li>Los datos quedan como bytes, sin tocar (R7).</li>
 * </ul>
 */
final class Multipart {

    // Python: boundary="?([^";,\s]+)"? con re.IGNORECASE; \s de str (en latin-1 incluye \x1c-\x1f, \x85 y \xa0).
    private static final Pattern BOUNDARY = Pattern.compile(
            "boundary=\"?([^\";,\\t\\n\\x0B\\f\\r\\x1C-\\x1F \\x85\\xA0]+)\"?", Pattern.CASE_INSENSITIVE);
    // Python (bytes): (?i)content-disposition:[^\r\n]*?\bname="([^"]*)". Sobre latin-1, que es 1 a 1.
    private static final Pattern NOMBRE = Pattern.compile(
            "content-disposition:[^\\r\\n]*?\\bname=\"([^\"]*)\"", Pattern.CASE_INSENSITIVE);
    private static final byte[] CRLF = {'\r', '\n'};
    private static final byte[] SEPARADOR = {'\r', '\n', '\r', '\n'};

    private Multipart() {
    }

    static Map<String, byte[]> partes(String contentType, byte[] cuerpo) {
        Map<String, byte[]> partes = new LinkedHashMap<>();
        // str.lower de Python: en latin-1 no hay letra que pase a ASCII, asi que ROOT da lo mismo.
        if (!contentType.toLowerCase(Locale.ROOT).startsWith("multipart/form-data")) {
            return partes;
        }
        Matcher m = BOUNDARY.matcher(contentType);
        if (!m.find()) {
            return partes;
        }
        byte[] delimitador = ("--" + m.group(1)).getBytes(StandardCharsets.ISO_8859_1);
        int desde = indice(cuerpo, delimitador, 0);
        if (desde < 0) {
            return partes; // split()[1:] vacio
        }
        desde += delimitador.length;
        while (true) {
            int hasta = indice(cuerpo, delimitador, desde);
            byte[] trozo = Arrays.copyOfRange(cuerpo, desde, hasta < 0 ? cuerpo.length : hasta);
            if (empieza(trozo, new byte[] {'-', '-'})) {
                break;
            }
            if (empieza(trozo, CRLF)) {
                trozo = Arrays.copyOfRange(trozo, 2, trozo.length);
            }
            int sep = indice(trozo, SEPARADOR, 0);
            if (sep >= 0) {
                byte[] cabeceras = Arrays.copyOfRange(trozo, 0, sep);
                byte[] datos = Arrays.copyOfRange(trozo, sep + 4, trozo.length);
                if (datos.length >= 2 && datos[datos.length - 2] == '\r' && datos[datos.length - 1] == '\n') {
                    datos = Arrays.copyOfRange(datos, 0, datos.length - 2);
                }
                Matcher n = NOMBRE.matcher(new String(cabeceras, StandardCharsets.ISO_8859_1));
                if (n.find()) {
                    String nombre = Py.utf8Reemplazo(n.group(1).getBytes(StandardCharsets.ISO_8859_1));
                    partes.putIfAbsent(nombre, datos);
                }
            }
            if (hasta < 0) {
                break;
            }
            desde = hasta + delimitador.length;
        }
        return partes;
    }

    private static boolean empieza(byte[] b, byte[] prefijo) {
        if (b.length < prefijo.length) {
            return false;
        }
        for (int i = 0; i < prefijo.length; i++) {
            if (b[i] != prefijo[i]) {
                return false;
            }
        }
        return true;
    }

    /** Primera aparicion de {@code aguja} en {@code pajar} desde {@code desde} (como bytes.find). */
    static int indice(byte[] pajar, byte[] aguja, int desde) {
        int ultimo = pajar.length - aguja.length;
        externo:
        for (int i = desde; i <= ultimo; i++) {
            for (int j = 0; j < aguja.length; j++) {
                if (pajar[i + j] != aguja[j]) {
                    continue externo;
                }
            }
            return i;
        }
        return -1;
    }
}
