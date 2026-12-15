package pe.prototipo.movilbuscador.api.config;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import pe.prototipo.movilbuscador.api.util.Py;

/**
 * Convierte las URL de la base, que siguen con el formato de SQLAlchemy
 * ({@code postgresql+asyncpg://usuario:clave@host:5432/base?...}), a JDBC (ADR-0021 punto 4).
 * El formato de las variables no cambia (CONTRATO-API-JAVA 1.16). Nunca se imprime.
 */
public record UrlBase(String jdbc, String usuario, String clave) {

    // Mismo patron que sqlalchemy.engine.url._parse_url.
    private static final Pattern URL = Pattern.compile(
            "(?<name>[\\w+]+)://"
                    + "(?:(?<username>[^:/]*)(?::(?<password>[^@]*))?@)?"
                    + "(?:(?:\\[(?<ipv6host>[^/?]+)]|(?<ipv4host>[^/:?]+))?(?::(?<port>[^/?]*))?)?"
                    + "(?:/(?<database>[^?]*))?"
                    + "(?:\\?(?<query>.*))?",
            Pattern.DOTALL);

    @Override
    public String toString() {
        return "UrlBase[...]";
    }

    /** Lanza IllegalArgumentException (sin el valor) si la URL no se puede leer. */
    public static UrlBase desde(String url) {
        Matcher m = URL.matcher(url == null ? "" : url);
        if (!m.matches()) {
            throw new IllegalArgumentException("URL de la base con formato invalido");
        }
        String esquema = m.group("name");
        if (!(esquema.equals("postgresql") || esquema.equals("postgres") || esquema.startsWith("postgresql+"))) {
            throw new IllegalArgumentException("URL de la base que no es de PostgreSQL");
        }
        String host = m.group("ipv6host") != null ? "[" + m.group("ipv6host") + "]"
                : (m.group("ipv4host") != null ? m.group("ipv4host") : "localhost");
        String puerto = m.group("port") != null && !m.group("port").isEmpty() ? m.group("port") : "5432";
        String base = m.group("database") != null ? Py.unquote(m.group("database")) : "";
        Map<String, String> query = query(m.group("query"));
        StringBuilder jdbc = new StringBuilder("jdbc:postgresql://").append(host).append(':').append(puerto)
                .append('/').append(codificar(base));
        String sslmode = query.getOrDefault("sslmode", query.get("ssl"));
        if (sslmode != null && !sslmode.isEmpty()) {
            jdbc.append("?sslmode=").append(codificar(sslmodeJdbc(sslmode)));
        }
        String usuario = m.group("username") != null ? Py.unquote(m.group("username")) : null;
        String clave = m.group("password") != null ? Py.unquote(m.group("password")) : null;
        return new UrlBase(jdbc.toString(), usuario, clave);
    }

    private static String sslmodeJdbc(String valor) {
        // asyncpg acepta ssl=true/false; JDBC usa los nombres de libpq.
        return switch (valor.toLowerCase()) {
            case "true", "1", "on" -> "require";
            case "false", "0", "off" -> "disable";
            default -> valor;
        };
    }

    private static Map<String, String> query(String q) {
        Map<String, String> salida = new LinkedHashMap<>();
        if (q == null || q.isEmpty()) {
            return salida;
        }
        for (String par : q.split("&")) {
            int i = par.indexOf('=');
            if (i > 0) {
                salida.put(Py.unquote(par.substring(0, i)), Py.unquote(par.substring(i + 1)));
            }
        }
        return salida;
    }

    private static String codificar(String s) {
        return java.net.URLEncoder.encode(s, java.nio.charset.StandardCharsets.UTF_8).replace("+", "%20");
    }
}
