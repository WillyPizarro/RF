// CONTRATO-HU-13 §2: alta de REFERENCIA_VISTA en BIT-01, filtro y BIT-02.
import 'package:flutter_test/flutter_test.dart';

import 'soporte/dobles.dart';
import 'soporte/pantalla.dart';
import 'soporte/servidor_falso.dart';

void main() {
  testWidgets(
    'BIT-01 y BIT-02 ofrecen la etiqueta de REFERENCIA_VISTA y filtran por su código',
    (t) async {
      const etiqueta = 'Foto de referencia vista por el agente';
      const tipo = 'REFERENCIA_VISTA';
      const ruta = 'GET /v1/bitacora';
      final e = Entorno();
      e.servidor.sesionValida('supervisor');
      e.servidor.rutas[ruta] = (ll) => ll.consulta['tipo'] != tipo
          ? const Resp(200, {'registros': [], 'siguiente_cursor': null})
          : const Resp(200, {
              'registros': [
                {
                  'id': 'f1d20000-0000-4000-8000-000000000001',
                  'ocurrido_en': '2026-12-17T15:04:00Z',
                  'usuario': 'agente1',
                  'rol': 'agente',
                  'tipo_evento': tipo,
                  'motivo': null,
                  'parametros': {'orden': 1},
                  'resultado': null,
                  'score': null,
                  'captura_id': null,
                  'consulta_id': 'f1d20000-0000-4000-8000-000000000002',
                  'codigo_error': null,
                  'es_sintetico': true,
                },
              ],
              'siguiente_cursor': null,
            });
      prepararPlataforma(t);
      await montar(t, e);
      await ingresar(t, 'supervisor1', 'clave');
      await esperarTexto(t, T.rolSupervisor);
      await tocar(t, T.bitacora);
      await esperarTexto(t, T.vacia);

      final filtros = find.textContaining(RegExp(r'^Filtros'));
      if (find.text(T.aplicar).evaluate().isEmpty) {
        await esperar(t, filtros);
        await t.tap(filtros.first);
        await asentar(t);
      }
      await esperarTexto(t, T.aplicar);
      await t.tap(find.text('Tipo').hitTestable().first);
      await asentar(t);
      final opcion = find.text(etiqueta).last;
      await t.ensureVisible(opcion);
      await t.pump();
      await t.tap(opcion);
      await asentar(t);
      final antes = e.servidor.a(ruta).length;
      await t.ensureVisible(find.text(T.aplicar));
      await t.pump();
      await tocar(t, T.aplicar);
      await esperarQue(t, () => e.servidor.a(ruta).length > antes);
      expect(e.servidor.a(ruta).last.consulta['tipo'], tipo);
      await esperarTexto(t, etiqueta);
      expect(find.text(tipo), findsNothing);
      await tocar(t, etiqueta);
      await esperar(t, find.textContaining('Registro #'));
      expect(arbol(t), contains(etiqueta));
      expect(arbol(t), isNot(contains(tipo)));
    },
  );
}
