// CONTRATO-HU-09 v1.4 §3 A7 (§5: integration_test), en el S23: GPS (ubicación del sistema) apagado.
//
// ANTES de correrlo, el DEV deja el permiso CONCEDIDO y la ubicación APAGADA:
//   adb shell pm grant pe.prototipo.movilbuscador android.permission.ACCESS_FINE_LOCATION
//   adb shell pm grant pe.prototipo.movilbuscador android.permission.ACCESS_COARSE_LOCATION
//   adb shell cmd location set-location-enabled false
// DESPUÉS la vuelve a encender (set-location-enabled true).
import 'package:flutter_test/flutter_test.dart';
import 'package:geolocator/geolocator.dart';
import 'package:integration_test/integration_test.dart';

import 'soporte_hu09.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(verificarDefines);

  testWidgets('A7 · GPS apagado: "Ubicación no disponible." enseguida, nunca una ubicación anterior; '
      'se registra con ubicacion_disponible false', (t) async {
    await precondicionPermiso(LocationPermission.whileInUse, 'permiso concedido (pm grant)');
    await precondicionServicio(false, 'ubicación del sistema apagada (set-location-enabled false)');
    await arrancarHu09(t);
    await conAgente(t, () async {
      await consultarPlacaConRequisitoria(t);
      final desde = await horaServidor();

      final pulsado = await abrirAvi01(t);
      final tardo = await esperarUbicacion(t, pulsado);
      final p = plano(t);
      expect(p.contains(A.noDisponible), isTrue, reason: 'A7: falta "Ubicación no disponible."');
      expect(p.contains(A.sinPermiso), isFalse, reason: 'A7: el permiso está concedido');
      expect(pareceCoordenada.hasMatch(p), isFalse, reason: 'A7: hay una coordenada (anterior o inventada)');
      expect(tardo, lessThanOrEqualTo(maximoLectura + margenLectura), reason: 'A7: tardó $tardo');
      horasRecientes(t, pulsado);

      await registrarYVolver(t);
      final par = await unAviso(desde);
      expect(par, {'ubicacion_disponible': false, 'tipo': 'placa'});
    });
  });
}
