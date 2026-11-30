// CONTRATO-HU-06 v1.2 §9 — R7b (vencida), en el S23. ANTES de correrlo, el DEV recrea `api` con
// un `CAPTURA_RETENCION_S` corto (y `CAPTURA_PURGA_CADA_S` menor), avisando al TESTER, y pasa la
// espera con `--dart-define=ESPERA_VENCIDA_S=<retención + purga + margen>`. DESPUÉS devuelve la
// `api` a su configuración (ver el guion).
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

import '../test/soporte/pantalla.dart';
import 'soporte_hu05.dart';

const int esperaVencidaS = int.fromEnvironment('ESPERA_VENCIDA_S');

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(() {
    verificarDefines();
    expect(esperaVencidaS, greaterThan(0), reason: 'falta --dart-define=ESPERA_VENCIDA_S');
  });

  testWidgets('R7b · el candidato vence: VER-01 "No concluyente — verifique por otros medios" y revisor1 no lo ve', (t) async {
    final camara = await arrancar(t);
    try {
      await entrarComoAgente(t);
      final cid = await dejarCandidato(t, camara);
      final v = corto(cid);
      await tocar(t, R.nueva);
      await salirDeLaSesion(t);

      // Pasa el plazo (la app no corre nada mientras tanto).
      await t.runAsync(() => Future<void>.delayed(const Duration(seconds: esperaVencidaS)));

      // revisor1 no la ve en REV-01.
      await ingresar(t, 'revisor1', clavePruebas);
      await esperar(t, find.text(T.rolRevisor), pasos: pasosRed);
      await tocarVisible(t, find.text(V.pendientes));
      await asentar(t, pasos: 60);
      expect(txc(v), findsNothing, reason: 'la revisión vencida $v sigue en REV-01');
      await salirDeLaSesion(t);

      // agente1 la ve como vencida.
      await entrarComoAgente(t);
      await tocarVisible(t, find.text(V.misVerif));
      await esperar(t, txc(v), pasos: pasosRed);
      // M-22: las aserciones van a la fila de su V-xxxx, no a toda la lista.
      expect(filaDe(v), findsOneWidget, reason: 'VER-01 sin la fila de $v');
      expect(enFila(v, V.vencida), findsWidgets, reason: 'VER-01 sin "${V.vencida}"');
      expect(enFila(v, V.revisada), findsNothing);
      sinPalabraProhibida(t);
      await salirDeLaSesion(t);
    } finally {
      await salirSiHaySesion(t); // M-19: sale aunque el caso falle
    }
  });
}
