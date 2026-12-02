// Dobles de HU-09 (CONTRATO-HU-09 v1.1 §3.1 y §1): el borde `UbicacionAviso` sin GPS, una cámara
// de rostro sin cámara (para llegar a ROS-05 en flutter_test) y la API del aviso con las formas de
// la §1. Van en un archivo aparte para que el resto de las pruebas compile aunque el borde todavía
// no exista.
import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/widgets.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:movil_buscador/bordes/bordes.dart';

import 'dobles.dart';
import 'servidor_falso.dart';

// --- Ubicación (§3.1) ----------------------------------------------------------------------

/// Una lectura de prueba (sintética). Con 6 decimales, para ver que la app muestra 5: redondear o
/// cortar da lo mismo (-12.04637 y -77.04279). La hora es local, para que "hh:mm" no dependa de
/// la zona horaria de la máquina.
final LecturaUbicacion lecturaPrueba = LecturaUbicacion(
  latitud: -12.046371,
  longitud: -77.042791,
  precisionM: 15,
  hora: DateTime(2026, 12, 2, 14, 32, 10),
);
const String latTexto = '-12.04637';
const String lonTexto = '-77.04279';
const String precisionTexto = '± 15 m';
const String horaLecturaTexto = '14:32';

/// Trozos de las coordenadas que nunca pueden salir de la memoria de la app (A14).
const List<String> trozosCoordenadas = ['12.0463', '77.0427', '12,0463', '77,0427'];

/// `UbicacionAviso` sin GPS. Cuenta las llamadas y guarda cada `tiempoMaximo` pedido.
class UbicacionFalsa implements UbicacionAviso {
  /// Respuestas de `asegurarPermisoUbicacion`, en orden; cuando se acaban, `permisoPorDefecto`.
  final List<PermisoUbicacion> permisos = [];
  PermisoUbicacion permisoPorDefecto = PermisoUbicacion.concedido;

  /// Lecturas de `leerUnaVez`, en orden; cuando se acaban, `lecturaPorDefecto`.
  final List<FutureOr<LecturaUbicacion?> Function()> lecturas = [];
  FutureOr<LecturaUbicacion?> Function() lecturaPorDefecto = () => lecturaPrueba;

  int llamadasPermiso = 0;
  final List<Duration> tiemposPedidos = [];
  int get llamadasLectura => tiemposPedidos.length;

  void leera(LecturaUbicacion? l) => lecturas.add(() => l);
  void fallara() => lecturas.add(() => throw StateError('gps'));

  @override
  Future<PermisoUbicacion> asegurarPermisoUbicacion() async {
    llamadasPermiso += 1;
    return permisos.isNotEmpty ? permisos.removeAt(0) : permisoPorDefecto;
  }

  @override
  Future<LecturaUbicacion?> leerUnaVez({required Duration tiempoMaximo}) async {
    tiemposPedidos.add(tiempoMaximo);
    final f = lecturas.isNotEmpty ? lecturas.removeAt(0) : lecturaPorDefecto;
    return await f();
  }
}

// --- Cámara de rostro (solo para llegar a ROS-05) ------------------------------------------

/// JPEG sintético mínimo (no es una foto): lo que devuelve la cámara falsa, no se decodifica.
final Uint8List jpegSintetico = Uint8List.fromList([
  0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x4A, 0x46, 0x49, 0x46, 0x00, 0x01, 0x01, 0x00, 0x00, 0x01,
  0x00, 0x01, 0x00, 0x00, 0xFF, 0xD9,
]);

class CamaraRostroFalsa implements CamaraRostro {
  @override
  Future<PermisoCamara> asegurarPermisoCamara() async => PermisoCamara.concedido;

  @override
  Future<PermisoCamara> permisoActual() async => PermisoCamara.concedido;

  @override
  Widget visorCamara({required bool activo}) =>
      const SizedBox.expand(child: ColoredBox(color: Color(0xFF000000)));

  @override
  Future<CapturaRostro> capturarYEvaluar() async => CapturaRostro(CalidadRostro.aceptada, jpegSintetico);

  @override
  Future<void> abrirAjustes() async {}
}

/// PNG sintético de 1 × 1 (el mismo de hu06_test.dart): la captura y la referencia de REV-02.
const List<int> png1x1 = [
  0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,
  0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01, 0x08, 0x06, 0x00, 0x00, 0x00, 0x1F, 0x15, 0xC4,
  0x89, 0x00, 0x00, 0x00, 0x0D, 0x49, 0x44, 0x41, 0x54, 0x78, 0x9C, 0x63, 0xF8, 0xCF, 0xC0, 0xF0,
  0x1F, 0x00, 0x05, 0x00, 0x01, 0xFF, 0x89, 0x99, 0x3D, 0x1D, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45,
  0x4E, 0x44, 0xAE, 0x42, 0x60, 0x82,
];

// --- Entorno -------------------------------------------------------------------------------

/// `Entorno` con la ubicación (y la cámara de rostro). `conUbicacion: false` deja
/// `Dependencias.ubicacion` en null (§3.1).
class EntornoAviso extends Entorno {
  EntornoAviso({this.conUbicacion = true});

  final bool conUbicacion;
  final UbicacionFalsa ubicacion = UbicacionFalsa();
  final CamaraRostroFalsa camara = CamaraRostroFalsa();

  /// Respuesta de `POST /v1/consultas/rostro` (JSON). El multipart con el JPEG no pasa por el
  /// servidor falso, que lee los cuerpos como texto.
  Map<String, Object?>? respuestaRostro;
  int postsRostro = 0;

  late final http.Client cliente = MockClient((req) async {
    if (req.method == 'POST' && req.url.path == '/v1/consultas/rostro' && respuestaRostro != null) {
      postsRostro += 1;
      return http.Response.bytes(utf8.encode(jsonEncode(respuestaRostro)), 200,
          headers: const {'content-type': 'application/json; charset=utf-8', 'x-id-traza': 'traza-prueba'});
    }
    final copia = http.Request(req.method, req.url)
      ..headers.addAll(req.headers)
      ..bodyBytes = req.bodyBytes;
    return http.Response.fromStream(await servidor.cliente.send(copia));
  });

  @override
  Dependencias get dependencias => Dependencias(
        urlApi: urlApi,
        clienteHttp: cliente,
        almacen: almacen,
        lectorPlaca: lector,
        camaraRostro: camara,
        ubicacion: conUbicacion ? ubicacion : null,
      );
}

// --- API del aviso (§1) --------------------------------------------------------------------

const String registradoEnPrueba = '2026-12-02T19:33:00Z';

/// `GET` y `POST /v1/consultas/{cid}/aviso-105` con estado: después de un 201 (o con
/// `registradoEn` puesto) el `GET` dice `habilitado: false` con `registrado_en`.
class AvisoFalso {
  AvisoFalso(this.servidor, this.cid, {required this.tipo, this.mensaje, this.habilitada = true, this.registradoEn});

  final ServidorFalso servidor;
  final String cid;
  final String tipo;

  /// `mensaje` de la §1.1 cuando la consulta está habilitada.
  final Map<String, Object?>? mensaje;
  bool habilitada;
  String? registradoEn;

  /// Si no es null, reemplaza la respuesta del `GET` / `POST`.
  Manejador? respuestaGet;
  Manejador? respuestaPost;

  String get ruta => '/v1/consultas/$cid/aviso-105';

  Map<String, Object?> get vista => {
        'consulta_id': cid,
        'tipo': tipo,
        'habilitado': habilitada && registradoEn == null,
        'registrado_en': registradoEn,
        'mensaje': habilitada ? mensaje : null,
      };

  List<Llamada> get gets => servidor.a('GET $ruta');
  List<Llamada> get posts => servidor.a('POST $ruta');

  void instalar() {
    servidor.rutas['GET $ruta'] = (ll) => respuestaGet != null ? respuestaGet!(ll) : Resp(200, vista);
    servidor.rutas['POST $ruta'] = (ll) {
      if (respuestaPost != null) return respuestaPost!(ll);
      if (registradoEn != null) {
        return errorApi(409, 'AVISO_YA_REGISTRADO', 'Esta consulta ya tiene un aviso simulado registrado');
      }
      if (!habilitada) return errorApi(409, 'AVISO_NO_HABILITADO', 'Esta consulta no permite el aviso simulado');
      registradoEn = registradoEnPrueba;
      return Resp(201, {'consulta_id': cid, 'registrado_en': registradoEn});
    };
  }
}

Map<String, Object?> mensajePlaca(String placa) => {'placa': placa, 'candidatos': null};

Map<String, Object?> mensajeRostro(List<(String, String)> candidatos) => {
      'placa': null,
      'candidatos': [
        for (var i = 0; i < candidatos.length; i++)
          {'orden': i + 1, 'codigo_requisitoria': candidatos[i].$1, 'nombre': candidatos[i].$2},
      ],
    };
