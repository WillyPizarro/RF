// CONTRATO-HU-06 v1.2 §9 — R7 (HU-06 en el mismo teléfono) y la parte del almacén seguro de R8
// ampliado, en el S23. El resto de R8 ampliado (ninguna imagen de REV-02 en `cache/` ni en el disco
// de la app) lo hace el guion con `adb shell run-as`, justo después de este archivo.
//
// Precondiciones (guion `pruebas/datos/GUION-HU05-HU06-dispositivo.md`): las de
// `hu05_rostro_test.dart` (fotos en CARPETA_ROSTROS, galería cargada, permiso de cámara,
// `adb reverse`, la CA de NGINX). No hace falta una cola vacía: REV-01 y VER-01 se miran solo en la
// tarjeta y la fila de su "V-xxxx" (M-22).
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

  testWidgets('R7 · agente deja un candidato, revisor1 descarta con motivo, agente1 ve "Revisada" sin el motivo', (t) async {
    const motivoRevisor = 'La referencia no coincide con la captura';
    final camara = await arrancar(t);
    try {

      // 1. agente1 deja un candidato y sale.
      await entrarComoAgente(t);
      final cid = await dejarCandidato(t, camara);
      final v = corto(cid);
      await tocar(t, R.nueva);
      await salirDeLaSesion(t);

      // 2. revisor1: REV-01 con la tarjeta, REV-02 con las dos imágenes.
      final desde = await horaServidor();
      await ingresar(t, 'revisor1', clavePruebas);
      await esperar(t, find.text(T.rolRevisor), pasos: pasosRed);
      await tocarVisible(t, find.text(V.pendientes));
      await tocarVisible(t, txc(v));
      await esperar(t, txc('Revisar $v'), pasos: pasosRed);
      await esperarQue(t, () => imagenesDibujadas().evaluate().length >= 2,
          razon: 'REV-02 sin las dos imágenes', pasos: pasosRed);
      expect(find.text(V.captura), findsWidgets);
      expect(find.text(V.referencia), findsWidgets);
      expect(arbol(t).toLowerCase().contains('score'), isFalse, reason: 'el revisor no ve el score');
      sinPalabraProhibida(t);

      // 3. REV-03: guardar sin opción y sin motivo → "Elija una decisión" y no se envía nada.
      await tocarVisible(t, find.text(V.guardar));
      await asentar(t);
      expect(txc(V.elija), findsWidgets, reason: 'REV-03');
      expect(find.text(V.registrada), findsNothing);
      expect(await eventosDe('revisor1', desde, ['DECISION_REVISION']), isEmpty, reason: 'REV-03 envió una decisión');

      // 4. REV-04: "Descartar" con motivo → "Decisión registrada"; al volver, la tarjeta ya no está.
      await tocarVisible(t, find.text(V.descartar));
      await t.ensureVisible(campo(V.motivoDecision));
      await escribir(t, V.motivoDecision, motivoRevisor);
      await tocarVisible(t, find.text(V.guardar));
      await esperar(t, find.text(V.registrada), pasos: pasosRed);
      final dec = await eventosDe('revisor1', desde, ['DECISION_REVISION']);
      expect(dec, hasLength(1), reason: 'DECISION_REVISION: $dec');
      expect(dec.single['consulta_id'], cid);
      await tocarVisible(t, find.text(V.volverPendientes));
      await asentar(t, pasos: 40);
      expect(txc(v), findsNothing, reason: 'la tarjeta $v sigue en REV-01 después de decidir');
      await salirDeLaSesion(t);

      // 5. agente1: VER-01 "Revisada"; VER-02 "Revisión: coincidencia descartada por el revisor", sin el motivo.
      await entrarComoAgente(t);
      await tocarVisible(t, find.text(V.misVerif));
      await esperar(t, txc(v), pasos: pasosRed);
      // M-22: la aserción va a la fila de su V-xxxx, no a toda la lista.
      expect(filaDe(v), findsOneWidget, reason: 'VER-01 sin la fila de $v');
      expect(enFila(v, V.revisada), findsWidgets, reason: 'VER-01 sin "Revisada"');
      await tocarVisible(t, txc(v));
      await esperar(t, txc(V.resultadoInicial), pasos: pasosRed);
      expect(txc(V.revDescartada), findsWidgets, reason: 'VER-02');
      expect(arbol(t).contains(motivoRevisor), isFalse, reason: 'el agente ve el motivo del revisor');
      expect(arbol(t).contains('revisor1'), isFalse, reason: 'el agente ve el nombre del revisor');
      sinPalabraProhibida(t);
      await salirDeLaSesion(t);
    } finally {
      await salirSiHaySesion(t); // M-19: sale aunque el caso falle
    }
  });

  testWidgets('R8 ampliado (almacén) · después de R7, sin claves nuevas en el almacenamiento seguro', (t) async {
    final ahora = await AlmacenSeguroDispositivo().leerTodo();
    final nuevas = ahora.keys.toSet().difference(almacenAlEmpezar.keys.toSet());
    expect(nuevas, isEmpty, reason: 'claves nuevas en el almacén seguro: $nuevas');
  });
}
