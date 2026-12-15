package pe.prototipo.movilbuscador.api.util;

import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.time.temporal.IsoFields;
import java.util.Optional;

/**
 * {@code datetime.fromisoformat} de Python 3.12 (implementacion en C), seguido de {@code _utc()}.
 * Vacio = ValueError (422). Si al pasar a UTC el año sale de rango: {@link FechaPydantic.Desborde}.
 */
public final class FechaIso {

    private FechaIso() {
    }

    public static Optional<OffsetDateTime> utc(String texto) {
        int[] s = texto.codePoints().toArray();
        if (s.length < 7) {
            return Optional.empty();
        }
        Integer sep = separador(s);
        if (sep == null) {
            return Optional.empty();
        }
        LocalDate fecha = fecha(s, sep);
        if (fecha == null) {
            return Optional.empty();
        }
        int[] hora = {0, 0, 0, 0};
        Long zona = null; // desfase en microsegundos; null = sin zona
        if (s.length > sep) {
            int ini = sep + 1;
            int fin = s.length;
            int z = ini;
            if (z < fin) {
                do {
                    if (s[z] == 'Z' || s[z] == '+' || s[z] == '-') {
                        break;
                    }
                } while (++z < fin);
            }
            int rv = hhmmssff(s, ini, z, hora);
            if (rv < 0) {
                return Optional.empty();
            }
            if (z >= fin) {
                if (rv == 1) {
                    return Optional.empty();
                }
            } else if (s[z] == 'Z') {
                if (z + 1 != fin) {
                    return Optional.empty();
                }
                zona = 0L;
            } else {
                int[] tz = {0, 0, 0, 0};
                if (hhmmssff(s, z + 1, fin, tz) != 0) {
                    return Optional.empty();
                }
                long micros = ((tz[0] * 3600L + tz[1] * 60L + tz[2]) * 1_000_000L + tz[3]) * (s[z] == '-' ? -1 : 1);
                if (Math.abs(micros) >= 86_400_000_000L) {
                    return Optional.empty();
                }
                zona = micros;
            }
        }
        if (hora[0] > 23 || hora[1] > 59 || hora[2] > 59) {
            return Optional.empty();
        }
        LocalDateTime local = fecha.atTime(hora[0], hora[1], hora[2], hora[3] * 1000);
        if (zona == null) {
            return Optional.of(local.atOffset(ZoneOffset.UTC));
        }
        OffsetDateTime utc = local.atOffset(ZoneOffset.UTC).minusNanos(zona * 1000L);
        if (utc.getYear() < 1 || utc.getYear() > 9999) {
            throw new FechaPydantic.Desborde();
        }
        return Optional.of(utc);
    }

    /** {@code date.fromisoformat} de Python 3.12 (C): largo 7, 8 o 10. */
    public static Optional<LocalDate> soloFecha(String texto) {
        int[] s = texto.codePoints().toArray();
        if (s.length != 7 && s.length != 8 && s.length != 10) {
            return Optional.empty();
        }
        return Optional.ofNullable(fecha(s, s.length));
    }

    private static boolean digito(int[] s, int i) {
        return i < s.length && s[i] >= '0' && s[i] <= '9';
    }

    private static int digitos(int[] s, int i, int n) {
        int v = 0;
        for (int k = 0; k < n; k++) {
            if (!digito(s, i + k)) {
                return -1;
            }
            v = v * 10 + (s[i + k] - '0');
        }
        return v;
    }

    /** {@code _find_isoformat_datetime_separator}. */
    private static Integer separador(int[] s) {
        int n = s.length;
        if (n == 7) {
            return 7;
        }
        if (s[4] == '-') {
            if (s[5] == 'W') {
                if (n > 8 && s[8] == '-') {
                    if (n == 9) {
                        return null;
                    }
                    if (n > 10 && digito(s, 10)) {
                        return 8;
                    }
                    return 10;
                }
                return 8;
            }
            return 10;
        }
        if (s[4] == 'W') {
            int idx = 7;
            while (idx < n && digito(s, idx)) {
                idx++;
            }
            if (idx < 9) {
                return idx;
            }
            return idx % 2 == 0 ? 7 : 8;
        }
        return 8;
    }

    /** {@code parse_isoformat_date} (C): lee digitos aunque pasen del largo de la fecha. */
    private static LocalDate fecha(int[] s, int largo) {
        int anio = digitos(s, 0, 4);
        if (anio < 0) {
            return null;
        }
        int p = 4;
        boolean conGuion = p < s.length && s[p] == '-';
        if (conGuion) {
            p++;
        }
        try {
            if (p < s.length && s[p] == 'W') {
                p++;
                int semana = digitos(s, p, 2);
                if (semana < 0) {
                    return null;
                }
                p += 2;
                int dia = 1;
                if (p < largo) {
                    if (conGuion && (p >= s.length || s[p++] != '-')) {
                        return null;
                    }
                    dia = digitos(s, p, 1);
                    if (dia < 0) {
                        return null;
                    }
                }
                if (anio < 1 || anio > 9999 || dia < 1 || dia > 7 || semana < 1) {
                    return null;
                }
                LocalDate lunes = LocalDate.of(anio, 1, 4).with(IsoFields.WEEK_OF_WEEK_BASED_YEAR, 1)
                        .with(java.time.DayOfWeek.MONDAY);
                if (semana > 52) {
                    int primero = LocalDate.of(anio, 1, 1).getDayOfWeek().getValue(); // 1 = lunes
                    boolean bisiesto = LocalDate.of(anio, 1, 1).isLeapYear();
                    if (!(semana == 53 && (primero == 4 || (primero == 3 && bisiesto)))) {
                        return null;
                    }
                }
                LocalDate r = lunes.plusDays((semana - 1) * 7L + (dia - 1));
                return r.getYear() >= 1 && r.getYear() <= 9999 ? r : null;
            }
            int mes = digitos(s, p, 2);
            if (mes < 0) {
                return null;
            }
            p += 2;
            if (conGuion && (p >= s.length || s[p++] != '-')) {
                return null;
            }
            int dia = digitos(s, p, 2);
            if (dia < 0 || anio < 1) {
                return null;
            }
            return LocalDate.of(anio, mes, dia);
        } catch (DateTimeException e) {
            return null;
        }
    }

    /**
     * {@code parse_hh_mm_ss_ff} (C). El texto termina en un NUL virtual en {@code s.length}.
     * Devuelve &lt;0 si hay error, 0 si llego al final del texto, 1 si quedan caracteres.
     */
    private static int hhmmssff(int[] s, int ini, int fin, int[] v) {
        int p = ini;
        boolean conSep = true;
        for (int i = 0; i < 3; i++) {
            int d = digitos(s, p, 2);
            if (d < 0) {
                return -3;
            }
            v[i] = d;
            p += 2;
            int c = p < s.length ? s[p] : 0;
            p++;
            if (i == 0) {
                conSep = c == ':';
            }
            if (p >= fin) {
                return c != 0 ? 1 : 0;
            } else if (conSep && c == ':') {
                continue;
            } else if (c == '.' || c == ',') {
                break;
            } else if (!conSep) {
                p--;
            } else {
                return -4;
            }
        }
        int aLeer = Math.min(fin - p, 6);
        int micro = digitos(s, p, aLeer);
        if (micro < 0) {
            return -3;
        }
        for (int k = aLeer; k < 6; k++) {
            micro *= 10;
        }
        v[3] = micro;
        p += aLeer;
        while (digito(s, p)) {
            p++;
        }
        return p < s.length ? 1 : 0;
    }
}
