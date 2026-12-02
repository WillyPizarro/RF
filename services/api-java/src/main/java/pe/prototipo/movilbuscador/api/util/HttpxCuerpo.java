package pe.prototipo.movilbuscador.api.util;

import java.io.ByteArrayOutputStream;
import java.net.http.HttpHeaders;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.zip.CRC32;
import java.util.zip.DataFormatException;
import java.util.zip.Inflater;

/**
 * {@code httpx.Response.content}: el cuerpo ya decodificado segun Content-Encoding (httpx 0.28.1).
 * httpx decodifica identity, gzip y deflate; br y zstd solo con paquetes que la imagen en Python no
 * trae, asi que como cualquier otro valor desconocido se ignoran. Varios valores se deshacen en orden
 * inverso.
 *
 * <p>Como zlib en flujo ({@code decompressobj} + {@code flush}): un cuerpo truncado no es error, da lo
 * que se pudo descomprimir (p. ej. un solo byte da vacio, porque zlib espera dos para mirar la
 * cabecera). Solo un dato que ya se puede juzgar y no calza es {@link ErrorDecodificacion}
 * ({@code httpx.DecodingError}).
 */
public final class HttpxCuerpo {

    /** {@code httpx.DecodingError}: es un HTTPError, pero no un TransportError. */
    public static final class ErrorDecodificacion extends Exception {
        ErrorDecodificacion() {
            super("DecodingError", null, false, false);
        }
    }

    private HttpxCuerpo() {
    }

    public static byte[] contenido(HttpHeaders cabeceras, byte[] crudo) throws ErrorDecodificacion {
        List<String> codificaciones = new ArrayList<>();
        for (String valor : cabeceras.allValues("content-encoding")) {
            for (String parte : valor.split(",", -1)) {
                String c = parte.strip().toLowerCase(Locale.ROOT);
                if (c.equals("gzip") || c.equals("deflate")) {
                    codificaciones.add(c);
                }
            }
        }
        Collections.reverse(codificaciones);
        byte[] datos = crudo;
        for (String c : codificaciones) {
            datos = c.equals("gzip") ? gzip(datos) : deflate(datos);
        }
        return datos;
    }

    /** Resultado de inflar: lo producido y, si termino el flujo, desde donde sigue la cola. */
    private record Inflado(byte[] salida, boolean terminado, int resto) {
    }

    private static Inflado inflar(byte[] datos, int desde, boolean crudo) throws ErrorDecodificacion {
        Inflater inflador = new Inflater(crudo);
        try {
            inflador.setInput(datos, desde, datos.length - desde);
            ByteArrayOutputStream salida = new ByteArrayOutputStream();
            byte[] bufer = new byte[8192];
            while (!inflador.finished()) {
                int n = inflador.inflate(bufer);
                salida.write(bufer, 0, n);
                if (n == 0 && (inflador.needsInput() || inflador.needsDictionary())) {
                    if (inflador.needsDictionary()) {
                        throw new ErrorDecodificacion();
                    }
                    break; // truncado: zlib espera mas y flush() no falla
                }
            }
            return new Inflado(salida.toByteArray(), inflador.finished(), datos.length - inflador.getRemaining());
        } catch (DataFormatException e) {
            throw new ErrorDecodificacion();
        } finally {
            inflador.end();
        }
    }

    /** {@code DeflateDecoder}: primero zlib; si falla en el primer trozo, deflate crudo. */
    private static byte[] deflate(byte[] datos) throws ErrorDecodificacion {
        if (datos.length < 2) {
            return new byte[0]; // zlib necesita dos bytes de cabecera para decidir
        }
        try {
            return inflar(datos, 0, false).salida();
        } catch (ErrorDecodificacion e) {
            return inflar(datos, 0, true).salida();
        }
    }

    /** {@code GZipDecoder}: zlib con wbits = MAX_WBITS | 16 (un solo miembro; lo que sigue se ignora). */
    private static byte[] gzip(byte[] d) throws ErrorDecodificacion {
        int n = d.length;
        if (n < 2) {
            return new byte[0];
        }
        if ((d[0] & 0xFF) != 0x1F || (d[1] & 0xFF) != 0x8B) {
            throw new ErrorDecodificacion(); // incorrect header check
        }
        if (n < 4) {
            return new byte[0]; // zlib lee metodo y banderas juntos (16 bits)
        }
        if ((d[2] & 0xFF) != 8) {
            throw new ErrorDecodificacion(); // unknown compression method
        }
        int banderas = d[3] & 0xFF;
        if ((banderas & 0xE0) != 0) {
            throw new ErrorDecodificacion(); // unknown header flags set
        }
        int p = 10;
        if (n < p) {
            return new byte[0];
        }
        if ((banderas & 0x04) != 0) { // FEXTRA
            if (n < p + 2) {
                return new byte[0];
            }
            p += 2 + ((d[p] & 0xFF) | ((d[p + 1] & 0xFF) << 8));
        }
        for (int bandera : new int[] {0x08, 0x10}) { // FNAME, FCOMMENT
            if ((banderas & bandera) != 0) {
                while (p < n && d[p] != 0) {
                    p++;
                }
                p++;
            }
        }
        if ((banderas & 0x02) != 0) { // FHCRC
            p += 2;
        }
        if (p >= n) {
            return new byte[0];
        }
        Inflado inflado = inflar(d, p, true);
        if (inflado.terminado() && n - inflado.resto() >= 8) {
            int t = inflado.resto();
            CRC32 crc = new CRC32();
            crc.update(inflado.salida());
            long crcLeido = (d[t] & 0xFFL) | ((d[t + 1] & 0xFFL) << 8) | ((d[t + 2] & 0xFFL) << 16)
                    | ((d[t + 3] & 0xFFL) << 24);
            long largo = (d[t + 4] & 0xFFL) | ((d[t + 5] & 0xFFL) << 8) | ((d[t + 6] & 0xFFL) << 16)
                    | ((d[t + 7] & 0xFFL) << 24);
            if (crcLeido != crc.getValue() || largo != (inflado.salida().length & 0xFFFFFFFFL)) {
                throw new ErrorDecodificacion(); // incorrect data check / incorrect length check
            }
        }
        return inflado.salida();
    }
}
