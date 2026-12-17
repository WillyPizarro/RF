// CONTRATO-HU-12 §4 bis y ENCARGO-HU-12 adenda 8. Canal de vibración, permiso y fallas al vibrar.
// Los nombres del canal, el método y la función son los que no se negocian (adenda 8).
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:movil_buscador/bordes/dispositivo.dart';

import 'hu12_test.dart'
    show Prueba, ala03, caso1, caso2, caso3, colaCon, conReloj, consultas, consultasCon, cola, nuevos, numero, revisada, revisada1;
import 'hu06_test.dart' show cid1;

const canal = MethodChannel('pe.prototipo.movilbuscador/vibracion');

/// Registra las llamadas al canal. Con `error`, el lado de Android falla.
List<MethodCall> escucharCanal(WidgetTester t, {Object? error}) {
  final llamadas = <MethodCall>[];
  final mensajero = t.binding.defaultBinaryMessenger;
  mensajero.setMockMethodCallHandler(canal, (llamada) async {
    llamadas.add(llamada);
    if (error != null) throw error;
    return null;
  });
  addTearDown(() => mensajero.setMockMethodCallHandler(canal, null));
  return llamadas;
}

void soloVibrar(List<MethodCall> llamadas, int veces) {
  expect(llamadas.map((l) => l.method), List.filled(veces, 'vibrar'));
  expect(llamadas.map((l) => l.arguments), everyElement(isNull), reason: 'vibrar va sin argumentos');
}

/// Permisos que declara un manifiesto, sin los comentarios ni los que se quitan con `tools:node`.
List<String> permisos(String ruta) {
  final xml = File(ruta).readAsStringSync().replaceAll(RegExp(r'<!--.*?-->', dotAll: true), '');
  return RegExp(r'<uses-permission\b[^>]*>', dotAll: true)
      .allMatches(xml)
      .map((m) => m.group(0)!)
      .where((e) => !e.contains('tools:node="remove"'))
      .map((e) => RegExp(r'android:name="([^"]+)"').firstMatch(e)!.group(1)!)
      .toList();
}

void main() {
  group('§4 bis · canal', () {
    testWidgets('vibrarAviso llama una sola vez a vibrar, sin argumentos', (t) async {
      final llamadas = escucharCanal(t);
      await vibrarAviso();
      soloVibrar(llamadas, 1);
    });

    conReloj('una vibración por actualización, aunque traiga dos casos, y ninguna sin novedades', (t) async {
      final llamadas = escucharCanal(t);
      final p = Prueba(t, 'revisor');
      await p.abrir(vibrar: vibrarAviso);
      await p.ingresarAlInicio();
      soloVibrar(llamadas, 0);
      p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2, caso3]);
      await p.avanzar();
      expect(find.text(nuevos(2)), findsOneWidget);
      soloVibrar(llamadas, 1);
      await p.avanzar();
      soloVibrar(llamadas, 1);
    });
  });

  group('§4 bis · un error al vibrar no quita el aviso ni cierra la sesión', () {
    for (final (nombre, error) in <(String, Object?)>[
      ('Android responde con error', PlatformException(code: 'error', message: 'sin vibrador')),
      ('el canal no existe', null),
    ]) {
      // Sin manejador, el canal falla con MissingPluginException.
      List<MethodCall>? preparar(WidgetTester t) => error == null ? null : escucharCanal(t, error: error);

      conReloj('revisor, $nombre', (t) async {
        final llamadas = preparar(t);
        final p = Prueba(t, 'revisor');
        await p.abrir(vibrar: vibrarAviso);
        await p.ingresarAlInicio();
        p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2]);
        await p.avanzar();
        expect(t.takeException(), isNull);
        p.aviso(ala03, veces: 0);
        expect(find.text(p.inicio), findsOneWidget);
        expect(find.text(numero(2)), findsOneWidget);
        if (llamadas != null) soloVibrar(llamadas, 1);

        // La consulta automática sigue y el aviso se actualiza.
        p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2, caso3]);
        await p.avanzar();
        expect(t.takeException(), isNull);
        p.aviso(nuevos(2), veces: 0);
        expect(find.text(p.inicio), findsOneWidget);
        expect(p.sondeos, hasLength(3));
        expect(p.servidor.a('POST /v1/auth/logout'), isEmpty);
        if (llamadas != null) soloVibrar(llamadas, 2);
      });

      conReloj('agente, $nombre', (t) async {
        final llamadas = preparar(t);
        final p = Prueba(t, 'agente');
        await p.abrir(vibrar: vibrarAviso);
        await p.ingresarAlInicio();
        p.servidor.rutas[consultas] = (_) => consultasCon([revisada1]);
        await p.avanzar();
        expect(t.takeException(), isNull);
        p.aviso(revisada(cid1), veces: 0);
        expect(find.text(p.inicio), findsOneWidget);
        await p.avanzar();
        expect(p.sondeos, hasLength(3));
        expect(p.servidor.a('POST /v1/auth/logout'), isEmpty);
        if (llamadas != null) soloVibrar(llamadas, 1);
      });
    }
  });

  group('§4 bis · repositorio', () {
    const manifiesto = 'android/app/src/main/AndroidManifest.xml';

    test('el manifiesto principal declara VIBRATE una vez', () {
      expect(permisos(manifiesto).where((p) => p == 'android.permission.VIBRATE'), hasLength(1));
    });

    test('VIBRATE es el único permiso que se agrega a los del APK de M-19', () {
      // Leídos con `aapt dump permissions` del APK de M-19, sha256 ca8237dd2610….
      const deM19 = {
        'android.permission.INTERNET',
        'android.permission.CAMERA',
        'android.permission.ACCESS_FINE_LOCATION',
        'android.permission.ACCESS_COARSE_LOCATION',
        'android.permission.ACCESS_NETWORK_STATE',
      };
      expect(permisos(manifiesto).toSet().difference(deM19), {'android.permission.VIBRATE'});
    });

    test('main.dart pasa vibrarAviso y ya no usa HapticFeedback', () {
      final codigo = File('lib/main.dart')
          .readAsLinesSync()
          .where((l) => !l.trimLeft().startsWith('//'))
          .join('\n');
      expect(RegExp(r'\bvibrar\s*:\s*vibrarAviso\s*[,)]').allMatches(codigo), hasLength(1));
      expect(codigo, isNot(contains('HapticFeedback')));
    });

    test('sin paquetes de vibración', () {
      final paquetes = File('pubspec.yaml')
          .readAsLinesSync()
          .where((l) => RegExp(r'^  [a-z0-9_]*(vibra|haptic)[a-z0-9_]*:').hasMatch(l));
      expect(paquetes, isEmpty);
    });
  });
}
