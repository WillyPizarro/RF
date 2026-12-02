package pe.prototipo.movilbuscador.api.placa;

/** Acceso para las pruebas propias a la interpretacion de respuestas de la fuente. */
public final class FuenteAcceso {

    private FuenteAcceso() {
    }

    /** Resultado, "INVALIDA" o "REINTENTO". */
    public static String interpretar(int estado, byte[] cuerpo) {
        try {
            return FuentePlacas.interpretar(estado, cuerpo);
        } catch (FuentePlacas.FuenteRespuestaInvalida e) {
            return "INVALIDA";
        } catch (FuentePlacas.Reintentable e) {
            return "REINTENTO";
        }
    }
}
