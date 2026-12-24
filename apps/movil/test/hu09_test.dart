// CONTRATO-HU-09 v1.3 §3 (A1 a A19) y §2 (BIT-01 y BIT-02), de caja negra contra la §3.1 (el borde
// `UbicacionAviso`, con un doble) y la §1 (la API del aviso, con `MockClient`). ENCARGO-HU-09 M-1,
// M-2, M-5 (v1.2: A13, A16 a A19 y el ID en BIT-02) y M-6 (v1.3: el prefijo del ID sale de
// `parametros.tipo`).
// Lo que necesita el GPS real, los permisos del APK o la red del teléfono va en integration_test y
// en la sesión del S23 (§5), más adelante.
import 'dart:async';

import 'package:clock/clock.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'package:movil_buscador/bordes/bordes.dart' show LecturaUbicacion, PermisoUbicacion;

import 'soporte/dobles_hu09.dart';
import 'soporte/pantalla.dart';
import 'soporte/servidor_falso.dart';

/// CONTRATO-HU-09 "Nombres que no se negocian" y los textos de la tabla de la §3.
abstract final class A {
  static const avisar = 'Avisar al 105 (simulado)';
  static const registrar = 'Registrar aviso simulado';
  static const cancelar = 'Cancelar';
  static const simulacion = 'SIMULACIÓN';
  static const textoSimulacion =
      'Esto no llama ni envía nada al 105 ni a ninguna central. Solo se muestra en este celular.';
  static const mensajeEnviaria = 'Mensaje que se enviaría';
  static const obteniendo = 'Obteniendo ubicación…';
  static const noFotos = 'No incluye fotos.';
  static const posible = 'Posible coincidencia — requiere revisión';
  static const noDisponible = 'Ubicación no disponible.';
  static const sinPermiso = 'Ubicación no disponible: la app no tiene permiso de ubicación.';
  static const registrado = 'Aviso simulado registrado';
  static String registradoA(String hhmm) => '$registrado · $hhmm';
  static const noSeEnvio = 'No se envió nada a ninguna central. Quedó en la bitácora.';
  static const volverResultado = 'Volver al resultado';
  static const noSePudo = 'No se pudo registrar el aviso simulado; intente nuevamente.';
  static const reintentar = 'Reintentar';
  static const volver = 'Volver';
  static const etiquetaBitacora = 'Aviso simulado al 105';
  static const ubicSi = 'Ubicación disponible: sí';
  static const ubicNo = 'Ubicación disponible: no';
  // v1.2, A13
  static const preparar = 'No se pudo preparar el aviso simulado al 105; intente nuevamente';
  static const prepararVer02 = 'No se pudieron cargar los datos de la persona ni el aviso simulado al 105; intente nuevamente';
  static const reintentarEtiqueta = 'Reintentar, aviso al 105 (simulado)';
  static const comprobando = 'Comprobando…';
}

/// Textos de HU-05 y HU-06 que se usan para llegar a ROS-05, VER-02 y REV-02/REV-04.
abstract final class H {
  static const verificar = 'Verificar rostro';
  static const paso1 = '1 de 2';
  static const continuar = 'Continuar a cámara';
  static const capturar = 'Capturar';
  static const misVerif = 'Mis verificaciones';
  static const resultadoInicial = 'Resultado inicial:';
  static const pendientes = 'Pendientes de revisión';
  static const confirmar = 'Confirmar coincidencia';
  static const motivoDecision = 'Motivo de la decisión *';
  static const guardar = 'Guardar decisión';
  static const registrada = 'Decisión registrada';
}

const String cidV = '0d6f3a2e-0000-4000-8000-00000000a1b2';
String corto(String cid) => 'V-${cid.substring(cid.length - 4)}';

/// Consulta de placa (A18: "C-" y los últimos 4 caracteres → "C-0118", como el wireframe).
const String cidP = '7b1e9c40-0000-4000-8000-000000000118';
const String idP = 'C-0118';
const String idV = 'V-a1b2';

String hhmm(String iso) {
  final d = DateTime.parse(iso).toLocal();
  return '${dosDigitos(d.hour)}:${dosDigitos(d.minute)}';
}

const List<(String, String)> tresCandidatos = [
  ('REQ-SINT-0051', 'Persona Sintética 05-1'),
  ('REQ-SINT-0052', 'Persona Sintética 05-2'),
  ('REQ-SINT-0053', 'Persona Sintética 05-3'),
];

// --- Búsqueda (como en hu06_test.dart: RichText, texto normalizado y desplazamiento) ---------

Finder tx(String s) => find.text(s, findRichText: true);
Finder txc(String s) => find.textContaining(s, findRichText: true);
String plano(WidgetTester t) => arbol(t).replaceAll(RegExp(r'\s+'), ' ');

Future<void> aLaVista(WidgetTester t, Finder f) async {
  if (f.hitTestable().evaluate().isNotEmpty) return;
  final desplazables = find.byWidgetPredicate((w) => w is Scrollable && w.axisDirection == AxisDirection.down);
  if (desplazables.evaluate().isNotEmpty) {
    try {
      await t.scrollUntilVisible(f, 150, scrollable: desplazables.last, maxScrolls: 40);
    } on StateError {
      // no está en ese desplazable
    }
  }
  if (f.hitTestable().evaluate().isEmpty && f.evaluate().isNotEmpty) {
    await t.ensureVisible(f.last);
  }
  await t.pump();
}

Future<void> tocarH(WidgetTester t, String texto) async {
  final f = tx(texto);
  await aLaVista(t, f);
  expect(f.hitTestable(), findsWidgets, reason: 'texto tocable "$texto"');
  await t.tap(f.hitTestable().last, warnIfMissed: false);
  await t.pump();
}

void sinPalabraProhibida(WidgetTester t) =>
    expect(plano(t).toLowerCase().contains(raizProhibida), isFalse, reason: 'palabra prohibida');

/// Imágenes dibujadas en la pantalla a la vista (una imagen decodificada también es un RawImage).
Finder imagenes() => find.byWidgetPredicate((w) => w is RawImage && w.image != null);

/// Etiquetas de semántica en el orden en que las lee un lector de pantalla.
List<SemanticsData> enOrdenDeLectura(WidgetTester t, Finder ancla) {
  var n = t.getSemantics(ancla.first);
  while (n.parent != null) {
    n = n.parent!;
  }
  final salida = <SemanticsData>[];
  void recorrer(SemanticsNode x) {
    if (!x.isInvisible && !x.isMergedIntoParent) salida.add(x.getSemanticsData());
    for (final c in x.debugListChildrenInOrder(DebugSemanticsDumpOrder.traversalOrder)) {
      recorrer(c);
    }
  }

  recorrer(n);
  return salida;
}

void main() {
  late EntornoAviso e;

  setUp(() => e = EntornoAviso());

  Future<void> entrar(WidgetTester t, String rol) async {
    prepararPlataforma(t);
    await montar(t, e);
    await ingresar(t, personas[rol]!.usuario, 'clave');
    await esperar(t, tx(rol == 'agente' ? T.rolAgente : rol == 'revisor' ? T.rolRevisor : T.rolSupervisor));
  }

  // ===========================================================================================
  // Entradas: PLA-05, VER-02, ROS-05, REV-02/REV-04
  // ===========================================================================================

  /// Agente con una consulta de placa `cidP` (ZZA-101) con `resultado` y su aviso.
  AvisoFalso placa({String resultado = 'con_requisitoria', bool habilitada = true, String? registradoEn}) {
    e.servidor.sesionValida('agente');
    e.servidor.rutas['POST /v1/consultas/placa'] = (_) => Resp(200, {
          'consulta_id': cidP,
          'placa': 'ZZA-101',
          'resultado': resultado,
          'motivo': {'codigo': 'control_vehicular', 'texto': null},
          'consultado_en': consultadoEn,
        });
    return AvisoFalso(e.servidor, cidP,
        tipo: 'placa', mensaje: mensajePlaca('ZZA-101'), habilitada: habilitada, registradoEn: registradoEn)
      ..instalar();
  }

  /// HOME-01 → PLA-01 → consulta ZZA-101 → espera `textoResultado` (PLA-05 por defecto).
  Future<void> abrirResultadoPlaca(WidgetTester t, {String textoResultado = T.tiene}) async {
    await entrar(t, 'agente');
    await tocar(t, T.consultarPlaca);
    await esperarTexto(t, T.motivo);
    await asentar(t);
    await escribir(t, T.placa, 'ZZA-101');
    await elegirMotivo(t, 'Control vehicular');
    await tocar(t, T.consultar);
    await esperar(t, txc(textoResultado));
    await asentar(t, pasos: 40);
  }

  Map<String, Object?> fila(String cid, String estado, String revEstado, String? decision) => {
        'consulta_id': cid,
        'consultado_en': '2026-11-26T15:00:00Z',
        'estado': estado,
        'revision': {
          'estado': revEstado,
          'decision': decision,
          'decidida_en': revEstado == 'decidida' ? '2026-11-26T15:20:00Z' : null,
        },
      };

  /// Agente con una verificación de rostro `cidV` y su aviso.
  AvisoFalso verificacion({
    String estado = 'revisada',
    String revEstado = 'decidida',
    String? decision = 'confirmar',
    bool habilitada = true,
    String? registradoEn,
    List<(String, String)> candidatos = tresCandidatos,
  }) {
    e.servidor.sesionValida('agente');
    final f = fila(cidV, estado, revEstado, decision);
    e.servidor.rutas
      ..['GET /v1/consultas'] = ((_) => Resp(200, {'consultas': [f]}))
      ..['GET /v1/consultas/$cidV'] = ((_) => Resp(200, f));
    return AvisoFalso(e.servidor, cidV,
        tipo: 'rostro', mensaje: mensajeRostro(candidatos), habilitada: habilitada, registradoEn: registradoEn)
      ..instalar();
  }

  Future<void> abrirVer02(WidgetTester t) async {
    await entrar(t, 'agente');
    await tocarH(t, H.misVerif);
    await esperar(t, txc(corto(cidV)));
    await t.tap(txc(corto(cidV)).hitTestable().first, warnIfMissed: false);
    await esperar(t, txc(H.resultadoInicial));
    await asentar(t, pasos: 40);
  }

  /// "Avisar al 105 (simulado)" → AVI-01 (espera la tarjeta "SIMULACIÓN").
  Future<void> abrirAvi01(WidgetTester t) async {
    await tocarH(t, A.avisar);
    await esperar(t, txc(A.simulacion));
  }

  /// AVI-01 con la ubicación ya resuelta (lectura, no disponible o sin permiso).
  Future<void> esperarUbicacion(WidgetTester t) async {
    await esperarQue(
        t,
        () => [latTexto, A.noDisponible, A.sinPermiso].any((s) => plano(t).contains(s)),
        razon: 'AVI-01 no resolvió la ubicación');
    await asentar(t, pasos: 4);
  }

  // ===========================================================================================
  // A1, A2, A3: cuándo hay botón
  // ===========================================================================================

  group('A1 — botón en PLA-05 y VER-02 confirmada', () {
    testWidgets('PLA-05 con habilitado=true: "Avisar al 105 (simulado)" habilitado; lo decide GET …/aviso-105 con el token', (t) async {
      final a = placa();
      await abrirResultadoPlaca(t);
      await esperar(t, tx(A.avisar));
      esperaHabilitado(t, tx(A.avisar), true);
      expect(a.gets, isNotEmpty, reason: 'la app no pidió la vista previa');
      expect(a.gets.first.auth, matches(RegExp(r'^Bearer acceso-agente-')));
      expect(a.posts, isEmpty, reason: 'nada se registra sin los dos toques');
    });

    testWidgets('VER-02 con decisión "confirmar" y habilitado=true: botón habilitado', (t) async {
      final a = verificacion();
      await abrirVer02(t);
      await esperar(t, tx(A.avisar));
      esperaHabilitado(t, tx(A.avisar), true);
      expect(a.gets, isNotEmpty);
      expect(a.posts, isEmpty);
    });

    testWidgets('PLA-05 con habilitado=false y registrado_en null: sin botón (lo decide habilitado)', (t) async {
      placa(habilitada: false);
      await abrirResultadoPlaca(t);
      expect(tx(A.avisar), findsNothing);
      expect(txc(A.registrado), findsNothing);
    });
  });

  group('A2 — sin botón', () {
    for (final (resultado, texto) in [('sin_requisitoria', T.sinReq), ('placa_no_registrada', T.noReg)]) {
      testWidgets('PLA: $resultado → sin botón', (t) async {
        final a = placa(resultado: resultado, habilitada: false);
        await abrirResultadoPlaca(t, textoResultado: texto);
        expect(tx(A.avisar), findsNothing);
        expect(a.gets, isEmpty, reason: 'A13 (v1.2): el GET del aviso va solo en PLA-05 con requisitoria');
        expect(tx(A.preparar), findsNothing);
      });
    }

    testWidgets('PLA-07 (error de la fuente) → sin botón', (t) async {
      final a = placa(habilitada: false);
      e.servidor.rutas['POST /v1/consultas/placa'] =
          (_) => errorApi(503, 'FUENTE_NO_DISPONIBLE', 'No se pudo completar la consulta; intente nuevamente');
      await abrirResultadoPlaca(t, textoResultado: T.errorConsulta);
      expect(tx(A.avisar), findsNothing);
      expect(a.gets, isEmpty, reason: 'A13 (v1.2)');
      expect(tx(A.preparar), findsNothing);
    });

    for (final (estado, revEstado, decision) in [
      ('pendiente_revision', 'pendiente', null),
      ('revisada', 'decidida', 'descartar'),
      ('revisada', 'decidida', 'no_concluyente'),
      ('vencida', 'vencida', null),
    ]) {
      testWidgets('VER-02 $estado/${decision ?? revEstado} → sin botón', (t) async {
        final a = verificacion(estado: estado, revEstado: revEstado, decision: decision, habilitada: false);
        await abrirVer02(t);
        expect(tx(A.avisar), findsNothing);
        expect(a.gets, isEmpty, reason: 'A13 (v1.2): el GET del aviso va solo en VER-02 confirmada');
        expect(tx(A.preparar), findsNothing);
      });
    }

    testWidgets('ROS-05 (candidato pendiente de revisión) → sin botón', (t) async {
      e.servidor.sesionValida('agente');
      final a = AvisoFalso(e.servidor, cidV, tipo: 'rostro', mensaje: null, habilitada: false)..instalar();
      e.respuestaRostro = {
        'consulta_id': cidV,
        'resultado': 'candidato',
        'estado': 'pendiente_revision',
        'motivo': {'codigo': 'operativo', 'texto': null},
        'consultado_en': '2026-11-26T15:00:00Z',
      };
      await entrar(t, 'agente');
      await tocarH(t, H.verificar);
      await esperar(t, tx(H.paso1));
      await elegirMotivo(t, 'Operativo');
      await tocarH(t, H.continuar);
      await esperar(t, tx(H.capturar));
      await tocarH(t, H.capturar);
      await esperar(t, txc(A.posible));
      await asentar(t, pasos: 40);
      expect(e.postsRostro, 1, reason: 'no llegó a consultar el rostro');
      expect(tx(A.avisar), findsNothing);
      expect(a.gets, isEmpty, reason: 'A13 (v1.2)');
      expect(tx(A.preparar), findsNothing);
    });

    late AvisoFalso avisoRevisor;

    void colaRevisor() {
      e.servidor.sesionValida('revisor');
      e.servidor.rutas
        ..['GET /v1/revisiones'] = ((_) => Resp(200, {
              'revisiones': [
                {
                  'revision_id': 'r-1',
                  'consulta_id': cidV,
                  'creada_en': '2026-11-26T14:10:00Z',
                  'vence_en': '2026-11-27T15:04:00Z',
                  'agente': {'nombre': personas['agente']!.nombre},
                  'motivo': {'codigo': 'operativo', 'texto': null},
                  'candidatos': 1,
                }
              ]
            }))
        ..['GET /v1/revisiones/r-1'] = ((_) => Resp(200, {
              'revision_id': 'r-1',
              'consulta_id': cidV,
              'creada_en': '2026-11-26T14:10:00Z',
              'vence_en': '2026-11-27T15:04:00Z',
              'agente': {'nombre': personas['agente']!.nombre},
              'motivo': {'codigo': 'operativo', 'texto': null},
              'estado': 'pendiente',
              'candidatos': [
                {'orden': 1}
              ],
            }))
        ..['GET /v1/revisiones/r-1/captura'] = ((_) => imagen(png1x1, 'image/png'))
        ..['GET /v1/revisiones/r-1/referencia/1'] = ((_) => imagen(png1x1, 'image/png'))
        ..['POST /v1/revisiones/r-1/decision'] =
            ((ll) => Resp(200, {'revision_id': 'r-1', 'decision': ll.cuerpoMapa['decision'], 'decidida_en': '2026-11-26T15:20:00Z'}));
      // Si la app del revisor preguntara por el aviso, la API le diría 403 (§1).
      final a = AvisoFalso(e.servidor, cidV, tipo: 'rostro', mensaje: mensajeRostro(tresCandidatos));
      a.respuestaGet = (_) => errorApi(403, 'SIN_PERMISO', 'No tiene permiso para usar esta función.');
      a.instalar();
      avisoRevisor = a;
    }

    Future<void> abrirRev02(WidgetTester t) async {
      await entrar(t, 'revisor');
      await tocarH(t, H.pendientes);
      await esperar(t, txc(corto(cidV)));
      await t.tap(txc(corto(cidV)).hitTestable().first, warnIfMissed: false);
      await esperar(t, txc('Revisar ${corto(cidV)}'));
      for (var i = 0; i < 15; i++) {
        await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 100)));
        await t.pump(const Duration(milliseconds: 50));
      }
      await asentar(t);
    }

    testWidgets('revisor: REV-02 y REV-04 (después de "Confirmar coincidencia") → sin botón', (t) async {
      colaRevisor();
      await abrirRev02(t);
      expect(tx(A.avisar), findsNothing, reason: 'REV-02');
      await tocarH(t, H.confirmar);
      final campoMotivo = campo(H.motivoDecision);
      await aLaVista(t, campoMotivo);
      await escribir(t, H.motivoDecision, 'La referencia coincide con la captura');
      await tocarH(t, H.guardar);
      await esperar(t, tx(H.registrada));
      await asentar(t, pasos: 40);
      expect(tx(A.avisar), findsNothing, reason: 'REV-04');
      expect(avisoRevisor.gets, isEmpty, reason: 'A13 (v1.2): el revisor no pide el aviso');
      expect(tx(A.preparar), findsNothing);
    });
  });

  group('A3 — aviso ya registrado', () {
    testWidgets('PLA-05 con registrado_en: botón desactivado "Aviso simulado registrado · hh:mm" (hora local)', (t) async {
      placa(registradoEn: registradoEnPrueba);
      await abrirResultadoPlaca(t);
      final f = tx(A.registradoA(hhmm(registradoEnPrueba)));
      await esperar(t, f);
      esperaHabilitado(t, f, false);
      expect(tx(A.avisar), findsNothing);
    });

    testWidgets('VER-02 con registrado_en (al volver a abrir la consulta): igual, desactivado', (t) async {
      verificacion(registradoEn: registradoEnPrueba);
      await abrirVer02(t);
      final f = tx(A.registradoA(hhmm(registradoEnPrueba)));
      await esperar(t, f);
      esperaHabilitado(t, f, false);
    });
  });

  // ===========================================================================================
  // A4 a A7: permiso y lectura
  // ===========================================================================================

  group('A4 — el permiso se pide solo al pulsar', () {
    testWidgets('ni al abrir la app, ni en el inicio, ni en PLA-05: solo al tocar el botón, una vez', (t) async {
      placa();
      prepararPlataforma(t);
      await montar(t, e);
      await asentar(t);
      expect(e.ubicacion.llamadasPermiso, 0, reason: 'al abrir la app');
      await ingresar(t, personas['agente']!.usuario, 'clave');
      await esperar(t, tx(T.rolAgente));
      await asentar(t);
      expect(e.ubicacion.llamadasPermiso, 0, reason: 'en el inicio');
      await tocar(t, T.consultarPlaca);
      await esperarTexto(t, T.motivo);
      await escribir(t, T.placa, 'ZZA-101');
      await elegirMotivo(t, 'Control vehicular');
      await tocar(t, T.consultar);
      await esperar(t, tx(A.avisar));
      await asentar(t);
      expect(e.ubicacion.llamadasPermiso, 0, reason: 'en PLA-05, antes de pulsar');
      expect(e.ubicacion.llamadasLectura, 0, reason: 'leyó la ubicación antes de pulsar');
      await abrirAvi01(t);
      await esperarUbicacion(t);
      expect(e.ubicacion.llamadasPermiso, 1);
    });
  });

  group('A5 — una lectura al pulsar, 10 s', () {
    testWidgets('"Obteniendo ubicación…" con "Registrar aviso simulado" desactivado; una sola lectura con tiempoMaximo 10 s', (t) async {
      placa();
      final soltar = Completer<LecturaUbicacion?>();
      e.ubicacion.lecturas.add(() => soltar.future);
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperar(t, txc(A.obteniendo));
      await aLaVista(t, tx(A.registrar));
      esperaHabilitado(t, tx(A.registrar), false);
      expect(e.ubicacion.tiemposPedidos, [const Duration(seconds: 10)]);
      await tocarH(t, A.registrar);
      expect(a(e).posts, isEmpty, reason: 'registró mientras obtenía la ubicación');
      soltar.complete(lecturaPrueba);
      await esperarUbicacion(t);
      expect(e.ubicacion.llamadasLectura, 1, reason: 'una sola lectura por apertura de AVI-01');
      expect(txc(A.obteniendo), findsNothing);
      await aLaVista(t, tx(A.registrar));
      esperaHabilitado(t, tx(A.registrar), true);
    });

    testWidgets('con lectura: coordenadas con 5 decimales, "± N m" y la hora de la lectura', (t) async {
      placa();
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      final todo = plano(t);
      expect(todo, contains(latTexto));
      expect(todo, contains(lonTexto));
      expect(todo, isNot(contains('-12.046371')), reason: 'más de 5 decimales');
      expect(todo, contains(precisionTexto));
      expect(todo, contains(horaLecturaTexto));
    });

    testWidgets('cada apertura de AVI-01 hace una lectura nueva (Cancelar y volver a pulsar → 2 lecturas)', (t) async {
      placa();
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      await tocarH(t, A.cancelar);
      await esperar(t, tx(A.avisar));
      await abrirAvi01(t);
      await esperarUbicacion(t);
      expect(e.ubicacion.llamadasLectura, 2);
      expect(e.ubicacion.tiemposPedidos, everyElement(const Duration(seconds: 10)));
    });
  });

  group('A6 — sin permiso', () {
    testWidgets('"Ubicación no disponible: la app no tiene permiso de ubicación."; no vuelve a pedirlo en la misma consulta', (t) async {
      final av = placa();
      e.ubicacion.permisoPorDefecto = PermisoUbicacion.denegado;
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      expect(plano(t), contains(A.sinPermiso));
      expect(plano(t), isNot(contains(latTexto)));
      await tocarH(t, A.cancelar);
      await esperar(t, tx(A.avisar));
      await abrirAvi01(t);
      await esperarUbicacion(t);
      expect(plano(t), contains(A.sinPermiso));
      expect(e.ubicacion.llamadasPermiso, 1, reason: 'volvió a pedir el permiso en la misma consulta');
      // E3: se puede registrar igual, con ubicacion_disponible false.
      await tocarH(t, A.registrar);
      await esperarQue(t, () => av.posts.length == 1, razon: 'no registró sin permiso');
      expect(av.posts.single.cuerpoMapa, {'ubicacion_disponible': false});
    });

    testWidgets('Dependencias.ubicacion null: "Ubicación no disponible." sin pedir permiso (§3.1)', (t) async {
      e = EntornoAviso(conUbicacion: false);
      placa();
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      expect(plano(t), contains(A.noDisponible));
      expect(plano(t), isNot(contains(A.sinPermiso)));
      expect(e.ubicacion.llamadasPermiso, 0);
      expect(e.ubicacion.llamadasLectura, 0);
    });
  });

  group('A7 — GPS apagado o sin respuesta', () {
    for (final (nombre, programar) in <(String, void Function(UbicacionFalsa))>[
      ('lectura null (GPS apagado o sin respuesta en 10 s)', (u) => u.leera(null)),
      ('la lectura lanza una excepción', (u) => u.fallara()),
    ]) {
      testWidgets('$nombre → "Ubicación no disponible." y se registra con ubicacion_disponible false', (t) async {
        final av = placa();
        programar(e.ubicacion);
        await abrirResultadoPlaca(t);
        await abrirAvi01(t);
        await esperarUbicacion(t);
        final todo = plano(t);
        expect(todo, contains(A.noDisponible));
        expect(todo, isNot(contains(A.sinPermiso)), reason: 'la causa se dice solo si es el permiso');
        expect(todo, isNot(contains(latTexto)));
        await tocarH(t, A.registrar);
        await esperarQue(t, () => av.posts.length == 1, razon: 'no registró');
        expect(av.posts.single.cuerpoMapa, {'ubicacion_disponible': false});
      });
    }

    testWidgets('nunca la ubicación anterior: primera apertura con lectura, la segunda sin → "Ubicación no disponible."', (t) async {
      placa();
      e.ubicacion
        ..leera(lecturaPrueba)
        ..leera(null);
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      expect(plano(t), contains(latTexto));
      await tocarH(t, A.cancelar);
      await esperar(t, tx(A.avisar));
      await abrirAvi01(t);
      await esperarUbicacion(t);
      final todo = plano(t);
      expect(todo, contains(A.noDisponible));
      for (final x in [latTexto, lonTexto, precisionTexto]) {
        expect(todo, isNot(contains(x)), reason: 'mostró la ubicación anterior');
      }
    });
  });

  // ===========================================================================================
  // A8: el mensaje
  // ===========================================================================================

  group('A8 — contenido de AVI-01', () {
    void comunes(WidgetTester t) {
      final todo = plano(t);
      expect(todo, contains(A.simulacion));
      expect(todo, contains(A.textoSimulacion));
      expect(todo, contains(A.mensajeEnviaria));
      expect(todo, contains('ID de la consulta:'));
      expect(todo, matches(RegExp(r'Fecha y hora: \d\d/\d\d \d\d:\d\d')));
      expect(todo, contains(A.noFotos));
      expect(imagenes(), findsNothing, reason: 'ninguna imagen en AVI-01');
      expect(todo.toLowerCase(), isNot(contains('score')));
      sinPalabraProhibida(t);
      // La tarjeta "SIMULACIÓN" va arriba del mensaje.
      final ySim = t.getTopLeft(txc(A.simulacion).first).dy;
      final yMsj = t.getTopLeft(txc(A.mensajeEnviaria).first).dy;
      expect(ySim < yMsj, isTrue, reason: '"SIMULACIÓN" no está arriba del mensaje');
    }

    testWidgets('placa: "Placa: ZZA-101", sin código de requisitoria ni persona (P1)', (t) async {
      placa();
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      comunes(t);
      final todo = plano(t);
      expect(todo, contains('Placa: ZZA-101'));
      expect(todo, isNot(contains('Código de requisitoria')));
      expect(todo, isNot(contains('Persona:')));
    });

    testWidgets('rostro con 3 candidatos: "Posible coincidencia — requiere revisión" y cada código y persona, en su orden (P2 = A)', (t) async {
      verificacion();
      await abrirVer02(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      comunes(t);
      final todo = plano(t);
      expect(todo, contains(A.posible));
      expect(todo, isNot(contains('Placa:')));
      var desde = todo.indexOf(A.posible);
      for (final (codigo, nombre) in tresCandidatos) {
        final iCod = todo.indexOf('Código de requisitoria: $codigo', desde);
        final iPer = todo.indexOf('Persona: $nombre', desde);
        expect(iCod, greaterThan(-1), reason: 'falta (o fuera de orden) $codigo');
        expect(iPer, greaterThan(iCod), reason: 'falta (o fuera de orden) $nombre');
        desde = iPer;
      }
    });

    testWidgets('rostro con 1 candidato: su código y su persona', (t) async {
      verificacion(candidatos: [tresCandidatos.first]);
      await abrirVer02(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      comunes(t);
      final todo = plano(t);
      expect(todo, contains(A.posible));
      expect(todo, contains('Código de requisitoria: ${tresCandidatos.first.$1}'));
      expect(todo, contains('Persona: ${tresCandidatos.first.$2}'));
      expect(todo, isNot(contains(tresCandidatos[1].$1)));
    });
  });

  // ===========================================================================================
  // A9 a A12: salir, registrar y errores
  // ===========================================================================================

  group('A9 — salir de AVI-01 no registra nada', () {
    Finder cruz() => find.byWidgetPredicate(
        (w) =>
            (w is Icon && w.icon == Icons.close) ||
            (w is Text && w.data == '✕') ||
            (w is Semantics && w.properties.label == T.cerrar),
        description: '✕ (ícono close, texto ✕ o etiqueta "Cerrar")');

    for (final como in ['Cancelar', '✕', 'Atrás']) {
      testWidgets('$como → vuelve al resultado con el botón; ningún POST', (t) async {
        final av = placa();
        await abrirResultadoPlaca(t);
        await abrirAvi01(t);
        await esperarUbicacion(t);
        switch (como) {
          case 'Cancelar':
            await tocarH(t, A.cancelar);
          case '✕':
            expect(cruz().hitTestable(), findsWidgets, reason: 'AVI-01 sin ✕');
            await t.tap(cruz().hitTestable().first, warnIfMissed: false);
            await t.pump();
          default:
            await atras(t);
        }
        await esperar(t, tx(A.avisar));
        expect(txc(T.tiene), findsWidgets, reason: 'no volvió al resultado');
        expect(txc(A.simulacion), findsNothing);
        esperaHabilitado(t, tx(A.avisar), true);
        expect(av.posts, isEmpty);
      });
    }
  });

  group('A10 — registrar (201)', () {
    testWidgets('AVI-02: "Aviso simulado registrado", "No se envió nada…", "<ID> · hh:mm", "Volver al resultado" → botón desactivado', (t) async {
      final av = placa();
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      await tocarH(t, A.registrar);
      await esperar(t, tx(A.volverResultado));
      expect(av.posts, hasLength(1));
      expect(av.posts.single.cuerpoMapa, {'ubicacion_disponible': true});
      expect(av.posts.single.auth, matches(RegExp(r'^Bearer acceso-agente-')));
      final todo = plano(t);
      expect(todo, contains(A.registrado));
      expect(todo, contains(A.noSeEnvio));
      expect(todo, contains(' · ${hhmm(registradoEnPrueba)}'));
      expect(todo, isNot(contains(A.noSePudo)));
      sinPalabraProhibida(t);
      await tocarH(t, A.volverResultado);
      final f = tx(A.registradoA(hhmm(registradoEnPrueba)));
      await esperar(t, f);
      esperaHabilitado(t, f, false);
      expect(tx(A.avisar), findsNothing);
      expect(av.posts, hasLength(1));
    });

    testWidgets('rostro (VER-02): el mismo registro, POST con ubicacion_disponible true', (t) async {
      final av = verificacion();
      await abrirVer02(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      await tocarH(t, A.registrar);
      await esperar(t, tx(A.volverResultado));
      expect(av.posts.single.cuerpoMapa, {'ubicacion_disponible': true});
      await tocarH(t, A.volverResultado);
      await esperar(t, tx(A.registradoA(hhmm(registradoEnPrueba))));
    });
  });

  group('A11 — 409 AVISO_YA_REGISTRADO', () {
    testWidgets('se muestra como ya registrado (A3), no como error', (t) async {
      final av = placa();
      // Otro aviso quedó registrado entre la vista previa y el POST (§1.2, dos POST a la vez).
      av.respuestaPost = (_) {
        av.registradoEn = registradoEnPrueba;
        return errorApi(409, 'AVISO_YA_REGISTRADO', 'Esta consulta ya tiene un aviso simulado registrado');
      };
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      await tocarH(t, A.registrar);
      final f = tx(A.registradoA(hhmm(registradoEnPrueba)));
      await esperar(t, f);
      esperaHabilitado(t, f, false);
      expect(plano(t), isNot(contains(A.noSePudo)));
      expect(tx(A.avisar), findsNothing);
    });
  });

  group('A12 — no se pudo registrar (AVI-03)', () {
    final errores = <(String, FutureOr<Resp> Function(Llamada))>[
      ('503 SERVICIO_NO_DISPONIBLE', (_) => errorApi(503, 'SERVICIO_NO_DISPONIBLE', 'No se pudo completar la operación; intente nuevamente')),
      ('500 ERROR_INTERNO', (_) => errorApi(500, 'ERROR_INTERNO', 'x')),
      ('502', (_) => errorApi(502, 'FUENTE_RESPUESTA_INVALIDA', 'x')),
      ('sin red', (_) => red),
      ('tiempo agotado (TimeoutException del cliente)', (_) => Future<Resp>.error(TimeoutException('aviso'))),
    ];
    for (final (nombre, manejador) in errores) {
      testWidgets('$nombre → AVI-03 con Reintentar y Volver; nunca "registrado"; la consulta sigue sin aviso', (t) async {
        final av = placa();
        av.respuestaPost = manejador;
        await abrirResultadoPlaca(t);
        await abrirAvi01(t);
        await esperarUbicacion(t);
        await tocarH(t, A.registrar);
        await esperar(t, tx(A.noSePudo));
        expect(tx(A.reintentar), findsWidgets);
        expect(tx(A.volver), findsWidgets);
        final todo = plano(t);
        expect(todo, isNot(contains(A.registrado)), reason: 'dice que se registró');
        expect(todo, isNot(contains(A.noSeEnvio)));
        sinPalabraProhibida(t);
        // Reintentar vuelve a enviar.
        await tocarH(t, A.reintentar);
        await esperarQue(t, () => av.posts.length == 2, razon: 'Reintentar no volvió a enviar');
        await esperar(t, tx(A.noSePudo));
        // Volver: el resultado sigue con el botón habilitado (no cuenta como avisada).
        await tocarH(t, A.volver);
        await esperar(t, tx(A.avisar));
        esperaHabilitado(t, tx(A.avisar), true);
        expect(txc(A.registrado), findsNothing);
      });
    }
  });

  // ===========================================================================================
  // A13 (v1.2): cuándo va el GET de la vista previa y el bloque gris si falla
  // ===========================================================================================

  /// "Reintentar" del bloque de A13, por su etiqueta semántica (v1.2).
  Finder reintentarAviso() => find.bySemanticsLabel(A.reintentarEtiqueta);

  /// El bloque de A13 está (o no) en una región viva: un `Semantics(liveRegion: true)` que lo
  /// contiene, o un nodo de semántica con la bandera de región viva y el texto del bloque.
  bool bloqueEnVivo(WidgetTester t) {
    final widget = find.ancestor(
        of: txc(A.preparar), matching: find.byWidgetPredicate((w) => w is Semantics && w.properties.liveRegion == true));
    if (widget.evaluate().isNotEmpty) return true;
    return enOrdenDeLectura(t, txc(A.preparar))
        .any((d) => d.flagsCollection.isLiveRegion && d.label.contains(A.preparar));
  }

  /// "Comprobando…" a la vista, en la semántica o anunciado.
  bool hayComprobando(WidgetTester t, List<String> anuncios) =>
      plano(t).contains(A.comprobando) ||
      anuncios.any((m) => m.contains(A.comprobando)) ||
      (find.byType(RichText).evaluate().isNotEmpty &&
          enOrdenDeLectura(t, find.byType(RichText)).any((d) => d.label.contains(A.comprobando)));

  /// El foco (de entrada o de accesibilidad) está en el control que contiene `f`.
  bool focoEn(WidgetTester t, Finder f) {
    if (t.getSemantics(f.first).getSemanticsData().flagsCollection.isFocused.toBoolOrNull() == true) return true;
    final ctx = FocusManager.instance.primaryFocus?.context;
    if (ctx == null) return false;
    return find.descendant(of: find.byElementPredicate((x) => identical(x, ctx)), matching: f).evaluate().isNotEmpty;
  }

  final fallasGet = <(String, Manejador)>[
    ('502', (_) => errorApi(502, 'FUENTE_RESPUESTA_INVALIDA', 'x')),
    ('503 SERVICIO_NO_DISPONIBLE', (_) => errorApi(503, 'SERVICIO_NO_DISPONIBLE', 'No se pudo completar la operación; intente nuevamente')),
    ('500', (_) => errorApi(500, 'ERROR_INTERNO', 'x')),
    ('404', (_) => errorApi(404, 'CONSULTA_NO_ENCONTRADA', 'x')),
    ('sin red', (_) => red),
    ('tiempo agotado (TimeoutException del cliente)', (_) => Future<Resp>.error(TimeoutException('aviso'))),
    ('200 con otra forma', (_) => const Resp(200, {'otra': 'forma'})),
  ];

  /// Lo común de A13 después de que falla el GET: el resultado sigue igual, el bloque gris en lugar
  /// del botón, AVI-01 cerrado y ningún POST.
  void bloqueEnLugarDelBoton(WidgetTester t, AvisoFalso av, String resultado, {String textoError = A.preparar}) {
    expect(txc(resultado), findsWidgets, reason: 'el resultado de la consulta dejó de verse');
    expect(tx(textoError), findsOneWidget);
    expect(tx(A.avisar), findsNothing, reason: 'el botón en lugar del bloque');
    expect(txc(A.registrado), findsNothing);
    expect(txc(A.simulacion), findsNothing, reason: 'abrió AVI-01 con datos faltantes');
    expect(plano(t), isNot(contains('Código de requisitoria')));
    expect(reintentarAviso(), findsOneWidget, reason: 'sin "Reintentar" con la etiqueta "${A.reintentarEtiqueta}"');
    expect(av.posts, isEmpty);
    sinPalabraProhibida(t);
  }

  group('A13 — el GET de la vista previa', () {
    testWidgets('PLA-05: un GET al mostrar el resultado; AVI-01 usa ese mensaje, sin otro GET al pulsar', (t) async {
      final av = placa();
      await abrirResultadoPlaca(t);
      await esperar(t, tx(A.avisar));
      final antes = av.gets.length;
      expect(antes, greaterThanOrEqualTo(1));
      await abrirAvi01(t);
      await esperarUbicacion(t);
      expect(plano(t), contains('Placa: ZZA-101'));
      expect(av.gets.length, antes, reason: 'un segundo GET al pulsar');
    });

    testWidgets('VER-02: al volver a abrir la consulta, el GET se repite', (t) async {
      final av = verificacion();
      await abrirVer02(t);
      await esperar(t, tx(A.avisar));
      final primera = av.gets.length;
      expect(primera, greaterThanOrEqualTo(1));
      await atras(t);
      await esperar(t, txc(corto(cidV)));
      await asentar(t);
      await t.tap(txc(corto(cidV)).hitTestable().first, warnIfMissed: false);
      await esperar(t, txc(H.resultadoInicial));
      await esperar(t, tx(A.avisar));
      expect(av.gets.length, greaterThan(primera), reason: 'no repitió el GET al volver a abrir');
    });

    for (final (nombre, manejador) in fallasGet) {
      testWidgets('PLA-05, GET $nombre → resultado igual, bloque gris en lugar del botón; "Reintentar" repite el GET', (t) async {
        final av = placa();
        av.respuestaGet = manejador;
        await abrirResultadoPlaca(t);
        await esperar(t, tx(A.preparar));
        await asentar(t);
        bloqueEnLugarDelBoton(t, av, T.tiene);
        expect(plano(t), contains('ZZA-101'));
        final antes = av.gets.length;
        await aLaVista(t, reintentarAviso());
        await t.tap(reintentarAviso(), warnIfMissed: false);
        await t.pump();
        await esperarQue(t, () => av.gets.length > antes, razon: '"Reintentar" no repitió el GET');
        await esperar(t, tx(A.preparar));
        await asentar(t);
        bloqueEnLugarDelBoton(t, av, T.tiene);
      });
    }

    for (final (nombre, manejador) in [fallasGet[1], fallasGet[4]]) {
      testWidgets('VER-02 confirmada, GET $nombre → bloque gris en lugar del botón', (t) async {
        final av = verificacion();
        av.respuestaGet = manejador;
        await abrirVer02(t);
        await esperar(t, tx(A.prepararVer02));
        await asentar(t);
        bloqueEnLugarDelBoton(t, av, H.resultadoInicial, textoError: A.prepararVer02);
      });
    }

    testWidgets('accesibilidad: sin región viva en la carga inicial; se lee después del resultado; "Reintentar" de 48 × 48', (t) async {
      final av = placa();
      av.respuestaGet = fallasGet[1].$2;
      await abrirResultadoPlaca(t);
      await esperar(t, tx(A.preparar));
      await asentar(t);
      expect(bloqueEnVivo(t), isFalse, reason: 'liveRegion en la carga inicial');
      final orden = enOrdenDeLectura(t, txc(A.preparar));
      final iRes = orden.indexWhere((d) => d.label.contains(T.tiene));
      final iBloque = orden.indexWhere((d) => d.label.contains(A.preparar));
      expect(iRes, greaterThan(-1));
      expect(iBloque, greaterThan(iRes), reason: 'el bloque se lee antes que el resultado');
      await aLaVista(t, reintentarAviso());
      final r = t.getSemantics(reintentarAviso()).rect;
      expect(r.width, greaterThanOrEqualTo(48));
      expect(r.height, greaterThanOrEqualTo(48));
      await expectLater(t, meetsGuideline(androidTapTargetGuideline));
    });

    testWidgets('accesibilidad: si "Reintentar" vuelve a fallar, el bloque pasa a región viva', (t) async {
      final av = placa();
      av.respuestaGet = fallasGet[1].$2;
      await abrirResultadoPlaca(t);
      await esperar(t, tx(A.preparar));
      await asentar(t);
      final antes = av.gets.length;
      await aLaVista(t, reintentarAviso());
      await t.tap(reintentarAviso(), warnIfMissed: false);
      await t.pump();
      await esperarQue(t, () => av.gets.length > antes, razon: '"Reintentar" no repitió el GET');
      await esperar(t, tx(A.preparar));
      await asentar(t);
      expect(bloqueEnVivo(t), isTrue, reason: 'sin liveRegion después de un reintento fallido');
    });

    testWidgets('mientras reintenta: "Reintentar" desactivado y "Comprobando…"; si sale bien, el botón y el foco en él', (t) async {
      final av = placa();
      final soltar = Completer<Resp>();
      var n = 0;
      av.respuestaGet = (_) {
        n += 1;
        if (n == 1) return errorApi(503, 'SERVICIO_NO_DISPONIBLE', 'x');
        if (n == 2) return soltar.future;
        return Resp(200, av.vista);
      };
      await abrirResultadoPlaca(t);
      await esperar(t, tx(A.preparar));
      await asentar(t);
      t.takeAnnouncements();
      await aLaVista(t, reintentarAviso());
      await t.tap(reintentarAviso(), warnIfMissed: false);
      await t.pump();
      await esperarQue(t, () => n >= 2, razon: '"Reintentar" no repitió el GET');
      await t.pump(const Duration(milliseconds: 100));
      final anuncios = t.takeAnnouncements().map((a) => a.message).toList();
      expect(hayComprobando(t, anuncios), isTrue, reason: 'sin "Comprobando…" mientras reintenta');
      expect(tx(A.avisar), findsNothing);
      expect(tx(A.reintentar), findsWidgets, reason: 'el bloque no se mantuvo mientras reintenta');
      esperaHabilitado(t, tx(A.reintentar), false);
      soltar.complete(Resp(200, av.vista));
      await esperar(t, tx(A.avisar));
      await asentar(t);
      expect(tx(A.preparar), findsNothing);
      esperaHabilitado(t, tx(A.avisar), true);
      expect(focoEn(t, tx(A.avisar)), isTrue, reason: 'el foco no pasó a "${A.avisar}"');
    });
  });

  // ===========================================================================================
  // A16 a A19 (v1.2)
  // ===========================================================================================

  group('A16 — 409 AVISO_NO_HABILITADO', () {
    testWidgets('vuelve al resultado sin botón y sin AVI-03', (t) async {
      final av = placa();
      av.respuestaPost = (_) {
        av.habilitada = false;
        return errorApi(409, 'AVISO_NO_HABILITADO', 'Esta consulta no permite el aviso simulado');
      };
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      await tocarH(t, A.registrar);
      await esperarQue(t, () => av.posts.isNotEmpty, razon: 'no envió el POST');
      await esperarQue(t, () => !plano(t).contains(A.simulacion), razon: 'no volvió al resultado');
      await asentar(t, pasos: 40);
      final todo = plano(t);
      expect(txc(T.tiene), findsWidgets, reason: 'no volvió al resultado');
      expect(tx(A.avisar), findsNothing);
      expect(todo, isNot(contains(A.noSePudo)));
      expect(todo, isNot(contains(A.registrado)));
      expect(todo, isNot(contains(A.noSeEnvio)));
    });
  });

  group('A17 — 201 con otra forma', () {
    testWidgets('AVI-03; "Reintentar" con el aviso ya registrado lleva a A11', (t) async {
      final av = placa();
      av.respuestaPost = (_) {
        av.respuestaPost = null; // el siguiente POST ve el aviso ya registrado → 409 (A11)
        av.registradoEn = registradoEnPrueba;
        return const Resp(201, {'ok': true});
      };
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      await tocarH(t, A.registrar);
      await esperar(t, tx(A.noSePudo));
      expect(plano(t), isNot(contains(A.noSeEnvio)));
      expect(tx(A.volverResultado), findsNothing);
      await tocarH(t, A.reintentar);
      final f = tx(A.registradoA(hhmm(registradoEnPrueba)));
      await esperar(t, f);
      esperaHabilitado(t, f, false);
      expect(av.posts, hasLength(2));
      expect(plano(t), isNot(contains(A.noSePudo)));
    });
  });

  group('A18 — ID y hora', () {
    testWidgets('placa: "ID de la consulta: C-0118"; "Fecha y hora" es la hora local al abrir AVI-01; AVI-02 "C-0118 · hh:mm"', (t) async {
      var ahora = DateTime(2026, 12, 2, 10, 15);
      await withClock(Clock(() => ahora), () async {
        placa();
        await abrirResultadoPlaca(t);
        await esperar(t, tx(A.avisar));
        ahora = DateTime(2026, 12, 2, 10, 17); // 2 min: sin llegar a la inactividad de la sesión
        await abrirAvi01(t);
        await esperarUbicacion(t);
        final todo = plano(t);
        expect(todo, contains('ID de la consulta: $idP'));
        expect(todo, contains('Fecha y hora: 02/12 10:17'));
        expect(todo, isNot(contains('Fecha y hora: 02/12 10:15')), reason: 'la hora del resultado, no la de AVI-01');
        await tocarH(t, A.registrar);
        await esperar(t, tx(A.volverResultado));
        expect(plano(t), contains('$idP · ${hhmm(registradoEnPrueba)}'));
      });
    });

    testWidgets('rostro: "ID de la consulta: V-a1b2" en AVI-01 y en AVI-02', (t) async {
      verificacion();
      await abrirVer02(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      expect(plano(t), contains('ID de la consulta: $idV'));
      await tocarH(t, A.registrar);
      await esperar(t, tx(A.volverResultado));
      expect(plano(t), contains('$idV · ${hhmm(registradoEnPrueba)}'));
    });
  });

  group('A19 — 15 s en la red', () {
    testWidgets('GET sin respuesta: nada a los 14 s; bloque de A13 pasados los 15 s', (t) async {
      final av = placa();
      av.respuestaGet = (_) => Completer<Resp>().future;
      await entrar(t, 'agente');
      await tocar(t, T.consultarPlaca);
      await esperarTexto(t, T.motivo);
      await asentar(t);
      await escribir(t, T.placa, 'ZZA-101');
      await elegirMotivo(t, 'Control vehicular');
      await tocar(t, T.consultar);
      await esperar(t, txc(T.tiene));
      await esperarQue(t, () => av.gets.isNotEmpty, razon: 'no pidió la vista previa');
      await dormir(t, const Duration(seconds: 14));
      expect(tx(A.preparar), findsNothing, reason: 'cortó antes de 15 s');
      expect(tx(A.avisar), findsNothing);
      await dormir(t, const Duration(seconds: 3));
      await esperar(t, tx(A.preparar));
      bloqueEnLugarDelBoton(t, av, T.tiene);
    });

    testWidgets('POST sin respuesta: nada a los 14 s; AVI-03 pasados los 15 s', (t) async {
      final av = placa();
      av.respuestaPost = (_) => Completer<Resp>().future;
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      await tocarH(t, A.registrar);
      await esperarQue(t, () => av.posts.isNotEmpty, razon: 'no envió el POST');
      await dormir(t, const Duration(seconds: 14));
      expect(tx(A.noSePudo), findsNothing, reason: 'cortó antes de 15 s');
      expect(tx(A.volverResultado), findsNothing);
      await dormir(t, const Duration(seconds: 3));
      await esperar(t, tx(A.noSePudo));
      expect(plano(t), isNot(contains(A.noSeEnvio)));
    });
  });

  // ===========================================================================================
  // A14: las coordenadas solo en memoria
  // ===========================================================================================

  group('A14 — coordenadas solo en la memoria de AVI-01', () {
    testWidgets('no viajan en ninguna solicitud, no quedan en el AlmacenSeguro ni en los logs, y no se ven fuera de AVI-01', (t) async {
      final logs = <String>[];
      final anterior = debugPrint;
      debugPrint = (String? m, {int? wrapWidth}) => logs.add(m ?? '');
      addTearDown(() => debugPrint = anterior);
      final av = placa();
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      expect(plano(t), contains(latTexto));
      await tocarH(t, A.registrar);
      await esperar(t, tx(A.volverResultado));
      await tocarH(t, A.volverResultado);
      await esperar(t, tx(A.registradoA(hhmm(registradoEnPrueba))));
      expect(av.posts.single.cuerpoMapa.keys.toSet(), {'ubicacion_disponible'});
      final pantalla = plano(t);
      final guardado = (await e.almacen.leerTodo()).entries.map((x) => '${x.key}=${x.value}').join('\n');
      for (final trozo in trozosCoordenadas) {
        for (final ll in e.servidor.llamadas) {
          expect('${ll.url} ${ll.cuerpoTexto}', isNot(contains(trozo)), reason: 'coordenadas en $ll');
        }
        expect(guardado, isNot(contains(trozo)), reason: 'coordenadas en el AlmacenSeguro');
        expect(logs.join('\n'), isNot(contains(trozo)), reason: 'coordenadas en los logs');
        expect(pantalla, isNot(contains(trozo)), reason: 'coordenadas fuera de AVI-01');
      }
    });
  });

  // ===========================================================================================
  // A15: accesibilidad
  // ===========================================================================================

  group('A15 — accesibilidad de AVI-01', () {
    testWidgets('botones de al menos 48 × 48', (t) async {
      placa();
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      await expectLater(t, meetsGuideline(androidTapTargetGuideline));
    });

    testWidgets('un título (encabezado) se lee primero; la tarjeta "SIMULACIÓN" antes que el mensaje', (t) async {
      placa();
      await abrirResultadoPlaca(t);
      await abrirAvi01(t);
      await esperarUbicacion(t);
      final orden = enOrdenDeLectura(t, txc(A.simulacion));
      final iSim = orden.indexWhere((d) => d.label.contains(A.simulacion));
      final iMsj = orden.indexWhere((d) => d.label.contains(A.mensajeEnviaria));
      final iTitulo = orden.indexWhere((d) => d.flagsCollection.isHeader);
      expect(iSim, greaterThan(-1), reason: 'sin "SIMULACIÓN" en la semántica');
      expect(iMsj, greaterThan(iSim), reason: '"SIMULACIÓN" no se lee antes que el mensaje');
      expect(iTitulo, greaterThan(-1), reason: 'AVI-01 sin título marcado como encabezado');
      expect(iTitulo, lessThan(iSim), reason: 'el título no se lee antes que la tarjeta');
    });
  });

  // ===========================================================================================
  // §2: BIT-01 y BIT-02
  // ===========================================================================================

  group('§2 — bitácora (supervisor)', () {
    Map<String, Object?> registro(int n, bool disponible, {String? tipo = 'rostro', String consultaId = cidV}) => {
          'id': '${n.toRadixString(16).padLeft(8, '0')}-0000-4000-8000-000000000009',
          'ocurrido_en': '2026-12-02T19:33:00Z',
          'usuario': 'agente1',
          'rol': 'agente',
          'tipo_evento': 'AVISO_105_SIMULADO',
          'motivo': null,
          'parametros': {'ubicacion_disponible': disponible, 'tipo': ?tipo},
          'resultado': null,
          'score': null,
          'captura_id': null,
          'consulta_id': consultaId,
          'codigo_error': null,
          'es_sintetico': true,
        };

    Future<void> abrirBitacora(WidgetTester t, Manejador manejador) async {
      e.servidor.sesionValida('supervisor');
      e.servidor.rutas['GET /v1/bitacora'] = manejador;
      await entrar(t, 'supervisor');
      habilitado(t, T.bitacora);
      await tocar(t, T.bitacora);
    }

    testWidgets('BIT-01: la etiqueta "Aviso simulado al 105", no el código del evento', (t) async {
      await abrirBitacora(t, (_) => Resp(200, {'registros': [registro(1, true)], 'siguiente_cursor': null}));
      await esperar(t, tx(A.etiquetaBitacora));
      expect(plano(t), isNot(contains('AVISO_105_SIMULADO')));
      sinPalabraProhibida(t);
    });

    for (final (disponible, texto) in [(true, A.ubicSi), (false, A.ubicNo)]) {
      testWidgets('BIT-02: "$texto", sin coordenadas ni Score', (t) async {
        await abrirBitacora(t, (_) => Resp(200, {'registros': [registro(2, disponible)], 'siguiente_cursor': null}));
        await esperar(t, tx(A.etiquetaBitacora));
        await tocar(t, A.etiquetaBitacora);
        await esperar(t, find.textContaining('Registro #'));
        final todo = plano(t);
        expect(todo, contains(A.etiquetaBitacora));
        expect(todo, contains(texto));
        expect(todo, isNot(contains('AVISO_105_SIMULADO')));
        expect(todo, isNot(contains('ubicacion_disponible')));
        expect(todo, isNot(matches(RegExp('Score|latitud|longitud', caseSensitive: false))));
        sinPalabraProhibida(t);
      });
    }

    // v1.2 (humano) y v1.3: el ID de la consulta en BIT-02; el prefijo sale de parametros.tipo.
    for (final (tipo, cid, esperado) in <(String?, String, String)>[
      ('placa', cidP, idP),
      ('rostro', cidV, idV),
      (null, cidV, cidV),
      ('otro', cidP, cidP),
    ]) {
      testWidgets('BIT-02: parametros.tipo ${tipo ?? "ausente"} → "$esperado"', (t) async {
        await abrirBitacora(
            t, (_) => Resp(200, {'registros': [registro(4, true, tipo: tipo, consultaId: cid)], 'siguiente_cursor': null}));
        await esperar(t, tx(A.etiquetaBitacora));
        await tocar(t, A.etiquetaBitacora);
        await esperar(t, find.textContaining('Registro #'));
        final todo = plano(t);
        expect(todo, contains(esperado));
        final ultimos = cid.substring(cid.length - 4);
        if (tipo == 'placa' || tipo == 'rostro') {
          final otro = tipo == 'placa' ? 'V-$ultimos' : 'C-$ultimos';
          expect(todo, isNot(contains(otro)), reason: 'prefijo cambiado');
        } else {
          expect(todo, isNot(matches(RegExp('[CV]-$ultimos'))), reason: 'un prefijo supuesto sin parametros.tipo');
        }
        expect(todo, isNot(contains('ubicacion_disponible')));
        expect(todo, isNot(matches(RegExp(r'tipo'))), reason: 'muestra la clave de parametros');
        sinPalabraProhibida(t);
      });
    }

    testWidgets('BIT-01: el filtro "Tipo" ofrece "Aviso simulado al 105" y pide tipo=AVISO_105_SIMULADO', (t) async {
      // Página sin avisos: la única "Aviso simulado al 105" a la vista es la opción del filtro.
      await abrirBitacora(t, (_) => Resp(200, {'registros': <Object?>[], 'siguiente_cursor': null}));
      final titulo = find.textContaining(RegExp('^Filtros'));
      await esperar(t, titulo);
      if (find.text(T.aplicar).evaluate().isEmpty) {
        await t.tap(titulo.first, warnIfMissed: false);
        await asentar(t, pasos: 10);
      }
      await esperarTexto(t, T.aplicar);
      await t.tap(find.text('Tipo').hitTestable().first, warnIfMissed: false);
      await asentar(t, pasos: 10);
      final opcion = find.text(A.etiquetaBitacora);
      if (opcion.hitTestable().evaluate().isEmpty && opcion.evaluate().isNotEmpty) {
        await t.ensureVisible(opcion.last);
        await asentar(t, pasos: 4);
      }
      expect(opcion.hitTestable(), findsWidgets, reason: 'el filtro no ofrece "${A.etiquetaBitacora}"');
      await t.tap(opcion.hitTestable().last, warnIfMissed: false);
      await asentar(t, pasos: 10);
      final antes = e.servidor.a('GET /v1/bitacora').length;
      await t.ensureVisible(find.text(T.aplicar));
      await t.pump();
      await tocar(t, T.aplicar);
      await esperarQue(t, () => e.servidor.a('GET /v1/bitacora').length > antes, razon: 'no pidió la bitácora');
      expect(e.servidor.a('GET /v1/bitacora').last.consulta['tipo'], 'AVISO_105_SIMULADO');
    });
  });
}

/// El aviso instalado para `c-1` (para las pruebas que no guardan la referencia).
AvisoFalso a(EntornoAviso e) {
  final rutas = e.servidor.rutas.keys.where((k) => k.startsWith('POST /v1/consultas/') && k.endsWith('/aviso-105'));
  final cid = rutas.first.split('/')[3];
  return AvisoFalso(e.servidor, cid, tipo: 'placa');
}
