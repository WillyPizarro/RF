// CONTRATO-HU-05 v1.3 §9.1 — R1, R2, R3, R5 (v1.7: explicación de ML Kit a pedido) y la parte del
// almacén seguro de R8, en el S23.
// R4 (motor detenido) y R6 (permiso retirado) van en archivos aparte porque el DEV prepara el
// compose o el teléfono antes. R7 (HU-06) espera el contrato de HU-06. El resto de R8 (los
// archivos .jpg y `cache/`) lo hace el guion con `adb shell run-as`.
//
// Precondiciones (las hace el DEV con el guion `pruebas/datos/GUION-HU05-HU06-dispositivo.md`):
// las fotos de `Foto` en CARPETA_ROSTROS; las personas de la galería cargadas en el simulador;
// el permiso de cámara dado (`pm grant`); `adb reverse tcp:8443 tcp:8443`; la CA de NGINX.
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:movil_buscador/bordes/dispositivo.dart';

import '../test/soporte/pantalla.dart';
import 'soporte_hu05.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  late Map<String, String> almacenAlEmpezar;

  setUpAll(() async {
    verificarDefines();
    almacenAlEmpezar = await AlmacenSeguroDispositivo().leerTodo();
  });

  testWidgets('R1 · rechazos en el dispositivo: ROS-03 y nada en la API', (t) async {
    final camara = await arrancar(t);
    await conAgente(t, () async {
      final desde = await horaServidor();
      await irAlVisor(t);
      const casos = {
        Foto.sinRostro: [R.sinRostro],
        Foto.dosRostros: [R.varios, R.variosNota],
        Foto.inclinado: [R.frente],
        Foto.ojosCerrados: [R.ojos],
        Foto.pequeno: [R.acerquese],
      };
      for (final MapEntry(key: foto, value: textos) in casos.entries) {
        await capturar(t, camara, foto);
        expect(await resultado(t), R.noEnviada, reason: foto);
        for (final x in textos) {
          expect(find.text(x), findsWidgets, reason: '$foto: falta "$x"');
        }
        expect(find.text(R.repetir), findsWidgets);
        sinPalabraProhibida(t);
        await tocar(t, R.repetir); // vuelve a ROS-02 con el mismo motivo
        await esperar(t, find.text(R.capturar), pasos: pasosRed);
        expect(find.text(R.paso2), findsWidgets);
      }
      final ev = await eventosDesde('agente1', desde);
      expect(ev, isEmpty, reason: 'R1: la API registró algo: $ev');
    });
  });

  testWidgets('R2 · tres resultados con el recorte y el motor reales', (t) async {
    final camara = await arrancar(t);
    await conAgente(t, () async {
      final desde = await horaServidor();
      await irAlVisor(t);

      await capturar(t, camara, Foto.candidato);
      expect(await resultado(t), R.posible);
      for (final x in [R.noEsIdent, R.pendiente, R.nueva]) {
        expect(find.text(x), findsWidgets, reason: 'ROS-05: falta "$x"');
      }
      expect(find.textContaining('Motivo:'), findsWidgets);
      expect(find.textContaining('Consultado:'), findsWidgets);
      expect(arbol(t).toLowerCase().contains('score'), isFalse, reason: 'ROS-05 muestra el score');
      expect(find.text('Revisar ahora'), findsNothing);
      sinPalabraProhibida(t);
      await tocar(t, R.nueva);

      final hayNoConcluyente = File('$carpetaRostros/${Foto.noConcluyente}').existsSync();
      if (hayNoConcluyente) {
        await irAlVisor(t);
        await capturar(t, camara, Foto.noConcluyente);
        expect(await resultado(t), R.noConcluyente);
        sinPalabraProhibida(t);
        await tocar(t, R.nueva);
      }

      await irAlVisor(t);
      await capturar(t, camara, Foto.sinCoincidencia);
      expect(await resultado(t), R.sinCoincidencia);
      expect(find.text(R.soloLista), findsWidgets);
      expect(hayVistoBueno(t), isFalse, reason: 'ROS-07 sin ✓');
      expect(arbol(t).toLowerCase().contains('requisitoria'), isFalse);
      sinPalabraProhibida(t);

      final ev = await eventosDesde('agente1', desde);
      final resultados = ev.where((e) => e['tipo_evento'] == 'CONSULTA_ROSTRO').map((e) => e['resultado']).toList();
      expect(resultados.toSet(), {
        'candidato', 'sin_coincidencia', if (hayNoConcluyente) 'no_concluyente',
      }, reason: 'eventos CONSULTA_ROSTRO: $ev');
      expect(ev.every((e) => e['score'] == null), isTrue, reason: 'HU-07 v6: score null en la API');
    });
  });

  testWidgets('R3 · rechazo del servidor: ROS-03 "Imagen borrosa"', (t) async {
    final camara = await arrancar(t);
    await conAgente(t, () async {
      final desde = await horaServidor();
      await irAlVisor(t);
      await capturar(t, camara, Foto.borrosa);
      expect(await resultado(t), R.noEnviada);
      expect(find.text(R.borrosa), findsWidgets);
      final ev = await eventosDesde('agente1', desde);
      expect(ev.map((e) => e['tipo_evento']).toList(), ['CAPTURA_RECHAZADA'], reason: '$ev');
      expect((ev.single['parametros'] as Map?)?['rechazo'], 'borrosa');
    });
  });

  // v1.7 §6 y §9.1 R5: explicación de ML Kit a pedido (como OCR-01 en CONTRATO-HU-04 v9).
  void sinTarjeta(String cuando) {
    expect(find.text(R.avisoTitulo), findsNothing, reason: 'tarjeta $cuando');
    expect(find.text(R.avisoTexto), findsNothing, reason: 'texto de ML Kit $cuando');
  }

  Future<void> abrirTarjeta(WidgetTester t) async {
    await tocarEtiqueta(t, R.botonMlKit);
    await esperarTexto(t, R.avisoTitulo);
    await asentar(t);
    expect(find.text(R.avisoTexto), findsOneWidget);
    expect(find.text(R.entendido), findsOneWidget);
  }

  /// Sigue en ROS-02 con el visor y el mismo motivo ("2 de 2").
  void enRos02(WidgetTester t, String cuando) {
    expect(find.text(R.paso2), findsWidgets, reason: 'sigue en ROS-02 $cuando');
    expect(find.text(R.guia), findsWidgets, reason: 'visor $cuando');
    habilitado(t, R.capturar);
  }

  testWidgets('R5 · explicación a pedido: sin tarjeta al abrir, Capturar funciona sin ella, el ⓘ la abre y Entendido/atrás la cierran sin salir',
      (t) async {
    final camara = await arrancar(t);
    await conAgente(t, () async {
      final desde = await horaServidor();
      await irAlVisor(t);
      await asentar(t);

      // Al abrir ROS-02: ninguna tarjeta ni texto fijo sobre ML Kit; "Capturar" activo.
      sinTarjeta('al abrir ROS-02');
      expect(find.textContaining('ML Kit'), findsNothing, reason: 'sin texto fijo sobre ML Kit');
      expect(find.bySemanticsLabel(R.botonMlKit), findsOneWidget, reason: 'botón ⓘ');
      final b = t.getRect(find.bySemanticsLabel(R.botonMlKit).first);
      final c = t.getRect(find.text(R.capturar).first);
      expect(b.right, lessThanOrEqualTo(c.left + 1), reason: 'el ⓘ a la izquierda de "Capturar"');
      expect(b.top < c.bottom && c.top < b.bottom, isTrue, reason: 'en la misma fila');
      enRos02(t, 'al abrir');

      // "Capturar" funciona sin abrir la tarjeta (foto sin rostro: ROS-03 en el teléfono, nada a la API).
      await capturar(t, camara, Foto.sinRostro);
      expect(await resultado(t), R.noEnviada);
      await tocar(t, R.repetir);
      await esperar(t, find.text(R.capturar), pasos: pasosRed);
      await asentar(t);
      sinTarjeta('al volver a ROS-02 con "Repetir captura"');

      // El ⓘ la abre; con la tarjeta a la vista "Capturar" no responde.
      await abrirTarjeta(t);
      camara.siguiente = Foto.sinRostro;
      await t.tap(find.text(R.capturar).first, warnIfMissed: false);
      await dormir(t, const Duration(seconds: 3));
      expect(find.text(R.noEnviada), findsNothing, reason: '"Capturar" respondió con la tarjeta abierta');
      expect(find.text(R.avisoTitulo), findsOneWidget);

      // "Entendido" la cierra y sigue en ROS-02.
      await tocar(t, R.entendido);
      await esperarQue(t, () => find.text(R.avisoTitulo).evaluate().isEmpty);
      sinTarjeta('después de "Entendido"');
      enRos02(t, 'después de "Entendido"');

      // Se abre otra vez a pedido; "atrás" la cierra sin salir de ROS-02.
      await abrirTarjeta(t);
      await atras(t);
      await esperarQue(t, () => find.text(R.avisoTitulo).evaluate().isEmpty);
      sinTarjeta('después de "atrás"');
      enRos02(t, 'después de "atrás"');

      // Salir a HOME-01 y volver a ROS-02: nunca sola.
      await atras(t);
      await atras(t);
      await esperar(t, find.text(R.verificar), pasos: pasosRed);
      await irAlVisor(t);
      await asentar(t);
      sinTarjeta('al volver a ROS-02 en la misma sesión');

      // Otra sesión: tampoco aparece sola.
      await atras(t);
      await atras(t);
      await esperar(t, find.text(T.salir), pasos: pasosRed);
      await tocar(t, T.salir);
      await entrarComoAgente(t);
      await irAlVisor(t);
      await asentar(t);
      sinTarjeta('en una sesión nueva');
      await abrirTarjeta(t);
      await tocar(t, R.entendido);
      await esperarQue(t, () => find.text(R.avisoTitulo).evaluate().isEmpty);

      // Nada en la API ni en la bitácora por la explicación (la foto sin rostro tampoco envía nada).
      final ev = await eventosDesde('agente1', desde);
      expect(ev, isEmpty, reason: 'R5: eventos de rostro por la explicación o por la foto sin rostro: $ev');
      // El almacén lo cubre R8 (almacén).
    });
  });

  testWidgets('R8 (almacén) · sin claves nuevas en el almacenamiento seguro tras salir', (t) async {
    await arrancar(t);
    await conAgente(t, () async {
      await esperar(t, find.text(T.salir), pasos: pasosRed);
      await tocar(t, T.salir);
      await esperarTexto(t, T.ingresar);
      final ahora = await AlmacenSeguroDispositivo().leerTodo();
      final nuevas = ahora.keys.toSet().difference(almacenAlEmpezar.keys.toSet());
      expect(nuevas, isEmpty, reason: 'claves nuevas en el almacén seguro: $nuevas');
    });
  });
}
