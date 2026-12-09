package pe.prototipo.movilbuscador.api.web;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;

import jakarta.servlet.http.HttpServletRequest;

import pe.prototipo.movilbuscador.api.util.Py;

/**
 * Parametros de la query como Starlette ({@code parse_qsl(qs, keep_blank_values=True)} sobre la
 * query en latin-1). Si un parametro se repite, gana el ultimo (V19). Spring no se usa para esto:
 * Tomcat descarta en silencio algunos parametros mal codificados que Python si lee.
 */
public final class ParametrosConsulta {

    private final Map<String, String> valores;

    private ParametrosConsulta(Map<String, String> valores) {
        this.valores = valores;
    }

    public static ParametrosConsulta de(HttpServletRequest request) {
        Map<String, String> v = new LinkedHashMap<>();
        String qs = request.getQueryString();
        if (qs != null && !qs.isEmpty()) {
            for (String par : qs.split("&", -1)) {
                if (par.isEmpty()) {
                    continue;
                }
                int igual = par.indexOf('=');
                String nombre = igual < 0 ? par : par.substring(0, igual);
                String valor = igual < 0 ? "" : par.substring(igual + 1);
                v.put(Py.unquote(nombre.replace('+', ' ')), Py.unquote(valor.replace('+', ' ')));
            }
        }
        return new ParametrosConsulta(v);
    }

    public Optional<String> valor(String nombre) {
        return Optional.ofNullable(valores.get(nombre));
    }
}
