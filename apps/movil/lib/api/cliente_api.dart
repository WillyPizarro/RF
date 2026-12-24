import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart';

/// Estado HTTP y cuerpo JSON (o null si no hay cuerpo o no es JSON).
class RespuestaApi {
  const RespuestaApi(this.estado, this.cuerpo, [this.imagen]);

  final int estado;
  final Object? cuerpo;

  /// Los bytes del cuerpo si es una imagen (`image/*`, HU-06). Solo en memoria.
  final Uint8List? imagen;

  /// El cuerpo como objeto JSON, o null.
  Map<String, Object?>? get objeto {
    final c = cuerpo;
    return c is Map<String, Object?> ? c : null;
  }

  /// `codigo` del cuerpo de error de la API, o null.
  String? get codigo {
    final c = objeto?['codigo'];
    return c is String ? c : null;
  }
}

/// Llama a la API por el `http.Client` inyectado (ADR-0001: la app solo habla con la API;
/// CONTRATO-MIGRACION-FLUTTER §2: toda la red pasa por `clienteHttp`).
///
/// Sin caché HTTP de ningún tipo (ADR-0013, CONTRATO-HU-04 v6 §6). Un error de red lanza: nunca
/// se convierte en un resultado (AGENTS.md regla 7).
class ClienteApi {
  ClienteApi({required String urlApi, required http.Client clienteHttp})
      : _base = urlApi.replaceFirst(RegExp(r'/+$'), ''),
        _http = clienteHttp;

  final String _base;
  final http.Client _http;

  Future<RespuestaApi> llamar(
    String ruta, {
    String metodo = 'GET',
    Object? cuerpo,
    String? token,
    Future<void>? cancelarAutomatica,
  }) async {
    final cabeceras = <String, String>{'Accept': 'application/json'};
    if (cuerpo != null) cabeceras['Content-Type'] = 'application/json';
    if (token != null) cabeceras['Authorization'] = 'Bearer $token';
    final uri = Uri.parse('$_base$ruta');
    final http.Response respuesta;
    if (cancelarAutomatica != null) {
      final pedido = http.AbortableRequest(metodo, uri, abortTrigger: cancelarAutomatica)
        ..headers.addAll(cabeceras)
        ..headers['X-Consulta-Automatica'] = '1';
      if (cuerpo != null) pedido.bodyBytes = utf8.encode(jsonEncode(cuerpo));
      respuesta = await http.Response.fromStream(await _http.send(pedido));
    } else if (metodo == 'POST') {
      respuesta = await _http.post(
        uri,
        headers: cabeceras,
        body: cuerpo == null ? null : utf8.encode(jsonEncode(cuerpo)),
      );
    } else {
      respuesta = await _http.get(uri, headers: cabeceras);
    }
    return _interpretar(respuesta);
  }

  /// POST multipart/form-data con un archivo JPEG (POST /v1/consultas/rostro, CONTRATO-HU-05 §1).
  /// El archivo viaja solo en memoria. `limite` corta toda la solicitud (decisión 5: 15 s en la
  /// app); al cortarse lanza, y quien llama lo trata como error, nunca como resultado.
  Future<RespuestaApi> enviarFormulario(
    String ruta, {
    required Map<String, String> campos,
    required String campoArchivo,
    required Uint8List archivo,
    required String token,
    required Duration limite,
  }) async {
    final pedido = http.MultipartRequest('POST', Uri.parse('$_base$ruta'))
      ..headers['Accept'] = 'application/json'
      ..headers['Authorization'] = 'Bearer $token'
      ..fields.addAll(campos)
      ..files.add(http.MultipartFile.fromBytes(
        campoArchivo,
        archivo,
        filename: 'captura.jpg',
        contentType: MediaType('image', 'jpeg'),
      ));
    final respuesta = await () async {
      return http.Response.fromStream(await _http.send(pedido));
    }()
        .timeout(limite);
    return _interpretar(respuesta);
  }

  static RespuestaApi _interpretar(http.Response respuesta) {
    final tipo = respuesta.headers['content-type'] ?? '';
    if (respuesta.statusCode == 200 && tipo.startsWith('image/')) {
      return RespuestaApi(respuesta.statusCode, null, respuesta.bodyBytes);
    }
    Object? json;
    try {
      json = respuesta.bodyBytes.isEmpty ? null : jsonDecode(utf8.decode(respuesta.bodyBytes));
    } catch (_) {
      json = null;
    }
    return RespuestaApi(respuesta.statusCode, json);
  }
}
