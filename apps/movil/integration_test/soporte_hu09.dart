// Soporte de integration_test de CONTRATO-HU-09 v1.4 §5 (A4 a A7 con el GPS real) en el S23.
//
// La app arranca con las dependencias REALES: API por NGINX (ok_http), almacén seguro, OCR y la
// ubicación real del borde de la §3.1 (`UbicacionAvisoDispositivo`, la implementación que
// documenta el informe del DEV-A, `informes/DEV-HU-09.md` §1). Ninguna prueba usa la última
// ubicación conocida ni un doble.
//
// El estado del permiso y del GPS lo deja el DEV por adb ANTES de cada archivo (ver la cabecera de
// cada uno y el guion de la sesión del lunes 14-dic). La prueba comprueba ese estado con
// `Geolocator` antes de empezar: si no es el pedido, falla sin tocar nada.
//
// Cómo se corre (lo corre el DEV-A; la clave nunca se escribe en un archivo):
//   flutter test integration_test/<archivo> -d <serie> \
//     --dart-define=API_URL=https://localhost:8443 \
//     --dart-define=CLAVE_PRUEBAS=$env:CLAVE_USUARIOS_PRUEBA
// Nunca con -v (imprimiría la clave).
//
// La bitácora se mira por la API real, como supervisor (GET /v1/bitacora, tipo AVISO_105_SIMULADO).
import 'dart:convert';

import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:geolocator/geolocator.dart';
import 'package:movil_buscador/app.dart';
import 'package:movil_buscador/bordes/bordes.dart';
import 'package:movil_buscador/bordes/dispositivo.dart';
import 'package:ok_http/ok_http.dart';

import '../test/soporte/pantalla.dart';
import 'soporte_hu05.dart'
    show eventosDe, pasosRed, salirSiHaySesionAlEmpezar, tocarVisible, urlApi;

export 'soporte_hu05.dart' show conAgente, horaServidor, pasosRed, sinPalabraProhibida, verificarDefines;

/// CONTRATO-HU-09 "Nombres que no se negocian" (los mismos textos de `test/hu09_test.dart`).
abstract final class A {
  static const avisar = 'Avisar al 105 (simulado)';
  static const registrar = 'Registrar aviso simulado';
  static const cancelar = 'Cancelar';
  static const simulacion = 'SIMULACIÓN';
  static const obteniendo = 'Obteniendo ubicación…';
  static const noFotos = 'No incluye fotos.';
  static const noDisponible = 'Ubicación no disponible.';
  static const sinPermiso = 'Ubicación no disponible: la app no tiene permiso de ubicación.';
  static const registrado = 'Aviso simulado registrado';
  static const volverResultado = 'Volver al resultado';
}

/// La persona mueve el teléfono o toca el diálogo del sistema: esperas largas.
const int pasosHumano = 1800; // 90 s (50 ms por paso)

/// A5/A7: la lectura tiene 10 s como máximo; margen para la UI y el teléfono.
const Duration maximoLectura = Duration(seconds: 10);
const Duration margenLectura = Duration(seconds: 5);

Finder tx(String s) => find.text(s, findRichText: true);
Finder txc(String s) => find.textContaining(s, findRichText: true);
String plano(WidgetTester t) => arbol(t).replaceAll(RegExp(r'\s+'), ' ');

/// Coordenadas con 5 decimales (A5) y cualquier número que parezca una coordenada (A7, A14).
final RegExp coordenada5 = RegExp(r'-?\d{1,3}\.\d{5}(?!\d)');
final RegExp pareceCoordenada = RegExp(r'-?\d{1,3}[.,]\d{4,}');
final RegExp precision = RegExp(r'± ?\d+ m');
final RegExp horaHHMM = RegExp(r'\b([01]\d|2[0-3]):[0-5]\d\b');

/// Arranca la app con las dependencias reales y la ubicación real.
Future<void> arrancarHu09(WidgetTester t) async {
  await t.pumpWidget(MovilBuscadorApp(
    key: UniqueKey(),
    dependencias: Dependencias(
      urlApi: urlApi,
      clienteHttp: OkHttpClient(),
      almacen: AlmacenSeguroDispositivo(),
      lectorPlaca: LectorPlacaDispositivo(),
      ubicacion: UbicacionAvisoDispositivo(),
    ),
  ));
  await t.pump();
  await salirSiHaySesionAlEmpezar(t);
}

/// PLA-05 de ZZA-101 (con requisitoria) con el botón del aviso.
Future<void> consultarPlacaConRequisitoria(WidgetTester t) async {
  await tocarVisible(t, find.text(T.consultarPlaca));
  await esperar(t, find.text(T.motivo), pasos: pasosRed);
  await asentar(t);
  await escribir(t, T.placa, 'ZZA-101');
  await elegirMotivo(t, 'Control vehicular');
  await tocarVisible(t, find.text(T.consultar));
  await esperar(t, txc(T.tiene), pasos: pasosRed);
  await esperar(t, tx(A.avisar), pasos: pasosRed);
  await asentar(t, pasos: 10);
}

/// Pulsa "Avisar al 105 (simulado)" y espera AVI-01 (la tarjeta SIMULACIÓN). Si el sistema muestra
/// AVI-00, la persona lo contesta como diga el guion: por eso la espera es larga. Devuelve la hora
/// en que AVI-01 apareció (con el permiso ya resuelto): desde ahí corren los 10 s de la lectura y
/// es la "Fecha y hora" de A18.
Future<DateTime> abrirAvi01(WidgetTester t) async {
  await tocarVisible(t, tx(A.avisar));
  await esperar(t, txc(A.simulacion), pasos: pasosHumano);
  return DateTime.now();
}

/// Espera que AVI-01 resuelva la ubicación. Devuelve cuánto tardó desde `desde`.
Future<Duration> esperarUbicacion(WidgetTester t, DateTime desde) async {
  await esperarQue(
      t,
      () {
        final p = plano(t);
        return coordenada5.hasMatch(p) || p.contains(A.noDisponible) || p.contains(A.sinPermiso);
      },
      razon: 'AVI-01 no resolvió la ubicación',
      pasos: pasosHumano);
  final tardo = DateTime.now().difference(desde);
  await asentar(t, pasos: 4);
  return tardo;
}

/// Las horas HH:MM de la pantalla están en el minuto de `pulsado` o el siguiente: ninguna lectura
/// ni hora vieja (A5: "la hora de la lectura"; A18: "Fecha y hora" al abrir AVI-01).
void horasRecientes(WidgetTester t, DateTime pulsado) {
  String hm(DateTime d) => '${dosDigitos(d.hour)}:${dosDigitos(d.minute)}';
  final validas = {hm(pulsado), hm(pulsado.add(const Duration(minutes: 1)))};
  final vistas = horaHHMM.allMatches(plano(t)).map((m) => m.group(0)!).toSet();
  expect(vistas, isNotEmpty, reason: 'AVI-01 sin hora');
  expect(vistas.difference(validas), isEmpty,
      reason: 'hay horas que no son del momento de pulsar ($validas): $vistas');
}

/// Registra el aviso (AVI-02) y vuelve al resultado: el botón queda desactivado (A3).
Future<void> registrarYVolver(WidgetTester t) async {
  await tocarVisible(t, tx(A.registrar));
  await esperar(t, tx(A.registrado), pasos: pasosRed);
  await tocarVisible(t, tx(A.volverResultado));
  await esperar(t, txc('${A.registrado} · '), pasos: pasosRed);
}

/// Sale de AVI-01 con "Cancelar" (A9): vuelve al resultado con el botón.
Future<void> cancelar(WidgetTester t) async {
  await tocarVisible(t, tx(A.cancelar));
  await esperar(t, tx(A.avisar), pasos: pasosRed);
  await asentar(t, pasos: 4);
}

/// §2: el AVISO_105_SIMULADO de agente1 desde `desde`, por la API real. Devuelve sus `parametros`.
Future<Map<String, Object?>> unAviso(DateTime desde) async {
  final ev = await eventosDe('agente1', desde, const ['AVISO_105_SIMULADO']);
  expect(ev, hasLength(1), reason: 'se esperaba un AVISO_105_SIMULADO');
  final evento = {...ev.single};
  final ocurridoEn = evento.remove('ocurrido_en');
  final fechaHoraIso = RegExp(
    r'^(\d{4}-\d{2}-\d{2})T([01]\d|2[0-3]):[0-5]\d:[0-5]\d'
    r'(\.\d+)?(Z|[+-]([01]\d|2[0-3]):[0-5]\d)$',
  );
  final fecha = ocurridoEn is String ? fechaHoraIso.firstMatch(ocurridoEn)?.group(1) : null;
  final dia = fecha == null ? null : DateTime.tryParse('${fecha}T00:00:00Z');
  expect(dia != null && dia.toIso8601String().startsWith('${fecha}T'), isTrue,
      reason: 'ocurrido_en debe ser una fecha y hora ISO válida con zona horaria');
  expect(pareceCoordenada.hasMatch(jsonEncode(evento)), isFalse,
      reason: 'coordenadas en la bitácora');
  return (evento['parametros'] as Map).cast<String, Object?>();
}

/// Ningún AVISO_105_SIMULADO de agente1 desde `desde` (A9: salir no registra nada).
Future<void> ningunAviso(DateTime desde) async {
  final ev = await eventosDe('agente1', desde, const ['AVISO_105_SIMULADO']);
  expect(ev, isEmpty, reason: 'se registró un aviso: $ev');
}

/// Comprueba con el sistema el estado que dejó el DEV por adb.
Future<void> precondicionPermiso(LocationPermission esperado, String como) async {
  final real = await Geolocator.checkPermission();
  expect(real, esperado, reason: 'precondición del guion: $como (está en $real)');
}

Future<void> precondicionServicio(bool encendido, String como) async {
  final real = await Geolocator.isLocationServiceEnabled();
  expect(real, encendido, reason: 'precondición del guion: $como (servicio de ubicación = $real)');
}

