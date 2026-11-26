import 'dart:typed_data';

import 'package:flutter/widgets.dart';

import 'lector_placa.dart';

/// Cámara y control de calidad del rostro en el dispositivo (HU-05, CONTRATO-HU-05 v1.2 §5;
/// ADR-0017). Real: `camera` + ML Kit Face Detection (variante empaquetada).
///
/// Lo que ve la app es solo el veredicto y, si pasa, el **recorte** en JPEG. Ningún resultado de
/// la detección (cajas, ángulos, probabilidades) sale de la implementación: ni a la API, ni a la
/// bitácora, ni a `logcat` (minimización v1.2).
enum CalidadRostro {
  /// Pasa: [CapturaRostro.recorte] tiene el JPEG.
  aceptada,
  sinRostro,
  variosRostros,

  /// Giro horizontal o inclinación de más de 20°.
  noDeFrente,

  /// Probabilidad de ojos abiertos menor que 0,4 en algún ojo.
  ojosCerrados,

  /// Ancho del rostro menor que el 20 % del ancho de la foto.
  rostroPequeno,
}

class CapturaRostro {
  const CapturaRostro(this.calidad, [this.recorte]);

  final CalidadRostro calidad;

  /// Recorte del rostro en JPEG (≤ 1 MB). Solo con [CalidadRostro.aceptada]. Vive solo en memoria.
  final Uint8List? recorte;
}

abstract class CamaraRostro {
  /// Si nunca se pidió, lo pide al sistema. No abre la cámara.
  Future<PermisoCamara> asegurarPermisoCamara();

  /// El estado actual del permiso, sin pedirlo (E7: se retiró desde los ajustes).
  Future<PermisoCamara> permisoActual();

  /// El visor en vivo de ROS-02, cámara trasera. No captura nada por su cuenta.
  Widget visorCamara({required bool activo});

  /// Toma UNA foto, la revisa con ML Kit Face Detection y, si pasa, devuelve el recorte en JPEG.
  /// La foto (y cualquier archivo temporal) se borra en un `finally`, pase o no la calidad.
  /// Lanza una excepción si la cámara falla.
  Future<CapturaRostro> capturarYEvaluar();

  /// Abre los ajustes de la app en el sistema (ROS-09).
  Future<void> abrirAjustes();
}
