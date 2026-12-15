package pe.prototipo.movilbuscador.api.util;

import java.math.BigDecimal;
import java.math.BigInteger;
import java.math.RoundingMode;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Un parametro {@code datetime} de FastAPI (pydantic 2.14, modo laxo, speedate), seguido de
 * {@code _utc()} de la bitacora: sin zona se toma como UTC; con zona se pasa a UTC.
 *
 * <ul>
 *   <li>Fecha {@code AAAA-MM-DD} sola (medianoche) o con hora: separador T, t, espacio o _;
 *       {@code HH:MM[:SS[{.,}f+]]} (mas de 6 decimales se truncan) y zona Z, z, {@code ±HH:MM} o
 *       {@code ±HHMM}.</li>
 *   <li>Un numero (con signo y decimales opcionales) es un instante Unix en segundos; si su valor
 *       absoluto pasa de 2e10, en milisegundos.</li>
 * </ul>
 * Lo que no calza: vacio (422). Si al pasar a UTC el año sale de 1..9999, Python lanza OverflowError,
 * que no se atrapa: {@link Desborde} (500).
 */
public final class FechaPydantic {

    private static final Pattern FECHA_HORA = Pattern.compile(
            "(\\d{4})-(\\d{2})-(\\d{2})(?:[Tt _](\\d{2}):(\\d{2})(?::(\\d{2})(?:[.,](\\d+))?)?"
                    + "([Zz]|[+-]\\d{2}:?\\d{2})?)?");
    // Entero (sin exponente) o, si tiene punto, un f64 de Rust (admite exponente: "1.5e3").
    private static final Pattern NUMERO = Pattern.compile("[+-]?([0-9]*)(?:[.]([0-9]*)([eE][+-]?[0-9]+)?)?");
    private static final BigDecimal LIMITE_MS = new BigDecimal(20_000_000_000L);

    /** OverflowError de {@code astimezone(UTC)}: Python no lo atrapa (500). */
    public static final class Desborde extends RuntimeException {
        public Desborde() {
            super("fecha fuera de rango al pasar a UTC", null, false, false);
        }
    }

    private FechaPydantic() {
    }

    public static Optional<OffsetDateTime> utc(String texto) {
        Matcher m = FECHA_HORA.matcher(texto);
        if (m.matches()) {
            return fechaHora(m);
        }
        Matcher n = NUMERO.matcher(texto);
        if (n.matches() && (!n.group(1).isEmpty() || (n.group(2) != null && !n.group(2).isEmpty()))) {
            return instante(texto, n.group(2) != null);
        }
        return Optional.empty();
    }

    private static Optional<OffsetDateTime> fechaHora(Matcher m) {
        try {
            int anio = Integer.parseInt(m.group(1));
            if (anio < 1) {
                return Optional.empty();
            }
            LocalDate fecha = LocalDate.of(anio, Integer.parseInt(m.group(2)), Integer.parseInt(m.group(3)));
            if (m.group(4) == null) {
                return Optional.of(fecha.atStartOfDay().atOffset(ZoneOffset.UTC));
            }
            int nanos = 0;
            if (m.group(7) != null) {
                String f = (m.group(7) + "000000").substring(0, 6);
                nanos = Integer.parseInt(f) * 1000;
            }
            LocalTime hora = LocalTime.of(Integer.parseInt(m.group(4)), Integer.parseInt(m.group(5)),
                    m.group(6) == null ? 0 : Integer.parseInt(m.group(6)), nanos);
            LocalDateTime local = LocalDateTime.of(fecha, hora);
            String zona = m.group(8);
            if (zona == null) {
                return Optional.of(local.atOffset(ZoneOffset.UTC)); // sin zona: UTC
            }
            int segundos = 0;
            if (!zona.equalsIgnoreCase("z")) {
                String digitos = zona.substring(1).replace(":", "");
                int hh = Integer.parseInt(digitos.substring(0, 2));
                int mm = Integer.parseInt(digitos.substring(2, 4));
                if (hh > 23 || mm > 59) {
                    return Optional.empty();
                }
                segundos = (hh * 3600 + mm * 60) * (zona.charAt(0) == '-' ? -1 : 1);
            }
            // ZoneOffset solo llega a 18 h; pydantic admite hasta 23:59: se resta a mano.
            return Optional.of(enRango(local.atOffset(ZoneOffset.UTC).minusSeconds(segundos)));
        } catch (DateTimeException | NumberFormatException e) {
            return Optional.empty();
        }
    }

    private static OffsetDateTime enRango(OffsetDateTime utc) {
        if (utc.getYear() < 1 || utc.getYear() > 9999) {
            throw new Desborde();
        }
        return utc;
    }

    private static Optional<OffsetDateTime> instante(String texto, boolean flotante) {
        BigDecimal valor;
        if (flotante) {
            String t = texto.endsWith(".") ? texto.substring(0, texto.length() - 1) : texto;
            if (t.isEmpty() || t.equals("+") || t.equals("-")) {
                return Optional.empty();
            }
            // speedate lo lee como f64.
            double d = Double.parseDouble(t.startsWith("+") ? t.substring(1) : t);
            if (Double.isInfinite(d)) {
                return Optional.empty();
            }
            if (Math.abs(d) > 2e10) {
                d = d / 1000.0;
            }
            double piso = Math.floor(d);
            long micros = Math.round((d - piso) * 1_000_000.0);
            valor = new BigDecimal((long) piso).add(BigDecimal.valueOf(micros, 6));
        } else {
            BigInteger entero = new BigInteger(texto.startsWith("+") ? texto.substring(1) : texto);
            if (entero.bitLength() > 63) {
                return Optional.empty(); // fuera de i64
            }
            valor = new BigDecimal(entero);
            if (valor.abs().compareTo(LIMITE_MS) > 0) {
                valor = valor.movePointLeft(3);
            }
        }
        BigDecimal segundos = valor.setScale(0, RoundingMode.FLOOR);
        long micros = valor.subtract(segundos).movePointRight(6).setScale(0, RoundingMode.HALF_EVEN).longValue();
        try {
            OffsetDateTime r = OffsetDateTime.ofInstant(
                    java.time.Instant.ofEpochSecond(segundos.longValueExact(), micros * 1000), ZoneOffset.UTC);
            if (r.getYear() < 1 || r.getYear() > 9999) {
                return Optional.empty();
            }
            return Optional.of(r);
        } catch (ArithmeticException | DateTimeException e) {
            return Optional.empty();
        }
    }
}
