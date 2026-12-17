// HU-12 M-7. App real, cola sintética y la vibración real del aviso (CONTRATO-HU-12 §4 bis).
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:movil_buscador/app.dart';
import 'package:movil_buscador/bordes/bordes.dart';
import 'package:movil_buscador/bordes/dispositivo.dart' show vibrarAviso;

import '../test/soporte/dobles.dart';
import '../test/soporte/pantalla.dart';
import '../test/soporte/servidor_falso.dart';

const periodo = Duration(seconds: 5);
const totalAvisos = 5;
const cola = 'GET /v1/revisiones';

Map<String, Object?> casoSintetico(int orden, DateTime hora) {
  final sufijo = orden.toString().padLeft(12, '0');
  return {
    'revision_id': 'a1200000-0000-4000-8000-$sufijo',
    'consulta_id': 'b1200000-0000-4000-8000-$sufijo',
    'creada_en': hora.toIso8601String(),
    'vence_en': hora.add(const Duration(hours: 1)).toIso8601String(),
    'agente': {'nombre': 'Agente sintético'},
    'motivo': {'codigo': 'operativo', 'texto': null},
    'candidatos': 1,
  };
}

Future<void> mostrar(WidgetTester t, String texto, Duration duracion) async {
  await t.pumpWidget(
    MaterialApp(
      home: Scaffold(body: Center(child: Text(texto))),
    ),
  );
  await t.pump(duracion);
}

Future<void> probarBloque(WidgetTester t) async {
  await mostrar(t, 'Cinco avisos · prepárese', periodo);
  final entorno = Entorno();
  final servidor = entorno.servidor..sesionValida('revisor');
  final pendientes = <Map<String, Object?>>[];
  var primeraConsulta = true;
  var solicitadas = 0;

  // Sin `expect` aquí: con reloj real choca con el `pump` en curso y la app lo ve como falla de red.
  servidor.rutas[cola] = (_) {
    if (primeraConsulta) {
      primeraConsulta = false;
    } else if (pendientes.length < totalAvisos) {
      pendientes.add(casoSintetico(pendientes.length + 1, DateTime.now().toUtc()));
    }
    return Resp(200, {'revisiones': List.of(pendientes)});
  };

  await t.pumpWidget(
    MovilBuscadorApp(
      dependencias: Dependencias(
        urlApi: urlApi,
        clienteHttp: servidor.cliente,
        almacen: entorno.almacen,
        lectorPlaca: entorno.lector,
        intervaloNovedades: periodo,
        vibrar: () async {
          solicitadas++;
          debugPrint(
            '[HU-12] ${DateTime.now().toUtc().toIso8601String()} '
            'solicitud $solicitadas de $totalAvisos',
          );
          await vibrarAviso();
        },
      ),
    ),
  );
  // El teclado simulado permite entrar sin pulsaciones físicas. La vibración queda real.
  t.testTextInput.register();
  try {
    await ingresar(t, personas['revisor']!.usuario, 'clave-sintetica');
  } finally {
    t.testTextInput.unregister();
  }

  await esperarTexto(t, 'Pendientes de revisión (0)');
  expect(solicitadas, 0, reason: 'la carga inicial es silenciosa');
  debugPrint('[HU-12] comienza la observación');

  for (var n = 1; n <= totalAvisos; n++) {
    await esperarTexto(t, 'Pendientes de revisión ($n)');
    final aviso = n == 1 ? 'Nuevo caso pendiente de revisión' : '$n casos nuevos pendientes de revisión';
    await esperarTexto(t, aviso);
    expect(solicitadas, n, reason: 'una vibración pedida por cada caso nuevo');
  }

  expect(
    servidor
        .a(cola)
        .every(
          (l) => l.cabeceras.entries.any(
            (c) => c.key.toLowerCase() == 'x-consulta-automatica' && c.value == '1',
          ),
        ),
    isTrue,
    reason: 'todas las consultas de la cola son automáticas',
  );

  debugPrint('[HU-12] $solicitadas de $totalAvisos solicitudes');
  await mostrar(t, 'Terminó. Anote cuántas vibraciones sintió.', const Duration(seconds: 8));
  servidor.cliente.close();
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('HU-12 · cinco avisos con vibrarAviso', (t) async {
    final semantica = t.ensureSemantics();
    try {
      await probarBloque(t);
    } finally {
      await desmontar(t);
      semantica.dispose();
    }
  });
}
