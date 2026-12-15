package pe.prototipo.movilbuscador.api;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

import pe.prototipo.movilbuscador.api.comandos.CargarUsuarios;
import pe.prototipo.movilbuscador.api.comandos.Migrar;

/**
 * API Movil Buscador: unico punto de entrada de la app (ADR-0001), en Java (ADR-0021).
 *
 * <p>Los comentarios que citan {@code app/*.py} se refieren a la API en Python que esta reemplaza: queda en
 * la etiqueta de git {@code api-python-referencia}.
 *
 * <p>Comandos de la imagen (CONTRATO-API-JAVA §3.6):
 * <ul>
 *   <li>sin argumento: migra y despues sirve en el puerto 8000 (como el CMD de la imagen en Python);</li>
 *   <li>{@code migrar}: solo las migraciones y la clave de api_app;</li>
 *   <li>{@code cargar-usuarios}: carga idempotente de los usuarios de prueba.</li>
 * </ul>
 */
@SpringBootApplication
public class Aplicacion {

    public static void main(String[] args) {
        String comando = args.length > 0 ? args[0] : "";
        switch (comando) {
            case "migrar" -> System.exit(Migrar.ejecutar());
            case "cargar-usuarios" -> System.exit(CargarUsuarios.ejecutar());
            case "" -> {
                int salida = Migrar.ejecutar();
                if (salida != 0) {
                    System.exit(salida);
                }
                SpringApplication.run(Aplicacion.class);
            }
            default -> {
                System.err.println("Comando desconocido. Use: migrar | cargar-usuarios (o nada para servir)");
                System.exit(2);
            }
        }
    }
}
