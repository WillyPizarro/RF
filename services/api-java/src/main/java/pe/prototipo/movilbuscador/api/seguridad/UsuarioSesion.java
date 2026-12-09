package pe.prototipo.movilbuscador.api.seguridad;

import java.util.LinkedHashMap;
import java.util.Map;

/** Usuario de una sesion valida ({@code UsuarioSesion} de {@code app/sesion.py}). */
public record UsuarioSesion(String id, String usuario, String nombre, String rol, String sesionId) {

    /** {@code perfil()}: id, usuario, nombre y rol (GET /v1/me y la respuesta de sesion). */
    public Map<String, Object> perfil() {
        Map<String, Object> p = new LinkedHashMap<>();
        p.put("id", id);
        p.put("usuario", usuario);
        p.put("nombre", nombre);
        p.put("rol", rol);
        return p;
    }
}
