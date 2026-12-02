package pe.prototipo.movilbuscador.api.bitacora;

/** Acceso para las pruebas propias a la lectura del cursor. */
public final class BitacoraAcceso {

    private BitacoraAcceso() {
    }

    public static Object[] decodificarCursor(String cursor) {
        return BitacoraControlador.decodificarCursor(cursor);
    }
}
