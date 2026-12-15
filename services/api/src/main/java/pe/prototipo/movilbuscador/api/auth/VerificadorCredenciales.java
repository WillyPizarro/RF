package pe.prototipo.movilbuscador.api.auth;

/**
 * Verificación de la clave del login (CONTRATO-API-JAVA v1.10; KEYCLOAK.md patrón 1, P5; ADR-0020 punto 2).
 * Hoy hay una sola implementación, {@link SupabaseAuth}. El bloqueo por intentos ({@code control_acceso})
 * lo decide {@link AuthControlador} antes de llamar a esta interfaz, dentro de la misma transacción.
 */
public interface VerificadorCredenciales {

    /**
     * true si la clave es correcta para el usuario. Un error del proveedor no es "clave incorrecta":
     * lanza SERVICIO_NO_DISPONIBLE (regla 7).
     */
    boolean claveValida(String usuario, String clave);
}
