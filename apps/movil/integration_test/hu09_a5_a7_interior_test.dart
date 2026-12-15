// CONTRATO-HU-09 v1.4 §3 A5 y A7 (§5: integration_test), en el S23, ADENTRO (con o sin fix en 10 s).
//
// ANTES de correrlo, el DEV deja el permiso CONCEDIDO y la ubicación ENCENDIDA:
//   adb shell pm grant pe.prototipo.movilbuscador android.permission.ACCESS_FINE_LOCATION
//   adb shell pm grant pe.prototipo.movilbuscador android.permission.ACCESS_COARSE_LOCATION
//   adb shell cmd location set-location-enabled true
// La persona deja el teléfono lejos de ventanas. El resultado depende del lugar: las dos salidas
// son válidas, pero cada una con su regla. La que salió se anota en el guion.
//
// Dos aperturas seguidas en la misma consulta (A5: cada apertura hace una lectura nueva; A7: nunca
// la ubicación anterior).
import 'package:flutter_test/flutter_test.dart';
import 'package:geolocator/geolocator.dart';
import 'package:integration_test/integration_test.dart';

import 'soporte_hu09.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(verificarDefines);

  testWidgets('A5/A7 · adentro: lectura del momento o "Ubicación no disponible." dentro de 10 s; nunca una vieja',
      (t) async {
    await precondicionPermiso(LocationPermission.whileInUse, 'permiso concedido (pm grant)');
    await precondicionServicio(true, 'ubicación del sistema encendida');
    await arrancarHu09(t);
    await conAgente(t, () async {
      await consultarPlacaConRequisitoria(t);
      final desde = await horaServidor();

      for (var vez = 1; vez <= 2; vez++) {
        final pulsado = await abrirAvi01(t);
        final tardo = await esperarUbicacion(t, pulsado);
        final p = plano(t);
        final conLectura = coordenada5.hasMatch(p);
        debugPrintSalida('apertura $vez: ${conLectura ? 'con lectura' : 'sin fix'} en ${tardo.inMilliseconds} ms');
        expect(tardo, lessThanOrEqualTo(maximoLectura + margenLectura), reason: 'apertura $vez: tardó $tardo');
        if (conLectura) {
          expect(precision.hasMatch(p), isTrue, reason: 'A5: falta "± N m"');
        } else {
          expect(p.contains(A.noDisponible), isTrue, reason: 'A7: sin lectura debe decir "Ubicación no disponible."');
          expect(pareceCoordenada.hasMatch(p), isFalse, reason: 'A7: hay una coordenada sin lectura');
        }
        horasRecientes(t, pulsado);
        await cancelar(t); // A9: no registra
      }
      await ningunAviso(desde);
    });
  });
}

/// Sale en la consola de `flutter test` (para anotar en el guion si hubo fix). Sin datos de ubicación.
void debugPrintSalida(String s) {
  // ignore: avoid_print
  print('[HU-09 interior] $s');
}
