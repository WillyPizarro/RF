package pe.prototipo.movilbuscador.api.web;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Error de negocio con codigo y mensaje del contrato ({@code app/errores.py}, ErrorApi). Lleva campos
 * extra cuando el contrato los pide (bloqueado_hasta). Sin traza de la pila: nunca se imprime.
 */
public class ErrorApi extends RuntimeException {

    public static final String MENSAJE_NO_DISPONIBLE = "No se pudo completar la operación; intente nuevamente";

    private final int estado;
    private final String codigo;
    private final String mensaje;
    private final Map<String, Object> extra;

    public ErrorApi(int estado, String codigo, String mensaje) {
        this(estado, codigo, mensaje, Map.of());
    }

    public ErrorApi(int estado, String codigo, String mensaje, Map<String, Object> extra) {
        super(codigo, null, false, false);
        this.estado = estado;
        this.codigo = codigo;
        this.mensaje = mensaje;
        this.extra = new LinkedHashMap<>(extra);
    }

    public int estado() {
        return estado;
    }

    public String codigo() {
        return codigo;
    }

    public String mensaje() {
        return mensaje;
    }

    public Map<String, Object> extra() {
        return extra;
    }

    public static ErrorApi noAutenticado() {
        return new ErrorApi(401, "NO_AUTENTICADO", "Inicie sesión nuevamente");
    }

    public static ErrorApi sesionVencida() {
        return new ErrorApi(401, "SESION_VENCIDA", "Su sesión se cerró por inactividad");
    }

    public static ErrorApi servicioNoDisponible() {
        return new ErrorApi(503, "SERVICIO_NO_DISPONIBLE", MENSAJE_NO_DISPONIBLE);
    }

    public static ErrorApi solicitudInvalida() {
        return new ErrorApi(422, "SOLICITUD_INVALIDA", "La solicitud no es valida.");
    }

    public static ErrorApi sinPermiso() {
        return new ErrorApi(403, "SIN_PERMISO", "No tiene permiso para usar esta función");
    }
}
