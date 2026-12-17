import 'dart:async';
import 'dart:io';

import 'package:camera/camera.dart';
import 'package:clock/clock.dart';
import 'package:flutter/services.dart' show MethodChannel;
import 'package:flutter/widgets.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:geolocator/geolocator.dart';
import 'dart:isolate';
import 'dart:math' as math;
import 'dart:typed_data';

import 'package:google_mlkit_face_detection/google_mlkit_face_detection.dart';
import 'package:google_mlkit_text_recognition/google_mlkit_text_recognition.dart';
import 'package:image/image.dart' as img;
import 'package:path_provider/path_provider.dart';
import 'package:permission_handler/permission_handler.dart';

import 'almacen_seguro.dart';
import 'camara_rostro.dart';
import 'lector_placa.dart';
import 'ubicacion.dart';

/// Implementaciones reales de los bordes, solo para `lib/main.dart` (CONTRATO-MIGRACION-FLUTTER
/// §2, ADR-0017 regla 1). Es el ÚNICO lugar de la app que importa la cámara, ML Kit, los permisos,
/// el almacenamiento seguro y la ubicación (`geolocator`). Las pruebas no lo usan: pasan dobles.

const _canalVibracion = MethodChannel('pe.prototipo.movilbuscador/vibracion');

/// Vibración corta del aviso, con uso de notificación (CONTRATO-HU-12 §4 bis). Android decide si
/// vibra según los ajustes del usuario. Un error llega a quien llama, que lo ignora sin quitar el
/// aviso.
Future<void> vibrarAviso() => _canalVibracion.invokeMethod<void>('vibrar');

/// Tokens de la sesión en el almacenamiento seguro de Android (ADR-0013).
class AlmacenSeguroDispositivo implements AlmacenSeguro {
  AlmacenSeguroDispositivo() : _almacen = const FlutterSecureStorage();

  final FlutterSecureStorage _almacen;

  @override
  Future<String?> leer(String clave) => _almacen.read(key: clave);

  @override
  Future<void> escribir(String clave, String valor) => _almacen.write(key: clave, value: valor);

  @override
  Future<void> borrar(String clave) => _almacen.delete(key: clave);

  @override
  Future<Map<String, String>> leerTodo() => _almacen.readAll();
}

/// Cámara (`camera`, solo `takePicture()`) y OCR en el dispositivo (ML Kit, modelo incluido en el
/// APK: no necesita red).
///
/// - Nada lee por su cuenta: el visor solo muestra la imagen y se lee una foto por llamada a
///   [capturarYLeer] (regla 6, sin lectura continua; nunca se usa el flujo de imágenes).
/// - La foto queda en el caché privado de la app solo mientras ML Kit la lee y se borra en el
///   `finally`, salga bien o mal. Ninguna función devuelve una ruta ni una imagen.
class LectorPlacaDispositivo implements LectorPlaca {
  /// La cámara del visor montado (hay un solo visor a la vez: OCR-01).
  CameraController? _camara;

  @override
  Future<PermisoCamara> asegurarPermisoCamara() async {
    final actual = await Permission.camera.status;
    if (actual.isGranted) return PermisoCamara.concedido;
    if (actual.isPermanentlyDenied || actual.isRestricted) return PermisoCamara.denegado;
    final pedido = await Permission.camera.request();
    return pedido.isGranted ? PermisoCamara.concedido : PermisoCamara.denegado;
  }

  @override
  Widget visorCamara({required bool activo}) =>
      _VisorCamara(activo: activo, alCambiar: (c) => _camara = c);

  @override
  Future<LecturaPlaca> capturarYLeer() async {
    final camara = _camara;
    if (camara == null || !camara.value.isInitialized) {
      throw StateError('La cámara no está lista');
    }
    if (camara.value.isTakingPicture) throw StateError('La cámara está ocupada');
    final foto = await camara.takePicture();
    try {
      final reconocedor = TextRecognizer(script: TextRecognitionScript.latin);
      try {
        final resultado = await reconocedor.processImage(InputImage.fromFilePath(foto.path));
        final texto = resultado.text;
        return LecturaPlaca(texto.trim().isEmpty ? null : texto);
      } finally {
        await reconocedor.close();
      }
    } finally {
      _borrar(foto.path);
    }
  }

  @override
  Future<void> abrirAjustes() async {
    await openAppSettings();
  }

  static void _borrar(String ruta) {
    try {
      final archivo = File(ruta);
      if (archivo.existsSync()) archivo.deleteSync();
    } catch (_) {
      // Si no se pudo borrar, queda en el caché privado de la app (nunca en la galería).
    }
  }
}

/// El visor en vivo. Libera la cámara al salir de OCR-01 y cuando la app pasa a segundo plano.
class _VisorCamara extends StatefulWidget {
  const _VisorCamara({required this.activo, required this.alCambiar});

  final bool activo;

  /// Avisa al dueño qué cámara está lista para `takePicture` (null = ninguna).
  final ValueChanged<CameraController?> alCambiar;

  @override
  State<_VisorCamara> createState() => _EstadoVisorCamara();
}

class _EstadoVisorCamara extends State<_VisorCamara> with WidgetsBindingObserver {
  CameraController? _camara;
  bool _abriendo = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    if (widget.activo) unawaited(_abrir());
  }

  @override
  void didUpdateWidget(_VisorCamara anterior) {
    super.didUpdateWidget(anterior);
    if (widget.activo && !anterior.activo) unawaited(_abrir());
    if (!widget.activo && anterior.activo) unawaited(_cerrar());
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState estado) {
    if (estado == AppLifecycleState.inactive || estado == AppLifecycleState.paused) {
      unawaited(_cerrar());
    } else if (estado == AppLifecycleState.resumed && widget.activo) {
      unawaited(_abrir());
    }
  }

  Future<void> _abrir() async {
    if (_abriendo || _camara != null) return;
    _abriendo = true;
    try {
      final camaras = await availableCameras();
      if (camaras.isEmpty || !mounted) return;
      final trasera = camaras.firstWhere(
        (c) => c.lensDirection == CameraLensDirection.back,
        orElse: () => camaras.first,
      );
      final camara = CameraController(
        trasera,
        ResolutionPreset.high,
        enableAudio: false,
        imageFormatGroup: ImageFormatGroup.jpeg,
      );
      await camara.initialize();
      if (!mounted || !widget.activo) {
        await camara.dispose();
        return;
      }
      setState(() => _camara = camara);
      widget.alCambiar(camara);
    } catch (_) {
      // Sin cámara: el visor queda en negro y "Capturar" lleva a OCR-03 (capturarYLeer lanza).
    } finally {
      _abriendo = false;
    }
  }

  Future<void> _cerrar() async {
    final camara = _camara;
    if (camara == null) return;
    widget.alCambiar(null);
    if (mounted) setState(() => _camara = null);
    await camara.dispose();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    final camara = _camara;
    if (camara != null) {
      widget.alCambiar(null);
      unawaited(camara.dispose());
    }
    _camara = null;
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final camara = _camara;
    if (camara == null || !camara.value.isInitialized) return const SizedBox.expand();
    return Semantics(
      label: 'Visor de la cámara',
      child: ClipRect(
        child: FittedBox(
          fit: BoxFit.cover,
          child: SizedBox(
            width: camara.value.previewSize?.height ?? 1,
            height: camara.value.previewSize?.width ?? 1,
            child: CameraPreview(camara),
          ),
        ),
      ),
    );
  }
}


// --- Rostro (HU-05) ---------------------------------------------------------------------------

/// Valores provisionales de calidad en el dispositivo (CONTRATO-HU-05, decisión 11), con
/// `--dart-define`: ROSTRO_GIRO_MAX (grados), ROSTRO_OJOS_MIN (0 a 1) y ROSTRO_ANCHO_MIN (fracción
/// del ancho de la foto).
double _definido(String valor, double porDefecto) => double.tryParse(valor) ?? porDefecto;
final double _giroMax = _definido(const String.fromEnvironment('ROSTRO_GIRO_MAX'), 20);
final double _ojosMin = _definido(const String.fromEnvironment('ROSTRO_OJOS_MIN'), 0.4);
final double _anchoMin = _definido(const String.fromEnvironment('ROSTRO_ANCHO_MIN'), 0.2);

/// Tamaño máximo del recorte (decisión 4) y lado máximo en píxeles.
const _recorteMaxBytes = 1048576;
const _recorteLadoMax = 720;

/// Cámara trasera (`takePicture()`) y ML Kit Face Detection en el dispositivo, variante
/// **empaquetada** (`com.google.mlkit:face-detection`, modelo dentro del APK).
///
/// Minimización (CONTRATO-HU-05 v1.2 §5): sin contornos, sin seguimiento y sin landmarks; solo la
/// clasificación (ojos abiertos). Ningún resultado de la detección se registra ni sale de aquí: se
/// devuelve el veredicto y, si pasa, el recorte. La foto se borra en el `finally`.
///
/// **Cámara de prueba** (decisión 17, para `integration_test`): [CamaraRostroDispositivo.deCarpeta]
/// toma la "foto" de un archivo de una carpeta del teléfono en vez de la cámara. ML Kit, el
/// recorte y todo lo que sigue son los reales. El archivo original no se toca: se copia a un
/// temporal, que se borra igual que la foto.
class CamaraRostroDispositivo implements CamaraRostro {
  CamaraRostroDispositivo() : _carpetaPrueba = null;

  /// Cámara de prueba: lee `carpeta/siguiente` en cada captura.
  CamaraRostroDispositivo.deCarpeta(String carpeta) : _carpetaPrueba = carpeta;

  final String? _carpetaPrueba;

  /// Solo con la cámara de prueba: nombre del archivo de la carpeta para la próxima captura.
  String? siguiente;

  CameraController? _camara;

  @override
  Future<PermisoCamara> asegurarPermisoCamara() async {
    final actual = await Permission.camera.status;
    if (actual.isGranted) return PermisoCamara.concedido;
    if (actual.isPermanentlyDenied || actual.isRestricted) return PermisoCamara.denegado;
    final pedido = await Permission.camera.request();
    return pedido.isGranted ? PermisoCamara.concedido : PermisoCamara.denegado;
  }

  @override
  Future<PermisoCamara> permisoActual() async =>
      (await Permission.camera.status).isGranted ? PermisoCamara.concedido : PermisoCamara.denegado;

  @override
  Widget visorCamara({required bool activo}) {
    if (_carpetaPrueba != null) {
      return Semantics(label: 'Visor de la cámara de prueba', child: const SizedBox.expand());
    }
    return _VisorCamara(activo: activo, alCambiar: (c) => _camara = c);
  }

  /// Ruta de un archivo temporal propio con la foto. Quien llama lo borra.
  Future<String> _tomarFoto() async {
    final carpeta = _carpetaPrueba;
    if (carpeta != null) {
      final nombre = siguiente;
      if (nombre == null) throw StateError('La cámara de prueba no tiene una foto elegida');
      final temporal = File(
        '${(await getTemporaryDirectory()).path}/rostro-prueba-${clock.now().microsecondsSinceEpoch}.jpg',
      );
      await File('$carpeta/$nombre').copy(temporal.path);
      return temporal.path;
    }
    final camara = _camara;
    if (camara == null || !camara.value.isInitialized) throw StateError('La cámara no está lista');
    if (camara.value.isTakingPicture) throw StateError('La cámara está ocupada');
    return (await camara.takePicture()).path;
  }

  @override
  Future<CapturaRostro> capturarYEvaluar() async {
    final ruta = await _tomarFoto();
    try {
      final detector = FaceDetector(
        options: FaceDetectorOptions(
          enableClassification: true,
          enableLandmarks: false,
          enableContours: false,
          enableTracking: false,
          performanceMode: FaceDetectorMode.accurate,
        ),
      );
      final List<Face> caras;
      try {
        caras = await detector.processImage(InputImage.fromFilePath(ruta));
      } finally {
        await detector.close();
      }
      if (caras.isEmpty) return const CapturaRostro(CalidadRostro.sinRostro);
      if (caras.length > 1) return const CapturaRostro(CalidadRostro.variosRostros);
      final cara = caras.single;
      final giro = (cara.headEulerAngleY ?? 0).abs();
      final inclinacion = (cara.headEulerAngleZ ?? 0).abs();
      if (giro > _giroMax || inclinacion > _giroMax) {
        return const CapturaRostro(CalidadRostro.noDeFrente);
      }
      final izquierdo = cara.leftEyeOpenProbability;
      final derecho = cara.rightEyeOpenProbability;
      if ((izquierdo != null && izquierdo < _ojosMin) || (derecho != null && derecho < _ojosMin)) {
        return const CapturaRostro(CalidadRostro.ojosCerrados);
      }
      final caja = cara.boundingBox;
      final bytes = await File(ruta).readAsBytes();
      final anchoMin = _anchoMin;
      final recorte = await Isolate.run(
        () => _recortar(bytes, caja.left, caja.top, caja.width, caja.height, anchoMin),
      );
      if (recorte == null) return const CapturaRostro(CalidadRostro.rostroPequeno);
      return CapturaRostro(CalidadRostro.aceptada, recorte);
    } finally {
      LectorPlacaDispositivo._borrar(ruta);
    }
  }

  @override
  Future<void> abrirAjustes() async {
    await openAppSettings();
  }
}

/// Recorta el rostro con margen y lo devuelve en JPEG de 1 MB o menos (ADR-0015, decisión 4).
/// null si el rostro ocupa menos de `anchoMin` del ancho de la foto. Corre en otro isolate.
/// Las coordenadas de ML Kit son las de la imagen derecha (EXIF aplicado): aquí también.
Uint8List? _recortar(Uint8List jpeg, double x, double y, double ancho, double alto, double anchoMin) {
  final decodificada = img.decodeJpg(jpeg);
  if (decodificada == null) throw StateError('La foto no se pudo leer');
  final foto = img.bakeOrientation(decodificada);
  if (ancho < anchoMin * foto.width) return null;
  final margen = 0.35 * math.max(ancho, alto);
  final x0 = math.max(0, (x - margen).floor());
  final y0 = math.max(0, (y - margen).floor());
  final x1 = math.min(foto.width, (x + ancho + margen).ceil());
  final y1 = math.min(foto.height, (y + alto + margen).ceil());
  var recorte = img.copyCrop(foto, x: x0, y: y0, width: x1 - x0, height: y1 - y0);
  if (math.max(recorte.width, recorte.height) > _recorteLadoMax) {
    recorte = recorte.width >= recorte.height
        ? img.copyResize(recorte, width: _recorteLadoMax, interpolation: img.Interpolation.average)
        : img.copyResize(recorte, height: _recorteLadoMax, interpolation: img.Interpolation.average);
  }
  for (var calidad = 90; calidad >= 50; calidad -= 10) {
    final salida = img.encodeJpg(recorte, quality: calidad);
    if (salida.length <= _recorteMaxBytes) return salida;
  }
  throw StateError('El recorte no cabe en 1 MB');
}

/// Ubicación del aviso simulado al 105 (CONTRATO-HU-09 v1.1 §3.1; ADR-0016, ADR-0017).
///
/// - `geolocator` con `forceLocationManager: true`: el `LocationManager` de Android, no el
///   `FusedLocationProviderClient` de Google Play services.
/// - Solo permiso en primer plano, y solo cuando la app lo pide al pulsar el botón (A4).
/// - UNA lectura nueva por llamada, con tiempo máximo; nunca la última ubicación conocida (A5, A7).
/// - Nada se guarda ni se escribe en logs: la lectura vuelve en memoria y nada más (A14).
class UbicacionAvisoDispositivo implements UbicacionAviso {
  @override
  Future<PermisoUbicacion> asegurarPermisoUbicacion() async {
    final actual = await Geolocator.checkPermission();
    if (_concedido(actual)) return PermisoUbicacion.concedido;
    if (actual == LocationPermission.deniedForever ||
        actual == LocationPermission.unableToDetermine) {
      return PermisoUbicacion.denegado;
    }
    final pedido = await Geolocator.requestPermission();
    return _concedido(pedido) ? PermisoUbicacion.concedido : PermisoUbicacion.denegado;
  }

  @override
  Future<LecturaUbicacion?> leerUnaVez({required Duration tiempoMaximo}) async {
    try {
      if (!await Geolocator.isLocationServiceEnabled()) return null;
      final posicion = await Geolocator.getCurrentPosition(
        locationSettings: AndroidSettings(
          forceLocationManager: true,
          accuracy: LocationAccuracy.best,
          timeLimit: tiempoMaximo,
        ),
      ).timeout(tiempoMaximo);
      return LecturaUbicacion(
        latitud: posicion.latitude,
        longitud: posicion.longitude,
        precisionM: posicion.accuracy,
        hora: posicion.timestamp,
      );
    } catch (_) {
      // GPS apagado, sin respuesta a tiempo, permiso retirado o error del sistema: no disponible.
      // Sin registrar el error (podría llevar datos de la ubicación).
      return null;
    }
  }

  static bool _concedido(LocationPermission p) =>
      p == LocationPermission.whileInUse || p == LocationPermission.always;
}
