// CONTRATO-HU-09 v1.4 §3 A6 (§5: integration_test), en el S23: sin permiso de ubicación.
//
// ANTES de correrlo, el DEV deja el permiso DENEGADO sin que el sistema vuelva a preguntar:
//   adb shell pm revoke pe.prototipo.movilbuscador android.permission.ACCESS_FINE_LOCATION
//   adb shell pm revoke pe.prototipo.movilbuscador android.permission.ACCESS_COARSE_LOCATION
//   adb shell pm set-permission-flags pe.prototipo.movilbuscador android.permission.ACCESS_FINE_LOCATION user-set user-fixed
//   adb shell pm set-permission-flags pe.prototipo.movilbuscador android.permission.ACCESS_COARSE_LOCATION user-set user-fixed
//   adb shell cmd location set-location-enabled true
// DESPUÉS los devuelve (clear-permission-flags; el guion dice en qué orden siguen los archivos).
// La variante "la persona toca No permitir en AVI-00" va en la sesión, a mano (guion).
import 'package:flutter_test/flutter_test.dart';
import 'package:geolocator/geolocator.dart';
import 'package:integration_test/integration_test.dart';

import 'soporte_hu09.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(verificarDefines);

  testWidgets('A6 · sin permiso: "Ubicación no disponible: la app no tiene permiso de ubicación."; no vuelve a pedirlo; '
      'se registra con ubicacion_disponible false', (t) async {
    await precondicionPermiso(LocationPermission.deniedForever, 'permiso denegado y fijado (pm revoke + user-fixed)');
    await precondicionServicio(true, 'ubicación del sistema encendida');
    await arrancarHu09(t);
    await conAgente(t, () async {
      await consultarPlacaConRequisitoria(t);
      final desde = await horaServidor();

      final pulsado = await abrirAvi01(t);
      await esperarUbicacion(t, pulsado);
      expect(plano(t).contains(A.sinPermiso), isTrue, reason: 'A6: falta el texto de sin permiso');
      expect(pareceCoordenada.hasMatch(plano(t)), isFalse, reason: 'A6: hay una coordenada en pantalla');
      horasRecientes(t, pulsado);

      // A9: Cancelar no registra. A6: en la misma consulta no vuelve a pedirlo.
      await cancelar(t);
      final otra = await abrirAvi01(t);
      await esperarUbicacion(t, otra);
      expect(plano(t).contains(A.sinPermiso), isTrue, reason: 'A6: la segunda apertura cambió de texto');
      await precondicionPermiso(LocationPermission.deniedForever, 'A6: nadie volvió a pedir el permiso');
      await ningunAviso(desde);

      await registrarYVolver(t);
      final par = await unAviso(desde);
      expect(par, {'ubicacion_disponible': false, 'tipo': 'placa'});
    });
  });
}
