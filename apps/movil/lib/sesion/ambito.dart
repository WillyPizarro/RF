import 'package:flutter/widgets.dart';

import '../bordes/bordes.dart';
import 'controlador_sesion.dart';

/// Da a las pantallas el controlador de la sesión y el lector de placas del montaje actual.
class AmbitoSesion extends InheritedNotifier<ControladorSesion> {
  const AmbitoSesion({
    super.key,
    required ControladorSesion controlador,
    required this.lectorPlaca,
    this.camaraRostro,
    this.ubicacion,
    required super.child,
  }) : super(notifier: controlador);

  final LectorPlaca lectorPlaca;
  final CamaraRostro? camaraRostro;

  /// Ubicación del aviso simulado al 105 (HU-09). null = "Ubicación no disponible." sin pedir permiso.
  final UbicacionAviso? ubicacion;

  /// El controlador; la pantalla se reconstruye cuando cambia.
  static ControladorSesion de(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<AmbitoSesion>()!.notifier!;

  /// El controlador, sin reconstruir la pantalla cuando cambia.
  static ControladorSesion leer(BuildContext context) =>
      context.getInheritedWidgetOfExactType<AmbitoSesion>()!.notifier!;

  static LectorPlaca lector(BuildContext context) =>
      context.getInheritedWidgetOfExactType<AmbitoSesion>()!.lectorPlaca;

  static CamaraRostro? camara(BuildContext context) =>
      context.getInheritedWidgetOfExactType<AmbitoSesion>()!.camaraRostro;

  static UbicacionAviso? ubicacionAviso(BuildContext context) =>
      context.getInheritedWidgetOfExactType<AmbitoSesion>()!.ubicacion;
}
