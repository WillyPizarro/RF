// CONTRATO-HU-05 v1.3 §9.1 R4 — Motor caído. ANTES de correrlo, el DEV detiene el motor:
//   docker compose -f infra/docker-compose.yml -f infra/docker-compose.fotos.yml --env-file infra/.env stop motor
// y DESPUÉS lo vuelve a arrancar (`start motor`). Ver el guion.
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

import 'soporte_hu05.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  setUpAll(verificarDefines);

  testWidgets('R4 · motor detenido: ROS-08, ERROR_FUENTE y nunca un resultado', (t) async {
    final camara = await arrancar(t);
    await conAgente(t, () async {
      final desde = await horaServidor();
      await irAlVisor(t);
      await capturar(t, camara, Foto.candidato);
      expect(await resultado(t), R.errorVerif);
      for (final x in [R.repetir, 'Volver']) {
        expect(find.text(x), findsWidgets, reason: 'ROS-08: falta "$x"');
      }
      for (final x in [R.posible, R.noConcluyente, R.sinCoincidencia]) {
        expect(find.text(x), findsNothing, reason: 'un error mostró "$x"');
      }
      sinPalabraProhibida(t);
      final ev = await eventosDesde('agente1', desde);
      final errores = ev.where((e) => e['tipo_evento'] == 'ERROR_FUENTE').toList();
      expect(errores, hasLength(1), reason: '$ev');
      expect((errores.single['parametros'] as Map?)?['fuente'], 'motor');
      expect(ev.where((e) => e['tipo_evento'] == 'CONSULTA_ROSTRO'), isEmpty);
    });
  });
}
