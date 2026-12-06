// Soporte de los recorridos R1 a R8 de CONTRATO-HU-05 v1.3 §9.1 (integration_test en el S23).
//
// La app arranca con las dependencias REALES (API por NGINX, ok_http, almacén seguro, ML Kit) y
// con la **cámara de prueba** del DEV (decisión 17): `CamaraRostroDispositivo.deCarpeta(ruta)`,
// que lee `ruta/siguiente` en cada "Capturar". Las fotos se cargan con `adb push` desde
// PRUEBAS_ROSTROS_DIR (fuera del repositorio) y se borran al terminar: ver el guion
// `pruebas/datos/GUION-HU05-HU06-dispositivo.md`.
//
// Cómo se corre (lo corre el DEV; la clave nunca se escribe en un archivo):
//   flutter test integration_test/hu05_rostro_test.dart -d <serie> \
//     --dart-define=API_URL=https://localhost:8443 \
//     --dart-define=CLAVE_PRUEBAS=$env:CLAVE_USUARIOS_PRUEBA
//
// La bitácora se mira por la API real, como supervisor (GET /v1/bitacora, CONTRATO-HU-07 §2),
// con la hora del servidor (cabecera Date) para acotar cada recorrido.
import 'dart:convert';

import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http_parser/http_parser.dart' show parseHttpDate;
import 'package:movil_buscador/app.dart';
import 'package:movil_buscador/bordes/bordes.dart';
import 'package:movil_buscador/bordes/dispositivo.dart';
import 'package:ok_http/ok_http.dart';

import '../test/soporte/pantalla.dart';

const String urlApi = String.fromEnvironment('API_URL');
const String clavePruebas = String.fromEnvironment('CLAVE_PRUEBAS');
const String carpetaRostros = String.fromEnvironment(
  'CARPETA_ROSTROS',
  defaultValue: '/storage/emulated/0/Android/data/pe.prototipo.movilbuscador/files/rostros-prueba',
);

/// Fotos que espera cada recorrido (las prepara el TESTER en PRUEBAS_ROSTROS_DIR; ver el guion).
abstract final class Foto {
  static const sinRostro = 'r1_sin_rostro.jpg';
  static const dosRostros = 'r1_dos_rostros.jpg';
  static const inclinado = 'r1_inclinado.jpg';
  static const ojosCerrados = 'r1_ojos_cerrados.jpg';
  static const pequeno = 'r1_pequeno.jpg';
  static const candidato = 'r2_candidato.jpg';
  static const noConcluyente = 'r2_no_concluyente.jpg'; // opcional: "si el set lo permite"
  static const sinCoincidencia = 'r2_sin_coincidencia.jpg';
  static const borrosa = 'r3_borrosa.jpg';
}

/// Textos de CONTRATO-HU-05 §6 y "Nombres que no se negocian".
abstract final class R {
  static const verificar = 'Verificar rostro';
  static const paso1 = '1 de 2';
  static const paso2 = '2 de 2';
  static const continuar = 'Continuar a cámara';
  static const guia = 'Rostro de frente, buena luz.';
  static const capturar = 'Capturar';
  // v1.7 §6: botón de la explicación de ML Kit (a pedido) y su tarjeta (texto de la decisión 12).
  static const botonMlKit = 'Datos que usa ML Kit';
  static const avisoTitulo = 'Antes de capturar el rostro';
  static const avisoTexto =
      'Para revisar la calidad de la foto, la app usa ML Kit, una herramienta de Google que funciona en '
      'este teléfono. Según Google, ML Kit no le envía la foto del rostro ni los datos de la detección, '
      'pero sí le envía datos técnicos del teléfono y de uso, y un código de esta instalación.';
  static const entendido = 'Entendido';
  static const noEnviada = 'La captura no se envió a comparar.';
  static const repetir = 'Repetir captura';
  static const sinRostro = 'No se detectó un rostro';
  static const varios = 'Hay más de una persona en la foto';
  static const variosNota = 'Acérquese a una sola persona y repita la captura.';
  static const frente = 'Mire de frente';
  static const ojos = 'Abra los ojos';
  static const acerquese = 'Acérquese más';
  static const borrosa = 'Imagen borrosa';
  static const luz = 'Más luz';
  static const comparando = 'Comparando con la lista de prueba…';
  static const posible = 'Posible coincidencia — requiere revisión';
  static const noEsIdent = 'Esto no es una identificación. Un revisor debe validar la coincidencia.';
  static const pendiente = 'Estado: Pendiente de revisión';
  static const noConcluyente = 'No concluyente — verifique por otros medios';
  static const sinCoincidencia = 'Sin coincidencia en la lista consultada';
  static const soloLista = 'La comparación se hizo solo contra la lista disponible.';
  static const errorVerif = 'No se pudo completar la verificación; intente nuevamente';
  static const nueva = 'Nueva verificación';
  static const sinPermiso = 'La app no tiene permiso para usar la cámara.';
  static const sinPermiso2 = 'Sin ese permiso no se puede verificar el rostro.';
  static const comoDar = 'Para darlo: Ajustes › Aplicaciones › Movil Buscador › Permisos › Cámara.';
  static const abrirAjustes = 'Abrir ajustes';
  static const volverInicio = 'Volver al inicio';
}

/// Esperas largas: en el teléfono hay ML Kit, red y el motor reales (la app corta a los 15 s).
const int pasosRed = 500; // 25 s

void verificarDefines() {
  expect(urlApi, isNotEmpty, reason: 'falta --dart-define=API_URL');
  expect(clavePruebas, isNotEmpty, reason: 'falta --dart-define=CLAVE_PRUEBAS');
}

/// Arranca la app con las dependencias reales y la cámara de prueba.
Future<CamaraRostroDispositivo> arrancar(WidgetTester t) async {
  final camara = CamaraRostroDispositivo.deCarpeta(carpetaRostros);
  await t.pumpWidget(MovilBuscadorApp(
    key: UniqueKey(),
    dependencias: Dependencias(
      urlApi: urlApi,
      clienteHttp: OkHttpClient(),
      almacen: AlmacenSeguroDispositivo(),
      lectorPlaca: LectorPlacaDispositivo(),
      camaraRostro: camara,
    ),
  ));
  await t.pump();
  await salirSiHaySesionAlEmpezar(t); // M-19: un archivo anterior pudo dejar la sesión guardada
  return camara;
}

/// M-19: al arrancar, si la app retomó una sesión que dejó otro archivo (CONTRATO-MIGRACION-FLUTTER §1.2),
/// sale con "Salir" hasta ver AUTH-01. Sin "atrás": en la pantalla raíz cerraría la app. No lanza.
Future<void> salirSiHaySesionAlEmpezar(WidgetTester t) async {
  try {
    for (var i = 0; i < pasosRed; i++) {
      if (find.text(T.ingresar).evaluate().isNotEmpty) return;
      if (find.text(T.salir).hitTestable().evaluate().isNotEmpty) break;
      await t.pump(const Duration(milliseconds: 50));
    }
    if (find.text(T.salir).hitTestable().evaluate().isEmpty) return;
    await t.tap(find.text(T.salir).hitTestable().first, warnIfMissed: false);
    for (var i = 0; i < pasosRed && find.text(T.ingresar).evaluate().isEmpty; i++) {
      await t.pump(const Duration(milliseconds: 50));
    }
  } catch (_) {
    // Solo limpieza: si falla, el caso falla después con su propia aserción.
  }
}

Future<void> entrarComoAgente(WidgetTester t, [String usuario = 'agente1']) async {
  await ingresar(t, usuario, clavePruebas);
  await esperar(t, find.text(R.verificar), pasos: pasosRed);
}

/// M-13 (b): entra como `usuario`, corre `cuerpo` y **siempre** sale de la sesión, aunque `cuerpo` falle.
/// Si no, el caso siguiente encuentra la sesión guardada y la app la retoma sin AUTH-01
/// (CONTRATO-MIGRACION-FLUTTER §1.2). No cambia ningún texto ni aserción del caso.
Future<void> conAgente(WidgetTester t, Future<void> Function() cuerpo, [String usuario = 'agente1']) async {
  await entrarComoAgente(t, usuario);
  try {
    await cuerpo();
  } finally {
    await salirSiHaySesion(t);
  }
}

/// Sale de la sesión si la hay (vuelve al inicio con "atrás" y toca "Salir"). No lanza: si la prueba ya
/// falló, el error que se informa es el del caso, no el de la salida.
Future<void> salirSiHaySesion(WidgetTester t) async {
  try {
    for (var i = 0; i < 6; i++) {
      if (find.text(T.ingresar).evaluate().isNotEmpty) return;
      if (find.text(T.salir).hitTestable().evaluate().isNotEmpty) break;
      await atras(t);
    }
    if (find.text(T.salir).hitTestable().evaluate().isEmpty) return;
    await t.tap(find.text(T.salir).hitTestable().first, warnIfMissed: false);
    for (var i = 0; i < pasosRed && find.text(T.ingresar).evaluate().isEmpty; i++) {
      await t.pump(const Duration(milliseconds: 50));
    }
  } catch (_) {
    // La salida es solo limpieza entre casos.
  }
}

/// HOME-01 → ROS-01 (motivo "Operativo") → ROS-02 (v1.7: sin aviso automático; no se toca nada).
Future<void> irAlVisor(WidgetTester t) async {
  await tocar(t, R.verificar);
  await esperarTexto(t, R.paso1);
  await elegirMotivo(t, 'Operativo');
  await tocar(t, R.continuar);
  await esperar(t, find.text(R.capturar), pasos: pasosRed);
}

/// Fija la foto de la cámara de prueba y toca "Capturar".
Future<void> capturar(WidgetTester t, CamaraRostroDispositivo camara, String foto) async {
  camara.siguiente = foto;
  await tocar(t, R.capturar);
}

/// Espera la primera de las pantallas finales de ROS-03 a ROS-08 y devuelve su texto principal.
Future<String> resultado(WidgetTester t) async {
  const finales = [R.noEnviada, R.posible, R.noConcluyente, R.sinCoincidencia, R.errorVerif];
  await esperarQue(t, () => finales.any((x) => find.text(x).evaluate().isNotEmpty),
      razon: 'ninguna pantalla de resultado', pasos: pasosRed);
  return finales.firstWhere((x) => find.text(x).evaluate().isNotEmpty);
}

void sinPalabraProhibida(WidgetTester t) =>
    expect(arbol(t).toLowerCase().contains(raizProhibida), isFalse, reason: 'palabra prohibida');

// --- API real, como supervisor -----------------------------------------------------------------

final http.Client _cli = OkHttpClient();

/// La hora del servidor (cabecera Date), para acotar la bitácora sin depender del reloj del teléfono.
Future<DateTime> horaServidor() async {
  final r = await _cli.get(Uri.parse('$urlApi/v1/salud'));
  return parseHttpDate(r.headers['date']!);
}

Future<String> _tokenSupervisor() async {
  final r = await _cli.post(Uri.parse('$urlApi/v1/auth/login'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'usuario': 'supervisor1', 'clave': clavePruebas}));
  expect(r.statusCode, 200, reason: 'login de supervisor1: ${r.body}');
  return (jsonDecode(r.body) as Map)['token_acceso'] as String;
}

/// Eventos de `usuario` entre `desde` (incluido) y `hasta` (excluido), de los tipos de HU-05.
Future<List<Map<String, Object?>>> eventosRostro(String usuario, DateTime desde, DateTime hasta,
    {List<String> tipos = const ['CONSULTA_ROSTRO', 'CAPTURA_RECHAZADA', 'ERROR_FUENTE']}) async {
  final token = await _tokenSupervisor();
  final eventos = <Map<String, Object?>>[];
  for (final tipo in tipos) {
    final q = {
      'usuario': usuario,
      'desde': desde.toUtc().toIso8601String(),
      'hasta': hasta.toUtc().toIso8601String(),
      'tipo': tipo,
      'limite': '100',
    };
    final r = await _cli.get(Uri.parse('$urlApi/v1/bitacora').replace(queryParameters: q),
        headers: {'Authorization': 'Bearer $token'});
    expect(r.statusCode, 200, reason: 'GET /v1/bitacora: ${r.body}');
    eventos.addAll(((jsonDecode(r.body) as Map)['registros'] as List).cast<Map<String, Object?>>());
  }
  return eventos;
}

/// Un rango que cubre lo que pasó desde `desde` hasta ahora (con 2 s de margen por la resolución
/// de la cabecera Date).
Future<List<Map<String, Object?>>> eventosDesde(String usuario, DateTime desde) async =>
    eventosRostro(usuario, desde.subtract(const Duration(seconds: 1)),
        (await horaServidor()).add(const Duration(seconds: 2)));

/// Eventos de `usuario` desde `desde` hasta ahora, de los `tipos` pedidos (HU-06: DECISION_REVISION, …).
Future<List<Map<String, Object?>>> eventosDe(String usuario, DateTime desde, List<String> tipos) async =>
    eventosRostro(usuario, desde.subtract(const Duration(seconds: 1)), (await horaServidor()).add(const Duration(seconds: 2)),
        tipos: tipos);

// --- HU-06 (CONTRATO-HU-06 v1.2, "Nombres que no se negocian") ----------------------------------

abstract final class V {
  static const pendientes = 'Pendientes de revisión';
  static const captura = 'CAPTURA';
  static const referencia = 'REFERENCIA';
  static const descartar = 'Descartar';
  static const motivoDecision = 'Motivo de la decisión *';
  static const guardar = 'Guardar decisión';
  static const elija = 'Elija una decisión';
  static const registrada = 'Decisión registrada';
  static const volverPendientes = 'Volver a pendientes';
  static const misVerif = 'Mis verificaciones';
  static const revisada = 'Revisada';
  static const vencida = 'No concluyente — verifique por otros medios';
  static const pendRev = 'Pendiente de revisión';
  static const resultadoInicial = 'Resultado inicial:';
  static const revDescartada = 'Revisión: coincidencia descartada por el revisor';
}

/// "V-xxxx": los últimos 4 caracteres de `consulta_id` (CONTRATO-HU-06 decisión 11).
String corto(String consultaId) => 'V-${consultaId.substring(consultaId.length - 4)}';

Finder txc(String s) => find.textContaining(s, findRichText: true);

final RegExp _codigoV = RegExp(r'V-[0-9A-Za-z]{4}');

/// Textos de un subárbol (solo `RichText`: cada `Text` se dibuja con uno, así no se cuenta dos veces).
List<String> _textos(Element raiz) {
  final out = <String>[];
  void visitar(Element e) {
    final w = e.widget;
    if (w is RichText) out.add(w.text.toPlainText());
    e.visitChildren(visitar);
  }

  visitar(raiz);
  return out;
}

/// M-22: la fila de VER-01 de `v` ("V-xxxx"), por lo que se ve: el ancestro más chico de ese texto que tiene
/// un estado de VER-01 y un solo "V-xxxx". Sin fila, el `Finder` no encuentra nada (y la prueba lo exige antes).
Finder filaDe(String v) {
  const estados = [V.pendRev, V.revisada, V.vencida];
  final textos = txc(v).evaluate();
  Element? fila;
  if (textos.isNotEmpty) {
    textos.first.visitAncestorElements((a) {
      final ts = _textos(a);
      if (ts.fold<int>(0, (n, x) => n + _codigoV.allMatches(x).length) > 1) return false;
      if (ts.any((x) => estados.any(x.contains))) {
        fila = a;
        return false;
      }
      return true;
    });
  }
  return find.byElementPredicate((e) => identical(e, fila), description: 'fila de $v en VER-01');
}

Finder enFila(String v, String texto) => find.descendant(of: filaDe(v), matching: txc(texto));

/// Toca un texto aunque esté más abajo en una lista con desplazamiento.
Future<void> tocarVisible(WidgetTester t, Finder f) async {
  await esperar(t, f, pasos: pasosRed);
  if (f.hitTestable().evaluate().isEmpty) {
    await t.ensureVisible(f.last);
    await t.pump();
  }
  await t.tap(f.hitTestable().first, warnIfMissed: false);
  await t.pump();
}

/// Desde cualquier pantalla del agente o del revisor: vuelve al inicio y toca "Salir".
Future<void> salirDeLaSesion(WidgetTester t) async {
  for (var i = 0; i < 6 && find.text(T.salir).hitTestable().evaluate().isEmpty; i++) {
    await atras(t);
  }
  await esperar(t, find.text(T.salir), pasos: pasosRed);
  await tocar(t, T.salir);
  await esperarTexto(t, T.ingresar);
  await asentar(t);
}

/// `agente1` deja un candidato con la cámara de prueba (r2_candidato.jpg) y devuelve su `consulta_id`,
/// leído de la bitácora como supervisor (el evento CONSULTA_ROSTRO con resultado candidato).
Future<String> dejarCandidato(WidgetTester t, CamaraRostroDispositivo camara) async {
  final desde = await horaServidor();
  await irAlVisor(t);
  await capturar(t, camara, Foto.candidato);
  expect(await resultado(t), R.posible, reason: 'r2_candidato.jpg no dio candidato');
  final ev = (await eventosDesde('agente1', desde))
      .where((e) => e['tipo_evento'] == 'CONSULTA_ROSTRO' && e['resultado'] == 'candidato')
      .toList();
  expect(ev, hasLength(1), reason: 'CONSULTA_ROSTRO candidato: $ev');
  final cid = ev.single['consulta_id'] as String?;
  expect(cid, isNotNull);
  return cid!;
}

/// Imágenes dibujadas en pantalla (REV-02): `RawImage` con imagen.
Finder imagenesDibujadas() => find.byWidgetPredicate((w) => w is RawImage && w.image != null,
    description: 'imágenes dibujadas (RawImage con imagen)');

