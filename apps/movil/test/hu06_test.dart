// CONTRATO-HU-06 v1.1 §5 (REV-01 a REV-04, VER-01, VER-02, HOME-01, errores e imágenes solo en
// memoria), de caja negra contra CONTRATO-MIGRACION-FLUTTER v1.1 §2: la app con el servidor falso.
// "Ver en mis verificaciones" de ROS-05 se prueba en el teléfono (R7), con la cámara de prueba.
import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';

import 'soporte/dobles.dart';
import 'soporte/pantalla.dart';
import 'soporte/servidor_falso.dart';

/// PNG válido de 1×1 (sintético, no es una foto).
const List<int> png1x1 = [
  0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,
  0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01, 0x08, 0x06, 0x00, 0x00, 0x00, 0x1F, 0x15, 0xC4,
  0x89, 0x00, 0x00, 0x00, 0x0D, 0x49, 0x44, 0x41, 0x54, 0x78, 0x9C, 0x63, 0xF8, 0xCF, 0xC0, 0xF0,
  0x1F, 0x00, 0x05, 0x00, 0x01, 0xFF, 0x89, 0x99, 0x3D, 0x1D, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45,
  0x4E, 0x44, 0xAE, 0x42, 0x60, 0x82,
];

/// Textos de CONTRATO-HU-06 "Nombres que no se negocian".
abstract final class H {
  static const pendientes = 'Pendientes de revisión';
  static const vacia = 'No hay coincidencias pendientes';
  static const motivoConsulta = 'Motivo de la consulta:';
  static const captura = 'CAPTURA';
  static const referencia = 'REFERENCIA';
  static const decision = 'Decisión *';
  static const confirmar = 'Confirmar coincidencia';
  static const descartar = 'Descartar';
  static const noConcluyente = 'No concluyente';
  static const motivoDecision = 'Motivo de la decisión *';
  static const guardar = 'Guardar decisión';
  static const escribaMotivo = 'Escriba el motivo de su decisión.';
  static const elija = 'Elija una decisión';
  static const registrada = 'Decisión registrada';
  static const volverPendientes = 'Volver a pendientes';
  static const sinImagen = 'No se pudo cargar la imagen; intente nuevamente';
  static const yaNo = 'Esta revisión ya no está pendiente.';
  static const misVerif = 'Mis verificaciones';
  static const pendRev = 'Pendiente de revisión';
  static const revisada = 'Revisada';
  static const vencidaFila = 'No concluyente — verifique por otros medios';
  static const verVacia = 'No tiene verificaciones con posible coincidencia';
  static const resultadoInicial = 'Resultado inicial:';
  static const posible = 'Posible coincidencia — requiere revisión';
  static const estadoPend = 'Estado: Pendiente de revisión';
  static const revConfirmada = 'Posible coincidencia confirmada por el revisor. Verifique la identidad con el DNI antes de actuar.';
  static const revDescartada = 'Revisión: coincidencia descartada por el revisor';
  static const revNoConcluyente = 'Revisión: no concluyente — verifique por otros medios';
}

const String cid1 = '0d6f3a2e-0000-4000-8000-00000000a1b2';
const String cid2 = '0d6f3a2e-0000-4000-8000-00000000c3d4';
String corto(String cid) => 'V-${cid.substring(cid.length - 4)}';

/// "dd/mm hh:mm" en la hora local, como la muestra la app.
String ddmmhhmm(String iso) {
  final d = DateTime.parse(iso).toLocal();
  return '${dosDigitos(d.day)}/${dosDigitos(d.month)} ${dosDigitos(d.hour)}:${dosDigitos(d.minute)}';
}

String hhmm(String iso) {
  final d = DateTime.parse(iso).toLocal();
  return '${dosDigitos(d.hour)}:${dosDigitos(d.minute)}';
}

Map<String, Object?> enCola(String rid, String cid, String creada, {int candidatos = 1}) => {
      'revision_id': rid,
      'consulta_id': cid,
      'creada_en': creada,
      'vence_en': '2026-11-27T15:04:00Z',
      'agente': {'nombre': personas['agente']!.nombre},
      'motivo': {'codigo': 'operativo', 'texto': null},
      'candidatos': candidatos,
    };

Map<String, Object?> detalle(String rid, String cid, {int candidatos = 1}) => {
      ...enCola(rid, cid, '2026-11-26T14:10:00Z')..remove('candidatos'),
      'estado': 'pendiente',
      'candidatos': [for (var i = 1; i <= candidatos; i++) {'orden': i}],
    };


// --- Mecánica de búsqueda (M-3 del encargo: la prueba se apartó en su primera corrida) ---------
// REV y VER arman textos con RichText y en varias piezas, y la vista de flutter_test es de 800×600:
// se busca también en RichText, se compara el texto a la vista con los espacios normalizados y,
// antes de tocar, se desplaza hasta el elemento.

Finder tx(String s) => find.text(s, findRichText: true);
Finder txc(String s) => find.textContaining(s, findRichText: true);

/// Todo el texto a la vista en una línea (las piezas de una fila quedan separadas por un espacio).
String plano(WidgetTester t) => arbol(t).replaceAll(RegExp(r'\s+'), ' ');

Future<void> aLaVista(WidgetTester t, Finder f) async {
  if (f.hitTestable().evaluate().isNotEmpty) return;
  final desplazables = find.byWidgetPredicate((w) => w is Scrollable && w.axisDirection == AxisDirection.down);
  if (desplazables.evaluate().isNotEmpty) {
    try {
      await t.scrollUntilVisible(f, 150, scrollable: desplazables.last, maxScrolls: 40);
    } on StateError {
      // no está en ese desplazable: se intenta con ensureVisible
    }
  }
  if (f.hitTestable().evaluate().isEmpty && f.evaluate().isNotEmpty) {
    await t.ensureVisible(f.last);
  }
  await t.pump();
}

/// M-3 adenda: la carga y la decodificación de las imágenes de REV-02 necesitan tiempo real
/// (en `flutter_test` el tiempo es simulado): se deja correr en `runAsync` y después se dibuja.
Future<void> cargarImagenes(WidgetTester t, {int vueltas = 15}) async {
  for (var i = 0; i < vueltas; i++) {
    await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 100)));
    await t.pump(const Duration(milliseconds: 50));
  }
}

/// M-3 adenda 3: las imágenes de REV-02 se buscan por lo que se ve. Un `Image` dibuja con un
/// `RawImage`, y una imagen decodificada a mano también: se cuentan los `RawImage` con imagen.
Finder imagenesDibujadas() => find.byWidgetPredicate((w) => w is RawImage && w.image != null,
    description: 'imágenes dibujadas (RawImage con imagen)');

/// Exige 2 imágenes del mismo tamaño, una al lado de la otra (CAPTURA y REFERENCIA, REV-02).
void dosLadoALado(WidgetTester t) {
  final f = imagenesDibujadas();
  expect(f, findsNWidgets(2), reason: 'las dos imágenes lado a lado');
  final a = t.getRect(f.at(0)), b = t.getRect(f.at(1));
  expect(a.size, b.size, reason: 'CAPTURA y REFERENCIA no son del mismo tamaño');
  expect((a.center.dy - b.center.dy).abs() < a.height / 2, isTrue, reason: 'no están en la misma fila');
  expect(a.overlaps(b), isFalse, reason: 'se superponen');
}

Future<void> tocarH(WidgetTester t, String texto) async {
  final f = tx(texto);
  await aLaVista(t, f);
  expect(f.hitTestable(), findsWidgets, reason: 'texto tocable "$texto"');
  await t.tap(f.hitTestable().last, warnIfMissed: false);
  await t.pump();
}

Future<void> escribirH(WidgetTester t, String etiqueta, String texto) async {
  await aLaVista(t, campo(etiqueta));
  await escribir(t, etiqueta, texto);
}

void main() {
  late Entorno e;

  setUp(() => e = Entorno());

  Future<void> entrar(WidgetTester t, String rol) async {
    prepararPlataforma(t);
    await montar(t, e);
    await ingresar(t, personas[rol]!.usuario, 'clave');
    await esperar(t, tx(rol == 'agente' ? T.rolAgente : T.rolRevisor));
  }

  void sinPalabraProhibida(WidgetTester t) =>
      expect(arbol(t).toLowerCase().contains(raizProhibida), isFalse, reason: 'palabra prohibida');

  List<Llamada> decisiones() => e.servidor.llamadas.where((l) => l.metodo == 'POST' && l.ruta.endsWith('/decision')).toList();

  /// Revisor con una cola: r-1 (cid1, la más antigua) y r-2 (cid2). r-1 tiene `candidatos`.
  void colaRevisor({int candidatos = 1, Manejador? captura, Manejador? decisionR}) {
    e.servidor.sesionValida('revisor');
    e.servidor.rutas
      ..['GET /v1/revisiones'] = ((_) => Resp(200, {
            'revisiones': [
              enCola('r-1', cid1, '2026-11-26T14:10:00Z', candidatos: candidatos),
              enCola('r-2', cid2, '2026-11-26T14:40:00Z'),
            ]
          }))
      ..['GET /v1/revisiones/r-1'] = ((_) => Resp(200, detalle('r-1', cid1, candidatos: candidatos)))
      ..['GET /v1/revisiones/r-1/captura'] = captura ?? ((_) => imagen(png1x1, 'image/png'))
      ..['POST /v1/revisiones/r-1/decision'] = decisionR ??
          ((ll) => Resp(200, {'revision_id': 'r-1', 'decision': ll.cuerpoMapa['decision'], 'decidida_en': '2026-11-26T15:20:00Z'}));
    for (var i = 1; i <= candidatos; i++) {
      e.servidor.rutas['GET /v1/revisiones/r-1/referencia/$i'] = (_) => imagen(png1x1, 'image/png');
    }
  }

  Future<void> abrirRev02(WidgetTester t) async {
    await entrar(t, 'revisor');
    await tocarH(t, H.pendientes);
    await esperar(t, txc(corto(cid1)));
    await t.tap(txc(corto(cid1)).hitTestable().first, warnIfMissed: false);
    await esperar(t, txc('Revisar ${corto(cid1)}'));
    await cargarImagenes(t);
    await asentar(t);
  }

  // ===========================================================================================
  // Revisor
  // ===========================================================================================

  group('HU-06 — revisor (REV-01 a REV-04)', () {
    testWidgets('inicio del revisor: "Pendientes de revisión" habilitada y abre REV-01, sin badges', (t) async {
      colaRevisor();
      await entrar(t, 'revisor');
      esperaHabilitado(t, tx(H.pendientes), true);
      expect(find.byType(Badge), findsNothing);
      await tocarH(t, H.pendientes);
      await esperar(t, txc(corto(cid1)));
    });

    testWidgets('REV-01: tarjetas con ⏳, V-xxxx, dd/mm hh:mm, Usuario y Motivo, las más antiguas primero; sin score', (t) async {
      colaRevisor();
      await entrar(t, 'revisor');
      await tocarH(t, H.pendientes);
      await esperar(t, txc(corto(cid2)));
      final todo = plano(t);
      expect(todo, contains('⏳'));
      expect(todo, contains(ddmmhhmm('2026-11-26T14:10:00Z')));
      expect(todo, contains('Usuario: ${personas['agente']!.nombre}'));
      expect(todo, contains('Motivo: Operativo'));
      expect(todo.indexOf(corto(cid1)), lessThan(todo.indexOf(corto(cid2))), reason: 'no va la más antigua primero');
      expect(todo.toLowerCase(), isNot(contains('score')));
      sinPalabraProhibida(t);
    });

    testWidgets('REV-01 vacía: "No hay coincidencias pendientes"', (t) async {
      e.servidor.sesionValida('revisor');
      e.servidor.rutas['GET /v1/revisiones'] = (_) => const Resp(200, {'revisiones': []});
      await entrar(t, 'revisor');
      await tocarH(t, H.pendientes);
      await esperar(t, tx(H.vacia));
    });

    testWidgets('REV-02: "Revisar V-xxxx", motivo, CAPTURA y REFERENCIA, tres opciones sin preselección; sin score', (t) async {
      colaRevisor();
      await abrirRev02(t);
      for (final x in [H.motivoConsulta, H.captura, H.referencia, H.decision, H.confirmar, H.descartar, H.noConcluyente, H.guardar]) {
        expect(txc(x), findsWidgets, reason: 'REV-02: falta "$x"');
      }
      expect(campo(H.motivoDecision), findsOneWidget);
      expect(txc('Candidato ‹'), findsNothing, reason: 'con 1 candidato no hay "Candidato ‹ n de N ›"');
      for (final r in find.byWidgetPredicate((w) => w is RadioGroup || w is Radio || w is ChoiceChip || w is SegmentedButton).evaluate()) {
        final w = r.widget;
        if (w is RadioGroup) expect(w.groupValue, isNull, reason: 'hay una opción preseleccionada');
        if (w is ChoiceChip) expect(w.selected, isFalse, reason: 'hay una opción preseleccionada');
      }
      expect(arbol(t).toLowerCase(), isNot(contains('score')));
      dosLadoALado(t);
      sinPalabraProhibida(t);
    });

    testWidgets('REV-02 con 3 candidatos: "Candidato ‹ 1 de 3 ›" y pide la referencia de cada orden', (t) async {
      colaRevisor(candidatos: 3);
      await abrirRev02(t);
      expect(txc('1 de 3'), findsWidgets);
      expect(e.servidor.a('GET /v1/revisiones/r-1/referencia/1'), isNotEmpty);
    });

    testWidgets('REV-03: guardar sin opción y sin motivo → "Elija una decisión" y "Escriba el motivo de su decisión."; no se envía nada', (t) async {
      colaRevisor();
      await abrirRev02(t);
      await tocarH(t, H.guardar);
      await asentar(t);
      expect(txc(H.elija), findsWidgets);
      expect(txc(H.escribaMotivo), findsWidgets);
      expect(decisiones(), isEmpty);
    });

    testWidgets('REV-03: con opción y sin motivo → "Escriba el motivo de su decisión."; no se envía nada', (t) async {
      colaRevisor();
      await abrirRev02(t);
      await tocarH(t, H.descartar);
      await tocarH(t, H.guardar);
      await asentar(t);
      expect(txc(H.escribaMotivo), findsWidgets);
      expect(txc(H.elija), findsNothing);
      expect(decisiones(), isEmpty);
    });

    testWidgets('REV-04: "Descartar" con motivo → POST con decision y motivo; ✓, "Decisión registrada", "V-xxxx · Descartar · hh:mm", "Volver a pendientes" refresca', (t) async {
      colaRevisor();
      await abrirRev02(t);
      await tocarH(t, H.descartar);
      await escribirH(t, H.motivoDecision, 'La referencia no coincide con la captura');
      await tocarH(t, H.guardar);
      await esperar(t, tx(H.registrada));
      final d = decisiones().single.cuerpoMapa;
      expect(d['decision'], 'descartar');
      expect(d['motivo'], 'La referencia no coincide con la captura');
      expect(plano(t), contains('✓'));
      expect(plano(t), contains('${corto(cid1)} · ${H.descartar} · ${hhmm('2026-11-26T15:20:00Z')}'));
      final antes = e.servidor.a('GET /v1/revisiones').length;
      await tocarH(t, H.volverPendientes);
      await esperarQue(t, () => e.servidor.a('GET /v1/revisiones').length > antes, razon: 'no refrescó la cola');
    });

    for (final estado in [410, 503, -1]) {
      testWidgets('REV-02 sin imagen ($estado): "No se pudo cargar la imagen; intente nuevamente", Reintentar y Volver; no se puede decidir', (t) async {
        colaRevisor(captura: (_) => estado == -1 ? red : errorApi(estado, estado == 410 ? 'CAPTURA_ELIMINADA' : 'SERVICIO_NO_DISPONIBLE', 'x'));
        await entrar(t, 'revisor');
        await tocarH(t, H.pendientes);
        await esperar(t, txc(corto(cid1)));
        await t.tap(txc(corto(cid1)).hitTestable().first, warnIfMissed: false);
        await cargarImagenes(t);
        await esperar(t, tx(H.sinImagen));
        expect(tx(T.reintentar), findsWidgets);
        expect(tx(T.volver), findsWidgets);
        final guardar = tx(H.guardar);
        if (guardar.evaluate().isNotEmpty) esperaHabilitado(t, tx(H.guardar), false);
        expect(decisiones(), isEmpty);
      });
    }

    testWidgets('409: "Esta revisión ya no está pendiente." y "Volver a pendientes" refresca la cola', (t) async {
      colaRevisor(decisionR: (_) => errorApi(409, 'REVISION_NO_PENDIENTE', 'x'));
      await abrirRev02(t);
      await tocarH(t, H.confirmar);
      await escribirH(t, H.motivoDecision, 'Coinciden los rasgos principales');
      await tocarH(t, H.guardar);
      await esperar(t, tx(H.yaNo));
      expect(tx(H.registrada), findsNothing);
      final antes = e.servidor.a('GET /v1/revisiones').length;
      await tocarH(t, H.volverPendientes);
      await esperarQue(t, () => e.servidor.a('GET /v1/revisiones').length > antes, razon: 'no refrescó la cola');
    });

    for (final caso in ['503', 'red', 'inesperada']) {
      testWidgets('REV-01 con error ($caso): "No se pudo completar la operación; intente nuevamente" y Reintentar; ningún estado inventado', (t) async {
        e.servidor.sesionValida('revisor');
        e.servidor.rutas['GET /v1/revisiones'] = (_) => switch (caso) {
              '503' => errorApi(503, 'SERVICIO_NO_DISPONIBLE', 'x'),
              'red' => red,
              _ => const Resp(200, {'otra': 'cosa'}),
            };
        await entrar(t, 'revisor');
        await tocarH(t, H.pendientes);
        await esperar(t, tx(T.otroError));
        expect(tx(T.reintentar), findsWidgets);
        expect(tx(H.vacia), findsNothing, reason: 'un error no es una cola vacía');
      });
    }

    testWidgets('REV-01 con 403: ERR-01', (t) async {
      e.servidor.sesionValida('revisor');
      e.servidor.rutas['GET /v1/revisiones'] = (_) => errorApi(403, 'SIN_PERMISO', 'No tiene permiso para usar esta función');
      await entrar(t, 'revisor');
      await tocarH(t, H.pendientes);
      await esperar(t, tx(T.sinPermiso));
    });

    testWidgets('imágenes solo en memoria: MemoryImage, nada en la caché de imágenes al salir de REV-02, sin claves nuevas', (t) async {
      colaRevisor();
      await abrirRev02(t);
      final antes = Map.of(await e.almacen.leerTodo()); // después del login (M-3)
      dosLadoALado(t); // si no hay imágenes, esta prueba falla (antes pasaba sin verificar nada)
      for (final el in imagenesDibujadas().evaluate()) {
        Image? img;
        el.visitAncestorElements((anc) {
          if (anc.widget is Image) {
            img = anc.widget as Image;
            return false;
          }
          return true;
        });
        if (img != null) {
          expect(img!.image, isA<MemoryImage>(), reason: 'imagen que no es de memoria: ${img!.image.runtimeType}');
        }
      }
      await atras(t);
      await asentar(t);
      expect(imageCache.currentSize, 0, reason: 'quedaron imágenes en la caché');
      expect(imageCache.liveImageCount, 0, reason: 'quedaron imágenes vivas');
      expect((await e.almacen.leerTodo()).keys.toSet().difference(antes.keys.toSet()), isEmpty);
    });
  });

  // ===========================================================================================
  // Agente
  // ===========================================================================================

  group('HU-06 — agente (VER-01 y VER-02)', () {
    Map<String, Object?> fila(String cid, String estado, String revEstado, String? decision, String cuando) => {
          'consulta_id': cid,
          'consultado_en': cuando,
          'estado': estado,
          // CONTRATO-HU-06 v1.2: revision.decidida_en dentro de 'revision'; null si pendiente o vencida.
          'revision': {
            'estado': revEstado,
            'decision': decision,
            'decidida_en': revEstado == 'decidida' ? '2026-11-26T15:20:00Z' : null,
          },
        };

    const cid3 = '0d6f3a2e-0000-4000-8000-00000000e5f6';

    void verificaciones(List<Map<String, Object?>> filas) {
      e.servidor.sesionValida('agente');
      e.servidor.rutas['GET /v1/consultas'] = (_) => Resp(200, {'consultas': filas});
      for (final f in filas) {
        e.servidor.rutas['GET /v1/consultas/${f['consulta_id']}'] = (_) => Resp(200, f);
      }
    }

    final tres = [
      fila(cid1, 'pendiente_revision', 'pendiente', null, '2026-11-26T15:00:00Z'),
      fila(cid2, 'revisada', 'decidida', 'confirmar', '2026-11-26T14:00:00Z'),
      fila(cid3, 'vencida', 'vencida', null, '2026-11-25T10:00:00Z'),
    ];

    testWidgets('HOME-01: "Mis verificaciones" habilitada y abre VER-01, que pide /v1/consultas?tipo=rostro', (t) async {
      verificaciones(tres);
      await entrar(t, 'agente');
      esperaHabilitado(t, tx(H.misVerif), true);
      await tocarH(t, H.misVerif);
      await esperar(t, txc(corto(cid1)));
      expect(e.servidor.a('GET /v1/consultas').last.consulta['tipo'], 'rostro');
    });

    testWidgets('VER-01: "⏳ V-xxxx · Pendiente de revisión", "● V-xxxx · Revisada" y "⌛ V-xxxx · No concluyente — …"', (t) async {
      verificaciones(tres);
      await entrar(t, 'agente');
      await tocarH(t, H.misVerif);
      await esperar(t, txc(corto(cid3)));
      final todo = plano(t);
      expect(todo, contains('⏳ ${corto(cid1)} · ${H.pendRev}'));
      expect(todo, contains('● ${corto(cid2)} · ${H.revisada}'));
      expect(todo, contains('⌛ ${corto(cid3)} · ${H.vencidaFila}'));
      expect(todo.toLowerCase(), isNot(contains('score')));
      sinPalabraProhibida(t);
    });

    testWidgets('VER-01 vacía: "No tiene verificaciones con posible coincidencia"', (t) async {
      verificaciones([]);
      await entrar(t, 'agente');
      await tocarH(t, H.misVerif);
      await esperar(t, tx(H.verVacia));
    });

    Future<void> abrirVer02(WidgetTester t, String cid) async {
      await entrar(t, 'agente');
      await tocarH(t, H.misVerif);
      await esperar(t, txc(corto(cid)));
      await t.tap(txc(corto(cid)).hitTestable().first, warnIfMissed: false);
      await esperar(t, txc(H.resultadoInicial));
      await asentar(t);
    }

    testWidgets('VER-02 pendiente: "V-xxxx · dd/mm hh:mm", resultado inicial y "Estado: Pendiente de revisión"', (t) async {
      verificaciones(tres);
      await abrirVer02(t, cid1);
      final todo = plano(t);
      expect(todo, contains('${corto(cid1)} · ${ddmmhhmm('2026-11-26T15:00:00Z')}'));
      expect(todo, contains('${H.resultadoInicial} ${H.posible}'));
      expect(todo, contains(H.estadoPend));
      expect(todo, isNot(contains('Revisión:')));
    });

    for (final (decision, texto) in [
      ('confirmar', H.revConfirmada),
      ('descartar', H.revDescartada),
      ('no_concluyente', H.revNoConcluyente),
    ]) {
      testWidgets('VER-02 revisada ($decision): "$texto" con la hora, sin el motivo del revisor', (t) async {
        verificaciones([fila(cid2, 'revisada', 'decidida', decision, '2026-11-26T14:00:00Z')]);
        await abrirVer02(t, cid2);
        final todo = plano(t);
        expect(todo, contains(texto));
        expect(todo, contains(hhmm('2026-11-26T15:20:00Z')));
        expect(todo, isNot(contains('Motivo de la decisión')));
        sinPalabraProhibida(t);
      });
    }

    testWidgets('VER-02 vencida: "No concluyente — verifique por otros medios" en lugar de la revisión', (t) async {
      verificaciones(tres);
      await abrirVer02(t, cid3);
      final todo = plano(t);
      expect(todo, contains(H.vencidaFila));
      expect(todo, isNot(contains('Revisión:')));
      expect(todo, isNot(contains(H.estadoPend)));
    });

    testWidgets('VER-01 con error de red: mensaje genérico y Reintentar; nunca un estado de revisión', (t) async {
      e.servidor.sesionValida('agente');
      e.servidor.rutas['GET /v1/consultas'] = (_) => red;
      await entrar(t, 'agente');
      await tocarH(t, H.misVerif);
      await esperar(t, tx(T.otroError));
      expect(tx(T.reintentar), findsWidgets);
      for (final x in [H.pendRev, H.revisada, H.vencidaFila, H.verVacia]) {
        expect(txc(x), findsNothing, reason: 'un error mostró "$x"');
      }
    });
  });
}
