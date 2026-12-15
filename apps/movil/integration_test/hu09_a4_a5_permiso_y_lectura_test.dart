// CONTRATO-HU-09 v1.4 §3 A4 y A5 (§5: integration_test con el GPS real), en el S23, AFUERA con fix.
//
// ANTES de correrlo, el DEV deja el permiso SIN PEDIR (para que AVI-00 aparezca):
//   adb shell pm revoke pe.prototipo.movilbuscador android.permission.ACCESS_FINE_LOCATION
//   adb shell pm revoke pe.prototipo.movilbuscador android.permission.ACCESS_COARSE_LOCATION
//   adb shell pm clear-permission-flags pe.prototipo.movilbuscador android.permission.ACCESS_FINE_LOCATION user-set user-fixed
//   adb shell pm clear-permission-flags pe.prototipo.movilbuscador android.permission.ACCESS_COARSE_LOCATION user-set user-fixed
//   adb shell cmd location set-location-enabled true
// Durante la prueba, cuando Android muestre AVI-00, la persona toca "Mientras la app está en uso"
// (con "Precisa" activada) y deja el teléfono a cielo abierto. Ver el guion del 14-dic.
import 'package:flutter_test/flutter_test.dart';
import 'package:geolocator/geolocator.dart';
import 'package:integration_test/integration_test.dart';

import '../test/soporte/pantalla.dart';
import 'soporte_hu09.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(verificarDefines);

  testWidgets('A4 + A5 · permiso solo al pulsar; una lectura nueva con 5 decimales, ± N m y la hora del momento',
      (t) async {
    await precondicionPermiso(LocationPermission.denied, 'permiso de ubicación sin pedir (pm revoke + clear-permission-flags)');
    await precondicionServicio(true, 'ubicación del sistema encendida');
    await arrancarHu09(t);
    await conAgente(t, () async {
      // A4: ni al abrir la app, ni en el inicio, ni en PLA-05.
      await consultarPlacaConRequisitoria(t);
      await precondicionPermiso(LocationPermission.denied, 'A4: nadie pidió el permiso antes de pulsar');
      final desde = await horaServidor();

      // A4: al pulsar aparece AVI-00 (la persona lo acepta). A5: "Obteniendo ubicación…" con
      // "Registrar aviso simulado" desactivado mientras lee.
      final pulsado = await abrirAvi01(t); // AVI-01 visible: AVI-00 ya contestado
      final permiso = await Geolocator.checkPermission();
      expect(permiso, anyOf(LocationPermission.whileInUse, LocationPermission.always),
          reason: 'A4: después de AVI-00 el permiso debía quedar concedido (la persona tocó "Mientras la app está en uso")');
      if (plano(t).contains(A.obteniendo)) {
        deshabilitado(t, A.registrar);
      }
      final tardo = await esperarUbicacion(t, pulsado);

      // A5: una lectura dentro de 10 s; coordenadas con 5 decimales, "± N m" y horas de ahora.
      final p = plano(t);
      expect(coordenada5.hasMatch(p), isTrue,
          reason: 'A5 a cielo abierto: se esperaba una lectura con 5 decimales; si fue "Ubicación no disponible.", '
              'anotarlo en el guion como "sin fix" y repetir afuera');
      expect(precision.hasMatch(p), isTrue, reason: 'A5: falta "± N m"');
      expect(tardo, lessThanOrEqualTo(maximoLectura + margenLectura), reason: 'A5: la lectura tardó $tardo');
      horasRecientes(t, pulsado);
      expect(p.contains(A.noFotos), isTrue, reason: 'A8: falta "No incluye fotos."');
      sinPalabraProhibida(t);

      // Se registra (A10) y vuelve al resultado con el botón desactivado (A3). §2: el evento dice
      // ubicacion_disponible true y tipo placa, sin coordenadas.
      await registrarYVolver(t);
      final par = await unAviso(desde);
      expect(par, {'ubicacion_disponible': true, 'tipo': 'placa'});
    });
  });
}
