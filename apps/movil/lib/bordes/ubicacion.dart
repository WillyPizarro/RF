/// Ubicación para el aviso simulado al 105 (HU-09, CONTRATO-HU-09 v1.1 §3.1; ADR-0016, ADR-0017).
/// Real: `geolocator` con `forceLocationManager: true`, en `dispositivo.dart`.
///
/// Las coordenadas viven solo en la memoria de la app mientras AVI-01 está en pantalla: no se
/// escriben en disco ni en logs y no viajan en ninguna solicitud (ADR-0016 punto 4).
library;

enum PermisoUbicacion { concedido, denegado }

class LecturaUbicacion {
  const LecturaUbicacion({
    required this.latitud,
    required this.longitud,
    required this.precisionM,
    required this.hora,
  });

  final double latitud;
  final double longitud;

  /// El "± N m".
  final double precisionM;

  /// Hora de la lectura.
  final DateTime hora;
}

abstract class UbicacionAviso {
  /// Si nunca se pidió, lo pide al sistema (AVI-00). Si ya se pidió, devuelve el estado sin preguntar.
  Future<PermisoUbicacion> asegurarPermisoUbicacion();

  /// UNA lectura nueva, sin la última ubicación conocida. null = no disponible
  /// (GPS apagado, sin respuesta dentro de tiempoMaximo o error del sistema).
  Future<LecturaUbicacion?> leerUnaVez({required Duration tiempoMaximo});
}
