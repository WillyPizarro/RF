// CONTRATO-HU-13 v1.3 §3 y wireframes fijados por UX.
import 'dart:async';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/rendering.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as img;

import 'hu06_test.dart' show H, cargarImagenes, cid1, cid2, corto;
import 'hu09_test.dart' show A;
import 'hu12_test.dart'
    show
        Prueba,
        conReloj,
        confirmada1,
        consultas,
        consultasCon,
        fecha,
        pendiente1;
import 'soporte/dobles_hu09.dart';
import 'soporte/pantalla.dart';
import 'soporte/servidor_falso.dart';

const dni =
    'Posible coincidencia confirmada por el revisor. Verifique la identidad con el DNI antes de actuar.';
const varias = 'Hay varias posibles coincidencias. El revisor no señaló cuál.';
const abrirFoto = 'Ver foto de referencia';
const cargandoFoto = 'Cargando foto de referencia…';
const rotulo = 'Foto de referencia';
const errorFoto = 'No se pudo cargar la foto de referencia; intente nuevamente';
const sinDatos =
    'No se pudieron cargar los datos de la persona ni el aviso simulado al 105; intente nuevamente';

const candidatos = [
  ('REQ-SINT-1301', 'Persona Sintética Uno'),
  ('REQ-SINT-1302', 'Persona Sintética Dos'),
  ('REQ-SINT-1303', 'Persona Sintética Tres'),
];

final fotos = [
  img.encodePng(
    img.Image(width: 8, height: 16)..setPixelRgb(0, 0, 125, 15, 42),
  ),
  img.encodePng(
    img.Image(width: 18, height: 7)..setPixelRgb(0, 0, 27, 100, 15),
  ),
  img.encodePng(img.Image(width: 10, height: 10)),
];

Finder texto(String valor) => find.text(valor, findRichText: true);
Finder contiene(String valor) => find.textContaining(valor, findRichText: true);
Finder fotosEnPantalla() =>
    find.byWidgetPredicate((w) => w is RawImage && w.image != null);
String rutaFoto(int orden, [String cid = cid1]) =>
    'GET /v1/consultas/$cid/referencia/$orden';

List<Llamada> pedidosFoto(Prueba p) => p.servidor.llamadas
    .where((r) => r.metodo == 'GET' && r.ruta.contains('/referencia/'))
    .toList();

AvisoFalso instalar(
  Prueba p, {
  int cantidad = 1,
  String cid = cid1,
  String? registrado,
}) => AvisoFalso(
  p.servidor,
  cid,
  tipo: 'rostro',
  registradoEn: registrado,
  mensaje: mensajeRostro(candidatos.take(cantidad).toList()),
)..instalar();

void instalarFotos(Prueba p, {String cid = cid1}) {
  for (var orden = 1; orden <= fotos.length; orden++) {
    final bytes = fotos[orden - 1];
    p.servidor.rutas[rutaFoto(orden, cid)] = (_) => imagen(bytes, 'image/png');
  }
}

Future<void> abrir(Prueba p, {Map<String, Object?>? detalle}) async {
  final fila = detalle ?? confirmada1;
  p.servidor.rutas[consultas] = (_) => consultasCon([fila]);
  await p.iniciar();
  await p.abrirVerificacion1(fila);
}

Future<void> toque(WidgetTester t, Finder f) async {
  await esperar(t, f);
  await t.ensureVisible(f);
  await t.pump();
  await t.tap(f);
  await t.pump();
}

void revisarFoto(WidgetTester t, String etiqueta, int ancho, int alto) {
  final f = find.bySemanticsLabel(etiqueta);
  expect(f, findsOneWidget);
  final imagen = t
      .widgetList<RawImage>(fotosEnPantalla())
      .singleWhere((r) => r.image!.width == ancho && r.image!.height == alto);
  expect(imagen.fit, isNot(anyOf(BoxFit.cover, BoxFit.fill)));
  expect(t.getSize(find.byWidget(imagen)).height, lessThanOrEqualTo(360));
}

Future<ui.Image> capturarPantalla(WidgetTester t) {
  final vista = t.binding.renderViews.single;
  return (vista.debugLayer! as OffsetLayer).toImage(vista.paintBounds);
}

Future<void> esperarFotos(WidgetTester t, [int cantidad = 1]) async {
  for (var intento = 0; intento < 15; intento++) {
    if (fotosEnPantalla().evaluate().length == cantidad) return;
    await cargarImagenes(t, vueltas: 1);
  }
  expect(fotosEnPantalla(), findsNWidgets(cantidad));
}

bool tieneFoco(WidgetTester t, Finder control) {
  final semantica = t.getSemantics(control).getSemanticsData();
  if (semantica.flagsCollection.isFocused.toBoolOrNull() == true) return true;
  final contexto = FocusManager.instance.primaryFocus?.context;
  if (contexto == null) return false;
  return find
      .descendant(
        of: find.byElementPredicate((e) => identical(e, contexto)),
        matching: control,
        matchRoot: true,
      )
      .evaluate()
      .isNotEmpty;
}

Finder botonFoto(int orden, int cantidad) => find.bySemanticsLabel(
  cantidad == 1 ? abrirFoto : '$abrirFoto, candidato $orden de $cantidad',
);

Future<void> pintarSinAvanzar(WidgetTester t, Finder control) async {
  for (var frame = 0; frame < 8 && control.evaluate().isEmpty; frame++) {
    await t.pump();
  }
  expect(control, findsOneWidget);
}

Future<Offset> recuperarSinDatos(
  Prueba p,
  AvisoFalso av, {
  Duration demora = Duration.zero,
}) async {
  final t = p.t;
  final respuesta = Completer<Resp>();
  av.respuestaGet = (_) => av.gets.length == 1 ? red : respuesta.future;
  await abrir(p);
  await esperar(t, texto(sinDatos));
  final reintentar = find.bySemanticsLabel(A.reintentarEtiqueta);
  await t.ensureVisible(reintentar);
  await t.pump();
  final centro = t.getCenter(reintentar);
  await t.tapAt(centro);
  await t.pump();
  expect(av.gets, hasLength(2));
  await t.pump(demora);
  expect(texto(A.avisar), findsNothing);
  respuesta.complete(Resp(200, av.vista));
  // Pintar la recuperación manteniendo el reloj en el instante de la respuesta.
  await pintarSinAvanzar(t, texto(A.avisar));
  return centro;
}

void sinAccionEnVer02(Prueba p, AvisoFalso av) {
  expect(pedidosFoto(p), isEmpty);
  expect(texto(A.simulacion), findsNothing);
  expect(texto(A.avisar), findsOneWidget);
  expect(av.posts, isEmpty);
  p.sinUbicacion();
}

final class ArchivosObservados extends IOOverrides {
  final rutas = <String>[];

  @override
  File createFile(String path) {
    rutas.add(path);
    return super.createFile(path);
  }
}

void main() {
  conReloj('un reintento fallido no acorta la pausa del siguiente', (
    t,
  ) async {
    final p = Prueba(t, 'agente');
    final av = instalar(p);
    instalarFotos(p);
    final fallo = Completer<Resp>();
    final exito = Completer<Resp>();
    av.respuestaGet = (_) => switch (av.gets.length) {
      1 => red,
      2 => fallo.future,
      _ => exito.future,
    };
    await abrir(p);
    await esperar(t, texto(sinDatos));
    final reintentar = find.bySemanticsLabel(A.reintentarEtiqueta);
    await toque(t, reintentar);
    expect(av.gets, hasLength(2));
    fallo.complete(red);
      await t.pump();
    final instanteDelFallo = t.binding.clock.now();
    await t.pump(const Duration(milliseconds: 200));
    await pintarSinAvanzar(t, reintentar);
    esperaHabilitado(t, reintentar, true);
    await toque(t, reintentar);
    expect(av.gets, hasLength(3));
    expect(
      t.binding.clock.now().difference(instanteDelFallo),
      const Duration(milliseconds: 200),
    );
    exito.complete(Resp(200, av.vista));
    await pintarSinAvanzar(t, texto(A.avisar));
    final foto = botonFoto(1, 1);

    await t.pump(const Duration(milliseconds: 400));
    await toque(t, foto);
    if (pedidosFoto(p).isNotEmpty) await esperarFotos(t);
    sinAccionEnVer02(p, av);

    await t.pump(const Duration(milliseconds: 101));
    sinAccionEnVer02(p, av);
    await toque(t, foto);
    expect(pedidosFoto(p).map((r) => r.toString()), [rutaFoto(1)]);
    await esperarFotos(t);
  });

  for (final cantidad in [1, 2, 3]) {
    conReloj(
      'M-9: dos toques en el centro de Reintentar con $cantidad candidatos',
      (t) async {
        t.view.physicalSize = const Size(393, 850);
        t.view.devicePixelRatio = 1;
        addTearDown(t.view.reset);
        final p = Prueba(t, 'agente');
        final av = instalar(p, cantidad: cantidad);
        instalarFotos(p);
        final centro = await recuperarSinDatos(p, av);
        expect(texto(sinDatos), findsNothing);
        expect(botonFoto(1, cantidad), findsOneWidget);
        await t.tapAt(centro);
        await t.pump();
        if (pedidosFoto(p).isNotEmpty) await esperarFotos(t);
        sinAccionEnVer02(p, av);
        await t.pump(const Duration(milliseconds: 501));
        sinAccionEnVer02(p, av);
        expect(av.gets, hasLength(2));
      },
    );
  }

  // Orden cero representa el aviso. Cada acción tiene su propia recuperación,
  // de modo que una apertura temprana no impida probar las demás.
  for (final orden in [1, 2, 3, 0]) {
    final accion = orden == 0 ? A.avisar : '$abrirFoto del candidato $orden';
    conReloj('M-9: $accion ignora un toque a 499 ms y responde a 500 ms', (
      t,
    ) async {
      t.view.physicalSize = const Size(600, 1500);
      t.view.devicePixelRatio = 1;
      addTearDown(t.view.reset);
      final p = Prueba(t, 'agente');
      p.ubicacion.leera(null);
      final av = instalar(p, cantidad: 3);
      instalarFotos(p);
      await recuperarSinDatos(p, av, demora: const Duration(milliseconds: 700));
      final aviso = texto(A.avisar);
      final objetivo = orden == 0 ? aviso : botonFoto(orden, 3);
      final posicion = t.getRect(objetivo);
      esperaHabilitado(t, objetivo, true);
      expect(tieneFoco(t, aviso), isTrue);

      await t.pump(const Duration(milliseconds: 499));
      expect(objetivo.hitTestable(), findsOneWidget);
      await t.tap(objetivo);
      await t.pump();
      if (pedidosFoto(p).isNotEmpty) await esperarFotos(t);
      sinAccionEnVer02(p, av);

      await t.pump(const Duration(milliseconds: 1));
      sinAccionEnVer02(p, av);
      expect(t.getRect(objetivo), posicion);
      esperaHabilitado(t, objetivo, true);
      expect(tieneFoco(t, aviso), isTrue);
      await t.tap(objetivo);
      await t.pump();
      if (orden == 0) {
        await esperar(t, texto(A.simulacion));
        expect(pedidosFoto(p), isEmpty);
      } else {
        expect(pedidosFoto(p).map((r) => r.toString()), [rutaFoto(orden)]);
        await esperarFotos(t);
        expect(texto(A.simulacion), findsNothing);
      }
      expect(av.posts, isEmpty);
    });
  }

  for (final aviso in [false, true]) {
    final accion = aviso ? A.avisar : abrirFoto;
    conReloj('M-9: primera carga, $accion responde sin avanzar el reloj', (
      t,
    ) async {
      final p = Prueba(t, 'agente');
      p.ubicacion.leera(null);
      final av = instalar(p);
      final respuesta = Completer<Resp>();
      av.respuestaGet = (_) => respuesta.future;
      instalarFotos(p);
      await abrir(p);
      expect(av.gets, hasLength(1));
      final instante = t.binding.clock.now();
      respuesta.complete(Resp(200, av.vista));
      await t.pump();
      await toque(t, aviso ? texto(A.avisar) : botonFoto(1, 1));
      expect(t.binding.clock.now(), instante);
      if (aviso) {
        await esperar(t, texto(A.simulacion));
        expect(pedidosFoto(p), isEmpty);
      } else {
        expect(pedidosFoto(p).map((r) => r.toString()), [rutaFoto(1)]);
        await esperarFotos(t);
      }
      expect(av.posts, isEmpty);
    });
  }

  conReloj(
    'confirmación y DNI se ven mientras carga el aviso; la foto carga solo al tocar',
    (t) async {
      final p = Prueba(t, 'agente');
      final av = instalar(p);
      final avisoPendiente = Completer<Resp>();
      final fotoPendiente = Completer<Resp>();
      av.respuestaGet = (_) => avisoPendiente.future;
      p.servidor.rutas[rutaFoto(1)] = (_) => fotoPendiente.future;
      await abrir(p);
      await esperar(t, texto(dni));
      expect(texto(abrirFoto), findsNothing);
      expect(pedidosFoto(p), isEmpty);
      avisoPendiente.complete(Resp(200, av.vista));
      await esperar(t, texto(abrirFoto));
      expect(contiene(candidatos.first.$1), findsOneWidget);
      expect(contiene(candidatos.first.$2), findsOneWidget);
      expect(texto('Candidato 1 de 1'), findsNothing);
      expect(texto(varias), findsNothing);
      final boton = texto(abrirFoto);
      expect(
        t.getSemantics(find.bySemanticsLabel(abrirFoto)).rect.height,
        greaterThanOrEqualTo(48),
      );
      expect(
        t.getTopLeft(texto(dni)).dy,
        lessThan(t.getTopLeft(contiene(candidatos.first.$1)).dy),
      );
      final posicion = t.getCenter(boton);
      await toque(t, boton);
      await esperar(t, texto(cargandoFoto));
      expect(texto(dni), findsOneWidget);
      final estado = find.bySemanticsLabel(cargandoFoto);
      expect(
        t
            .getSemantics(estado)
            .getSemanticsData()
            .flagsCollection
            .isEnabled
            .toBoolOrNull(),
        isFalse,
      );
      await t.tapAt(posicion);
      await asentar(t);
      expect(pedidosFoto(p).map((r) => r.toString()), [rutaFoto(1)]);
      expect(pedidosFoto(p).single.token, p.servidor.ultimoAcceso);
      fotoPendiente.complete(imagen(fotos[0], 'image/png'));
      await esperarFotos(t);
      await esperar(t, texto(rotulo));
      revisarFoto(
        t,
        '$rotulo, código de requisitoria ${candidatos.first.$1}',
        8,
        16,
      );
      expect(
        tieneFoco(
          t,
          find.bySemanticsLabel(
            '$rotulo, código de requisitoria ${candidatos.first.$1}',
          ),
        ),
        isTrue,
      );
      expect(texto(abrirFoto), findsNothing);
      expect(texto(dni), findsOneWidget);
    },
  );

  for (final cantidad in [2, 3]) {
    conReloj(
      '$cantidad candidatos en orden, con fotos independientes bajo cada código',
      (t) async {
        t.view.physicalSize = const Size(800, 1500);
        t.view.devicePixelRatio = 1;
        addTearDown(t.view.reset);
        final p = Prueba(t, 'agente');
        instalar(p, cantidad: cantidad);
        instalarFotos(p);
        await abrir(p);
        await esperar(t, texto(varias));
        for (var i = 0; i < cantidad; i++) {
          final f = texto('Candidato ${i + 1} de $cantidad');
          expect(f, findsOneWidget);
          final y = t.getTopLeft(f).dy;
          final previo = i == 0
              ? texto(varias)
              : texto('Candidato $i de $cantidad');
          expect(y, greaterThan(t.getTopLeft(previo).dy));
          expect(contiene(candidatos[i].$1), findsOneWidget);
          expect(contiene(candidatos[i].$2), findsOneWidget);
        }
        expect(pedidosFoto(p), isEmpty);
        await toque(
          t,
          find.bySemanticsLabel('$abrirFoto, candidato 2 de $cantidad'),
        );
        await esperarFotos(t);
        final fotoDos =
            '$rotulo, candidato 2 de $cantidad, código de requisitoria ${candidatos[1].$1}';
        revisarFoto(t, fotoDos, 18, 7);
        expect(
          t.getTopLeft(find.bySemanticsLabel(fotoDos)).dy,
          greaterThan(t.getTopLeft(contiene(candidatos[1].$2)).dy),
        );
        await toque(
          t,
          find.bySemanticsLabel('$abrirFoto, candidato 1 de $cantidad'),
        );
        await esperarFotos(t, 2);
        revisarFoto(
          t,
          '$rotulo, candidato 1 de $cantidad, código de requisitoria ${candidatos[0].$1}',
          8,
          16,
        );
        expect(pedidosFoto(p).map((r) => r.toString()), [
          rutaFoto(2),
          rutaFoto(1),
        ]);
      },
    );
  }

  conReloj(
    'el sondeo de HU-12 no solicita fotos ni vuelve a pedir una que ya está abierta',
    (t) async {
      final p = Prueba(t, 'agente');
      instalar(p);
      instalarFotos(p);
      await abrir(p, detalle: pendiente1);
      p.confirmarPorSondeo();
      await p.avanzar();
      await esperar(t, texto(abrirFoto));
      await p.avanzar();
      expect(p.sondeos.length, greaterThanOrEqualTo(3));
      expect(pedidosFoto(p), isEmpty);
      expect(fotosEnPantalla(), findsNothing);
      await toque(t, texto(abrirFoto));
      await esperarFotos(t);
      await p.avanzar();
      expect(pedidosFoto(p), hasLength(1));
      expect(fotosEnPantalla(), findsOneWidget);
    },
  );

  for (final (nombre, falla) in <(String, Resp)>[
    ('red', red),
    ('fuente', errorApi(503, 'FUENTE_NO_DISPONIBLE', 'Caso sintético')),
    ('bitácora', errorApi(503, 'SERVICIO_NO_DISPONIBLE', 'Caso sintético')),
    ('API anterior', errorApi(404, 'NO_ENCONTRADO', 'Caso sintético')),
    ('imagen ilegible', imagen([0x89, 0x50, 0x4e, 0x47], 'image/png')),
  ]) {
    conReloj(
      'error de $nombre queda en su candidato y el reintento lo recupera',
      (t) async {
        t.view.physicalSize = const Size(800, 1400);
        t.view.devicePixelRatio = 1;
        addTearDown(t.view.reset);
        final p = Prueba(t, 'agente');
        instalar(p, cantidad: 2);
        instalarFotos(p);
        final recuperacion = Completer<Resp>();
        var intentos = 0;
        p.servidor.rutas[rutaFoto(2)] = (_) =>
            ++intentos == 1 ? falla : recuperacion.future;
        await abrir(p);
        await toque(t, find.bySemanticsLabel('$abrirFoto, candidato 1 de 2'));
        await esperarFotos(t);
        await toque(t, find.bySemanticsLabel('$abrirFoto, candidato 2 de 2'));
        if (nombre == 'imagen ilegible') await cargarImagenes(t, vueltas: 3);
        await esperar(t, texto(errorFoto));
        expect(fotosEnPantalla(), findsOneWidget);
        expect(texto(dni), findsOneWidget);
        expect(contiene(candidatos[1].$2), findsOneWidget);
        expect(
          contiene('Sin coincidencia en la lista consultada'),
          findsNothing,
        );
        final reintentar = find.bySemanticsLabel(
          'Reintentar, foto de referencia, candidato 2 de 2',
        );
        await asentar(t, pasos: 4);
        expect(tieneFoco(t, reintentar), isTrue);
        await toque(t, reintentar);
        await esperar(t, texto(cargandoFoto));
        expect(texto(errorFoto), findsOneWidget);
        recuperacion.complete(imagen(fotos[1], 'image/png'));
        await esperarFotos(t, 2);
        expect(texto(errorFoto), findsNothing);
        expect(pedidosFoto(p).map((r) => r.toString()), [
          rutaFoto(1),
          rutaFoto(2),
          rutaFoto(2),
        ]);
      },
    );
  }

  conReloj('timeout de foto a los 15 s y descarte de la respuesta posterior', (
    t,
  ) async {
    final p = Prueba(t, 'agente');
    instalar(p);
    final pendiente = Completer<Resp>();
    p.servidor.rutas[rutaFoto(1)] = (_) => pendiente.future;
    await abrir(p);
    await toque(t, texto(abrirFoto));
    await p.avanzar(const Duration(seconds: 14));
    expect(find.bySemanticsLabel(cargandoFoto), findsOneWidget);
    expect(texto(errorFoto), findsNothing);
    await p.avanzar(const Duration(seconds: 2));
    await esperar(t, texto(errorFoto));
    pendiente.complete(imagen(fotos[0], 'image/png'));
    await asentar(t);
    expect(fotosEnPantalla(), findsNothing);
    expect(texto(errorFoto), findsOneWidget);
    expect(texto(dni), findsOneWidget);
  });

  conReloj(
    'sin datos usa el texto v1.2 y reintentar recupera los datos sin abrir foto',
    (t) async {
      final p = Prueba(t, 'agente');
      final av = instalar(p);
      var intentos = 0;
      av.respuestaGet = (_) => ++intentos == 1 ? red : Resp(200, av.vista);
      await abrir(p);
      await esperar(t, texto(sinDatos));
      expect(texto(A.preparar), findsNothing);
      expect(texto(dni), findsOneWidget);
      expect(texto(abrirFoto), findsNothing);
      expect(texto(A.avisar), findsNothing);
      expect(contiene(candidatos[0].$1), findsNothing);
      final reintentar = find.bySemanticsLabel(A.reintentarEtiqueta);
      await t.ensureVisible(reintentar);
      await t.pump();
      final punto = t.getCenter(reintentar);
      final antes = await t.runAsync(() => capturarPantalla(t));
      try {
        await toque(t, reintentar);
        await esperar(t, texto(abrirFoto));
        await esperar(t, texto(A.avisar));
        await asentar(t);
        expect(contiene(candidatos[0].$1), findsOneWidget);
        expect(contiene(candidatos[0].$2), findsOneWidget);
        expect(pedidosFoto(p), isEmpty);
        if (t.getRect(find.bySemanticsLabel(abrirFoto)).contains(punto)) {
          final evidencia = await t.runAsync(() async {
            final despues = await capturarPantalla(t);
            final carpeta = await Directory.systemTemp.createTemp(
              'hu13-reintentar-',
            );
            try {
              for (final (nombre, imagen) in [
                ('antes', antes!),
                ('despues', despues),
              ]) {
                final png = (await imagen.toByteData(
                  format: ui.ImageByteFormat.png,
                ))!;
                await File('${carpeta.path}/$nombre.png')
                    .writeAsBytes(png.buffer.asUint8List());
              }
              return carpeta.path;
            } finally {
              despues.dispose();
            }
          });
          fail(
            'El centro de Reintentar queda dentro de Ver foto de referencia. Capturas en $evidencia',
          );
        }
      } finally {
        antes?.dispose();
      }
    },
  );

  conReloj(
    'aviso al 105 ya registrado conserva código, nombre y acceso a la foto',
    (t) async {
      final p = Prueba(t, 'agente');
      instalar(p, registrado: registradoEnPrueba);
      instalarFotos(p);
      await abrir(p);
      await esperar(t, contiene(A.registrado));
      expect(contiene(candidatos[0].$1), findsOneWidget);
      expect(contiene(candidatos[0].$2), findsOneWidget);
      await toque(t, texto(abrirFoto));
      await esperarFotos(t);
      expect(contiene(A.registrado), findsOneWidget);
    },
  );

  for (final estado in [
    'pendiente',
    'descartar',
    'no_concluyente',
    'vencida',
  ]) {
    conReloj('VER-02 $estado no muestra datos personales ni ofrece foto', (
      t,
    ) async {
      final p = Prueba(t, 'agente');
      final av = instalar(p);
      final fila = switch (estado) {
        'pendiente' => pendiente1,
        'vencida' => {
          ...pendiente1,
          'estado': 'vencida',
          'revision': {'estado': 'vencida'},
        },
        _ => {
          ...confirmada1,
          'revision': {
            'estado': 'decidida',
            'decision': estado,
            'decidida_en': fecha,
          },
        },
      };
      await abrir(p, detalle: fila);
      await asentar(t);
      expect(contiene(H.resultadoInicial), findsWidgets);
      expect(texto(dni), findsNothing);
      expect(texto(abrirFoto), findsNothing);
      expect(contiene('Código de requisitoria'), findsNothing);
      expect(av.gets, isEmpty);
      expect(pedidosFoto(p), isEmpty);
    });
  }

  for (final (estado, codigo, pantalla) in [
    (401, 'SESION_VENCIDA', T.inactividad),
    (403, 'SIN_PERMISO', T.sinPermiso),
  ]) {
    conReloj(
      'HTTP $estado de la foto respeta la pantalla de la sesión o el permiso',
      (t) async {
        final p = Prueba(t, 'agente');
        instalar(p);
        p.servidor.rutas[rutaFoto(1)] = (_) =>
            errorApi(estado, codigo, 'Respuesta sintética');
        await abrir(p);
        await toque(t, texto(abrirFoto));
        await esperar(t, texto(pantalla));
        expect(fotosEnPantalla(), findsNothing);
        if (estado == 401) expect(p.entorno.almacen.datos, isEmpty);
      },
    );
  }

  conReloj(
    'una respuesta tardía del primer caso no aparece en el segundo ni al volver',
    (t) async {
      final p = Prueba(t, 'agente');
      instalar(p);
      instalar(p, cid: cid2);
      final segundo = {...confirmada1, 'consulta_id': cid2};
      final pendiente = Completer<Resp>();
      p.servidor.rutas[rutaFoto(1)] = (_) => pendiente.future;
      await abrir(p);
      p.detalleAgente(segundo);
      p.servidor.rutas[consultas] = (_) => consultasCon([confirmada1, segundo]);
      await toque(t, texto(abrirFoto));
      await atras(t);
      await p.avanzar();
      await toque(t, contiene(corto(cid2)).hitTestable().first);
      await esperar(t, texto(abrirFoto));
      pendiente.complete(imagen(fotos[0], 'image/png'));
      await asentar(t);
      expect(fotosEnPantalla(), findsNothing);
      expect(texto(abrirFoto), findsOneWidget);
      await atras(t);
      await toque(t, contiene(corto(cid1)).hitTestable().first);
      await esperar(t, texto(abrirFoto));
      expect(fotosEnPantalla(), findsNothing);
      expect(pedidosFoto(p), hasLength(1));
    },
  );

  for (final salida in ['atrás', 'AVI-01', 'cerrar sesión', 'inactividad']) {
    conReloj(
      '$salida suelta la foto y no la conserva en caché, archivos ni almacén',
      (t) async {
        final io = ArchivosObservados();
        await IOOverrides.runWithIOOverrides(() async {
          final p = Prueba(t, 'agente', inactividad: 35);
          p.ubicacion.leera(null);
          instalar(p);
          instalarFotos(p);
          await abrir(p);
          await esperar(t, texto(abrirFoto));
          final almacenAntes = await p.entorno.almacen.leerTodo();
          final cache = PaintingBinding.instance.imageCache;
          final entradas = cache.currentSize;
          final vivos = cache.liveImageCount;
          final antes = io.rutas.length;
          await toque(t, texto(abrirFoto));
          await esperarFotos(t);
          expect(await p.entorno.almacen.leerTodo(), almacenAntes);
          if (salida == 'AVI-01') {
            await toque(t, texto(A.avisar));
            await esperar(t, texto(A.simulacion));
            expect(fotosEnPantalla(), findsNothing);
            await atras(t);
            await esperar(t, texto(abrirFoto));
          } else if (salida == 'inactividad') {
            await p.avanzar(const Duration(seconds: 40));
            await esperar(t, texto(T.inactividad));
            expect(p.entorno.almacen.datos, isEmpty);
          } else if (salida == 'cerrar sesión') {
            await atras(t);
            await atras(t);
            await toque(t, texto(T.salir));
            await esperar(t, texto(T.ingresar));
            expect(p.entorno.almacen.datos, isEmpty);
          } else {
            await atras(t);
            await toque(t, contiene(corto(cid1)).hitTestable().first);
            await esperar(t, texto(abrirFoto));
          }
          expect(fotosEnPantalla(), findsNothing);
          expect(io.rutas.skip(antes), isEmpty);
          expect(cache.currentSize, lessThanOrEqualTo(entradas));
          expect(cache.liveImageCount, lessThanOrEqualTo(vivos));
          expect(pedidosFoto(p), hasLength(1));
          if (salida == 'atrás' || salida == 'AVI-01') {
            await toque(t, texto(abrirFoto));
            await esperarFotos(t);
            expect(pedidosFoto(p), hasLength(2));
          }
        }, io);
      },
    );
  }
}
