// CONTRATO-HU-05 v1.3 §9.1 R6 — Sin permiso de cámara (E6); v1.7: sin botón ⓘ en ROS-09. ANTES de correrlo, el DEV:
//   adb shell pm revoke pe.prototipo.movilbuscador android.permission.CAMERA
// y DESPUÉS lo devuelve (`pm grant …`). Ver el guion.
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

import '../test/soporte/pantalla.dart';
import 'soporte_hu05.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(verificarDefines);

  testWidgets('R6 · sin permiso: "Continuar a cámara" muestra ROS-09 y nada llega a la API', (t) async {
    await arrancar(t);
    await conAgente(t, () async {
      final desde = await horaServidor();
      await tocar(t, R.verificar);
      await esperarTexto(t, R.paso1);
      await elegirMotivo(t, 'Operativo');
      await tocar(t, R.continuar);
      await esperar(t, find.text(R.sinPermiso), pasos: pasosRed);
      for (final x in [R.sinPermiso2, R.comoDar, R.abrirAjustes, R.volverInicio]) {
        expect(find.text(x), findsWidgets, reason: 'ROS-09: falta "$x"');
      }
      expect(find.text(R.capturar), findsNothing, reason: 'sin permiso no hay visor');
      // v1.7 §6: ROS-09 va sin el botón de ML Kit y sin la tarjeta.
      expect(find.bySemanticsLabel(R.botonMlKit), findsNothing, reason: 'ROS-09 sin botón ⓘ');
      expect(find.text(R.avisoTitulo), findsNothing, reason: 'ROS-09 sin tarjeta');
      sinPalabraProhibida(t);
      await tocar(t, R.volverInicio);
      await esperar(t, find.text(R.verificar), pasos: pasosRed);
      final ev = await eventosDesde('agente1', desde);
      expect(ev, isEmpty, reason: 'R6: se registró algo (PA #29: no se registra): $ev');
    });
  });
}
