// CONTRATO-HU-13 §4–5 y wireframe PLA-01 · guion.
import 'dart:async';

import 'package:clock/clock.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:movil_buscador/bordes/bordes.dart';

import 'soporte/dobles.dart';
import 'soporte/pantalla.dart';
import 'soporte/servidor_falso.dart';

void main() {
  late Entorno e;
  Finder placa() => campo(T.placa);

  setUp(() => e = Entorno());

  Future<void> abrir(
    WidgetTester t, {
    Map<String, String> formato = formatoPorDefecto,
    int inactividad = 600,
  }) async {
    e.servidor.sesionValida(
      'agente',
      formato: formato,
      inactividadS: inactividad,
    );
    prepararPlataforma(t);
    await montar(t, e);
    await ingresar(t, 'agente1', 'clave');
    await esperarTexto(t, T.rolAgente);
    await tocar(t, T.consultarPlaca);
    await esperar(t, placa());
    await asentar(t);
  }

  Future<void> teclado(
    WidgetTester t,
    String texto,
    int cursor, [
    TextRange? composicion,
  ]) async {
    t.testTextInput.updateEditingValue(
      TextEditingValue(
        text: texto,
        selection: TextSelection.collapsed(offset: cursor),
        composing: composicion ?? TextRange.empty,
      ),
    );
    await t.pump();
  }

  void campoEn(WidgetTester t, String texto, int cursor) {
    final campoVisible = editable(t, T.placa);
    expect(campoVisible.controller.text, texto);
    expect(
      campoVisible.controller.selection,
      TextSelection.collapsed(offset: cursor),
    );
    expect(campoVisible.focusNode.hasFocus, isTrue);
  }

  Future<void> soloUnPost(WidgetTester t, String esperada) async {
    await esperarQue(t, () => e.servidor.postsPlaca.isNotEmpty);
    expect(e.servidor.postsPlaca.single.cuerpoMapa['placa'], esperada);
  }

  for (final letras in ['ABC123', 'abc123']) {
    testWidgets('inserta el guion al completar $letras letra por letra', (
      t,
    ) async {
      await abrir(t);
      await t.showKeyboard(placa());
      for (var longitud = 1; longitud < letras.length; longitud++) {
        final parcial = letras.substring(0, longitud);
        await teclado(t, parcial, longitud);
        campoEn(t, parcial.toUpperCase(), longitud);
      }
      await teclado(t, letras, letras.length);
      campoEn(t, 'ABC-123', 7);
      expect(e.servidor.postsPlaca, isEmpty);
    });
  }

  for (final pegado in ['ABC123', 'abc123', 'ABC-123']) {
    testWidgets(
      'edición única de pegado $pegado termina en ABC-123 y un guion',
      (t) async {
        await abrir(t);
        await t.showKeyboard(placa());
        await teclado(t, pegado, pegado.length);
        campoEn(t, 'ABC-123', 7);
        expect(e.servidor.postsPlaca, isEmpty);
      },
    );
  }

  for (final entrada in ['ABC12', 'ABCDEF', 'ABC1234']) {
    testWidgets('$entrada se conserva y muestra PLA-03 sin POST', (t) async {
      await abrir(t);
      await escribir(t, T.placa, entrada);
      expect(valor(t, T.placa), entrada);
      await elegirMotivo(t, 'Control vehicular');
      await tocar(t, T.consultar);
      await esperarTexto(t, '${T.formato}${formatoPorDefecto['descripcion']}');
      expect(e.servidor.postsPlaca, isEmpty);
    });
  }

  testWidgets('corregir en medio conserva el punto del cursor al insertar', (
    t,
  ) async {
    await abrir(t);
    await t.showKeyboard(placa());
    await teclado(t, 'ABC23', 3);
    campoEn(t, 'ABC23', 3);
    await teclado(t, 'ABC123', 4);
    campoEn(t, 'ABC-123', 5);
    await teclado(t, 'ABC-923', 5);
    campoEn(t, 'ABC-923', 5);
  });

  testWidgets(
    'borrar el guion lo mantiene borrado hasta Consultar y envía ABC-123',
    (t) async {
      await abrir(t);
      final solicitud = Completer<Resp>();
      e.servidor.rutas['POST /v1/consultas/placa'] = (_) => solicitud.future;
      await elegirMotivo(t, 'Control vehicular');
      await t.showKeyboard(placa());
      await teclado(t, 'ABC-123', 4);
      await teclado(t, 'ABC123', 3);
      campoEn(t, 'ABC123', 3);
      await teclado(t, 'AB123', 2);
      campoEn(t, 'AB123', 2);
      // Se vuelve a escribir la placa y se borra solamente el guion antes de consultar.
      await teclado(t, 'ABC-123', 4);
      await teclado(t, 'ABC123', 3);
      await asentar(t);
      campoEn(t, 'ABC123', 3);
      await tocar(t, T.consultar);
      try {
        await soloUnPost(t, 'ABC-123');
        await esperar(t, find.textContaining(T.consultando));
        expect(arbol(t), contains('ABC-123'));
      } finally {
        solicitud.complete(resultadoPlaca('ABC-123', 'con_requisitoria'));
        await asentar(t);
      }
      await esperarTexto(t, T.tiene);
      expect(arbol(t), contains('ABC-123'));
    },
  );

  testWidgets(
    'una posición única alternativa sale del catálogo y llega al POST',
    (t) async {
      await abrir(
        t,
        formato: {'regex': r'^[A-Z]{2}-[0-9]{4}$', 'descripcion': 'AB-1234'},
      );
      e.servidor.rutas['POST /v1/consultas/placa'] = (_) =>
          resultadoPlaca('AB-1234', 'con_requisitoria');
      await escribir(t, T.placa, 'AB1234');
      expect(valor(t, T.placa), 'AB-1234');
      await elegirMotivo(t, 'Control vehicular');
      await tocar(t, T.consultar);
      await soloUnPost(t, 'AB-1234');
    },
  );

  testWidgets(
    'formato ambiguo acepta dos posiciones y espera un guion manual',
    (t) async {
      await abrir(
        t,
        formato: {
          'regex': r'^(AB-1234|AB1-234)$',
          'descripcion': 'AB-1234 o AB1-234',
        },
      );
      e.servidor.rutas['POST /v1/consultas/placa'] = (r) =>
          resultadoPlaca(r.cuerpoMapa['placa'] as String, 'con_requisitoria');
      await escribir(t, T.placa, 'AB1234');
      expect(valor(t, T.placa), 'AB1234');
      await elegirMotivo(t, 'Control vehicular');
      await tocar(t, T.consultar);
      await esperarTexto(t, '${T.formato}AB-1234 o AB1-234');
      expect(e.servidor.postsPlaca, isEmpty);
      await escribir(t, T.placa, 'AB1-234');
      await tocar(t, T.consultar);
      await soloUnPost(t, 'AB1-234');
    },
  );

  testWidgets(
    'regex ininterpretable conserva el valor y deja validar a la API',
    (t) async {
      await abrir(
        t,
        formato: {'regex': '[', 'descripcion': 'Formato de prueba'},
      );
      e.servidor.rutas['POST /v1/consultas/placa'] = (_) => errorApi(
        422,
        'PLACA_FORMATO_INVALIDO',
        '${T.formato}Formato resuelto en la API',
      );
      await escribir(t, T.placa, 'ABC123');
      expect(valor(t, T.placa), 'ABC123');
      await elegirMotivo(t, 'Control vehicular');
      await tocar(t, T.consultar);
      await soloUnPost(t, 'ABC123');
      await esperarTexto(t, '${T.formato}Formato resuelto en la API');
    },
  );

  testWidgets(
    'adenda 3: las minúsculas en composición se ven en mayúsculas de inmediato',
    (t) async {
      await abrir(t);
      await t.showKeyboard(placa());
      await teclado(t, 'abc', 3, const TextRange(start: 0, end: 3));
      campoEn(t, 'ABC', 3);
    },
  );

  testWidgets(
    'adenda 3: al completar durante composición se inserta el guion de inmediato',
    (t) async {
      await abrir(t);
      await t.showKeyboard(placa());
      await teclado(t, 'ABC12', 5, const TextRange(start: 3, end: 5));
      await teclado(t, 'ABC123', 6, const TextRange(start: 3, end: 6));
      campoEn(t, 'ABC-123', 7);
      final vigente = editable(t, T.placa).controller.value;
      await teclado(t, vigente.text, vigente.selection.extentOffset);
      campoEn(t, 'ABC-123', 7);
    },
  );

  testWidgets(
    'adenda 3: borrar durante composición y terminarla mantiene el guion borrado',
    (t) async {
      await abrir(t);
      await t.showKeyboard(placa());
      await teclado(t, 'ABC-123', 4, const TextRange(start: 0, end: 4));
      await teclado(t, 'ABC123', 3, const TextRange(start: 0, end: 3));
      campoEn(t, 'ABC123', 3);
      await teclado(t, 'ABC123', 3);
      campoEn(t, 'ABC123', 3);
    },
  );

  testWidgets(
    'adenda 3: pegar ABC123 sobre XYZ-987 reemplaza y completa el guion',
    (t) async {
      await abrir(t);
      await t.showKeyboard(placa());
      await teclado(t, 'XYZ-987', 7);
      t.testTextInput.updateEditingValue(
        const TextEditingValue(
          text: 'XYZ-987',
          selection: TextSelection(baseOffset: 0, extentOffset: 7),
        ),
      );
      await t.pump();
      await teclado(t, 'ABC123', 6);
      campoEn(t, 'ABC-123', 7);
    },
  );

  testWidgets(
    'escribir placa prolonga actividad local y la comunica al servidor',
    (t) async {
      final reloj = t.binding.clock;
      final inicio = reloj.now();
      final fecha = DateTime(2026, 12, 16, 11, 4, 50);
      await withClock(
        Clock(() => fecha.add(reloj.now().difference(inicio))),
        () async {
          int renovacionesActivas() => e.servidor
              .a('POST /v1/auth/refresh')
              .where(
                (r) => !r.cabeceras.entries.any(
                  (p) =>
                      p.key.toLowerCase() == 'x-consulta-automatica' &&
                      p.value == '1',
                ),
              )
              .length;
          try {
            await abrir(t, inactividad: 90);
            await t.showKeyboard(placa());
            await teclado(t, 'ABC12', 5);
            await t.pump(const Duration(seconds: 65));
            final antes = renovacionesActivas();
            await teclado(t, 'ABC123', 6);
            await asentar(t);
            expect(renovacionesActivas(), greaterThan(antes));
            await t.pump(const Duration(seconds: 28));
            await asentar(t);
            expect(find.text(T.inactividad), findsNothing);
            expect(placa(), findsOneWidget);
          } finally {
            await desmontar(t);
          }
        },
      );
    },
  );

  testWidgets('cámara mantiene el flujo y la placa confirmada de HU-04', (
    t,
  ) async {
    e.lector.permisos.add(PermisoCamara.concedido);
    e.lector.leeraSiempre('ABC-123');
    await abrir(t);
    await tocarEtiqueta(t, T.camara);
    await esperarTexto(t, T.encuadre);
    await tocar(t, T.capturar);
    await esperar(t, campo(T.placaLeida));
    expect(valor(t, T.placaLeida), 'ABC-123');
    expect(e.lector.llamadasCaptura, 1);
    await tocar(t, T.usar);
    await esperar(t, placa());
    expect(valor(t, T.placa), 'ABC-123');
    expect(e.servidor.postsPlaca, isEmpty);
  });
}
