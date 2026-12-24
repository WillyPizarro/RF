// CONTRATO-HU-12 v1, parte 2. Caja negra por la app, el reloj y MockClient.
import 'dart:async';

import 'package:clock/clock.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:movil_buscador/app.dart';
import 'package:movil_buscador/bordes/bordes.dart';

import 'hu06_test.dart' show H, cargarImagenes, cid1, cid2, corto, detalle, dosLadoALado, enCola, png1x1;
import 'hu09_test.dart' show A, cidP, tocarH;
import 'soporte/dobles.dart';
import 'soporte/dobles_hu09.dart' show AvisoFalso, UbicacionFalsa, mensajePlaca, mensajeRostro;
import 'soporte/pantalla.dart';
import 'soporte/servidor_falso.dart';

const cola = 'GET /v1/revisiones';
const consultas = 'GET /v1/consultas';
const refresh = 'POST /v1/auth/refresh';
const intervalo = Duration(seconds: 15);
const ala02 = 'El estado de sus verificaciones no se está actualizando.';
const ala03 = 'Nuevo caso pendiente de revisión';
const ala04 = 'La lista de pendientes no se está actualizando.';
const cerrarAviso = 'Cerrar aviso';
const rid1 = 'b22ea000-0000-4000-8000-000000000001';
const rid2 = 'b22ea000-0000-4000-8000-000000000002';
const rid3 = 'b22ea000-0000-4000-8000-000000000003';
const cid3 = '0d6f3a2e-0000-4000-8000-00000000e5f6';
const fecha = '2026-12-16T10:00:00Z';
const fecha2 = '2026-12-16T10:01:00Z';
const fecha3 = '2026-12-16T10:02:00Z';
const vence = '2026-12-17T10:00:00Z';

String? cabeceraAutomatica(Llamada l) {
  for (final c in l.cabeceras.entries) {
    if (c.key.toLowerCase() == 'x-consulta-automatica') return c.value;
  }
  return null;
}

bool automatica(Llamada l) => cabeceraAutomatica(l) == '1';

String revisada(String id) => 'Su verificación ${corto(id)} ya fue revisada';
String vencida(String id) => 'Su verificación ${corto(id)} venció sin revisión';
String nuevos(int n) => n == 1 ? ala03 : '$n casos nuevos pendientes de revisión';
String numero(int n) => 'Pendientes de revisión ($n)';

Map<String, Object?> pendiente(String rid, String cid, String creada) =>
    enCola(rid, cid, creada)..['vence_en'] = vence;
final caso1 = pendiente(rid1, cid1, fecha);
final caso2 = pendiente(rid2, cid2, fecha2);
final caso3 = pendiente(rid3, cid3, fecha3);
Resp colaCon(List<Map<String, Object?>> filas) => Resp(200, {'revisiones': filas});

Map<String, Object?> verificacion(String id, String estado, String cuando) => {
  'consulta_id': id,
  'consultado_en': cuando,
  'estado': estado,
  'revision': {
    'estado': switch (estado) {
      'revisada' => 'decidida',
      'vencida' => 'vencida',
      _ => 'pendiente',
    },
    'decision': estado == 'revisada' ? 'descartar' : null,
    'decidida_en': estado == 'revisada' ? fecha3 : null,
  },
};

Resp consultasCon(List<Map<String, Object?>> filas) => Resp(200, {'consultas': filas});
final pendiente1 = verificacion(cid1, 'pendiente_revision', fecha);
final pendiente2 = verificacion(cid2, 'pendiente_revision', fecha2);
final revisada1 = verificacion(cid1, 'revisada', fecha);
final vencida2 = verificacion(cid2, 'vencida', fecha2);
final confirmada1 = Map<String, Object?>.of(revisada1)
  ..['revision'] = {'estado': 'decidida', 'decision': 'confirmar', 'decidida_en': fecha3};

class Prueba {
  Prueba(this.t, this.rol, {int inactividad = 600, int vigencia = 900}) {
    prepararPlataforma(t);
    servidor.sesionValida(rol, inactividadS: inactividad);
    servidor.rutas[cola] = (_) => colaCon([caso1]);
    servidor.rutas[consultas] = (_) => consultasCon([pendiente1]);
    servidor.rutas['POST /v1/auth/login'] = (_) =>
        Resp(200, servidor.darSesion(rol, inactividadS: inactividad)..['expira_en'] = vigencia);
  }

  final WidgetTester t;
  final String rol;
  final entorno = Entorno();
  final ubicacion = UbicacionFalsa();
  int vibraciones = 0;
  ServidorFalso get servidor => entorno.servidor;
  String get ruta => rol == 'revisor' ? cola : consultas;
  List<Llamada> get sondeos => servidor.a(ruta).where(automatica).toList();
  String get inicio => 'Rol: ${rol[0].toUpperCase()}${rol.substring(1)}';

  /// `vibrar` reemplaza al contador de vibraciones (§4 bis).
  Future<void> abrir({
    Duration? periodo = intervalo,
    bool conVibracion = true,
    Future<void> Function()? vibrar,
  }) async {
    await t.pumpWidget(
      MovilBuscadorApp(
        dependencias: Dependencias(
          urlApi: urlApi,
          clienteHttp: servidor.cliente,
          almacen: entorno.almacen,
          lectorPlaca: entorno.lector,
          ubicacion: ubicacion,
          intervaloNovedades: periodo,
          vibrar:
              vibrar ??
              (conVibracion
                  ? () async {
                      vibraciones++;
                    }
                  : null),
        ),
      ),
    );
    await t.pump();
  }

  Future<void> ingresarAlInicio() async {
    await ingresar(t, personas[rol]!.usuario, 'clave');
    await esperarTexto(t, inicio);
    await asentar(t, pasos: 2);
  }

  Future<void> iniciar({int sondeosEsperados = 1}) async {
    await abrir();
    await ingresarAlInicio();
    expect(sondeos, hasLength(sondeosEsperados), reason: 'sondeo inicial autenticado');
    if (sondeosEsperados > 0) {
      expect(sondeos.first.token, servidor.ultimoAcceso);
      expect(sondeos.first.consulta, rol == 'agente' ? {'tipo': 'rostro'} : isEmpty);
    }
  }

  Future<void> avanzar([Duration duracion = intervalo]) async {
    await t.pump(duracion);
    await asentar(t, pasos: 4);
  }

  Future<void> segundoPlano() async {
    for (final estado in [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
      AppLifecycleState.paused,
    ]) {
      t.binding.handleAppLifecycleStateChanged(estado);
    }
    await t.pump();
  }

  Future<void> volver() async {
    for (final estado in [
      AppLifecycleState.hidden,
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ]) {
      t.binding.handleAppLifecycleStateChanged(estado);
    }
    await t.pump();
    await asentar(t, pasos: 4);
  }

  void aviso(String texto, {required int veces}) {
    expect(find.text(texto), findsOneWidget);
    expect(find.bySemanticsLabel(cerrarAviso), findsOneWidget);
    expect(vibraciones, veces);
  }

  Future<void> tocarInformativo(String texto) async {
    await t.tapAt(t.getCenter(find.text(texto)));
    await t.pump();
  }

  void sinAvisos() {
    expect(find.bySemanticsLabel(cerrarAviso), findsNothing);
    expect(find.textContaining(ala02), findsNothing);
    expect(find.textContaining(ala04), findsNothing);
    expect(vibraciones, 0);
  }

  void detalleAgente(Map<String, Object?> fila) {
    servidor.rutas['GET /v1/consultas/${fila['consulta_id']}'] = (_) => Resp(200, fila);
  }

  Future<void> abrirVerificacion1(Map<String, Object?> fila) async {
    detalleAgente(fila);
    await tocar(t, T.misVerif);
    final tarjeta = find.textContaining(corto(cid1)).hitTestable();
    await esperar(t, tarjeta);
    await t.tap(tarjeta.first);
    await esperar(t, find.textContaining(H.resultadoInicial));
  }

  void confirmarPorSondeo() {
    detalleAgente(confirmada1);
    servidor.rutas[consultas] = (_) => consultasCon([confirmada1]);
  }

  AvisoFalso instalarVistaPrevia() => AvisoFalso(
    servidor,
    cid1,
    tipo: 'rostro',
    mensaje: mensajeRostro([('REQ-SINT-1201', 'Persona sintética 12-01')]),
  )..instalar();

  void sinUbicacion() {
    expect(ubicacion.llamadasPermiso, 0);
    expect(ubicacion.llamadasLectura, 0);
  }

  Future<void> abrirRevision() async {
    servidor.rutas['GET /v1/revisiones/$rid1'] = (_) => Resp(
      200,
      detalle(rid1, cid1)
        ..['creada_en'] = fecha
        ..['vence_en'] = vence,
    );
    for (final recurso in ['captura', 'referencia/1']) {
      servidor.rutas['GET /v1/revisiones/$rid1/$recurso'] = (_) => imagen(png1x1, 'image/png');
    }
    await tocar(t, find.text(numero(1)).evaluate().isEmpty ? T.pendientes : numero(1));
    final tarjeta = find.textContaining(corto(cid1)).hitTestable();
    await esperar(t, tarjeta);
    await t.tap(tarjeta.first);
    await esperar(t, find.textContaining('Revisar ${corto(cid1)}'));
    await cargarImagenes(t);
    await asentar(t);
  }
}

void conReloj(String nombre, Future<void> Function(WidgetTester) caso) {
  testWidgets(nombre, (t) async {
    final semantica = t.ensureSemantics();
    final reloj = t.binding.clock;
    final inicio = reloj.now();
    final fechaPrueba = DateTime(2026, 12, 16, 11, 4, 50);
    try {
      await withClock(Clock(() => fechaPrueba.add(reloj.now().difference(inicio))), () async {
        try {
          await caso(t);
        } finally {
          await desmontar(t);
          t.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
        }
      });
    } finally {
      semantica.dispose();
    }
  });
}

void visibleEnteroSobreTeclado(WidgetTester t, Finder control, String nombre) {
  expect(control, findsOneWidget, reason: '$nombre debe seguir montado');
  final rect = t.getRect(control);
  final teclado = t.view.viewInsets.bottom;
  final escala = t.view.devicePixelRatio;
  final areaVisible = Rect.fromLTWH(
    0,
    0,
    t.view.physicalSize.width / escala,
    (t.view.physicalSize.height - teclado) / escala,
  );
  expect(rect.left, greaterThanOrEqualTo(areaVisible.left), reason: nombre);
  expect(rect.right, lessThanOrEqualTo(areaVisible.right), reason: nombre);
  expect(rect.top, greaterThanOrEqualTo(areaVisible.top), reason: nombre);
  expect(
    rect.bottom,
    lessThanOrEqualTo(areaVisible.bottom),
    reason: '$nombre debe quedar sobre el teclado',
  );
  for (final borde in [
    const Alignment(0, -0.98),
    const Alignment(0, 0.98),
    const Alignment(-0.98, 0),
    const Alignment(0.98, 0),
  ]) {
    expect(control.hitTestable(at: borde), findsOneWidget, reason: '$nombre queda recortado en $borde');
  }
}

void main() {
  group('§3 · sondeo automático', () {
    for (final rol in ['revisor', 'agente', 'supervisor']) {
      conReloj('$rol: ingreso y cadencia de 15 s, primera respuesta sin aviso', (t) async {
        final p = Prueba(t, rol);
        p.servidor.rutas[consultas] = (_) => consultasCon([revisada1]);
        final esperadas = rol == 'supervisor' ? 0 : 1;
        await p.iniciar(sondeosEsperados: esperadas);
        p.sinAvisos();
        if (rol == 'revisor') expect(find.text(numero(1)), findsOneWidget);
        await p.avanzar(const Duration(seconds: 14));
        expect(p.sondeos, hasLength(esperadas));
        await p.avanzar(const Duration(seconds: 1));
        expect(p.sondeos, hasLength(2 * esperadas));
        expect(p.servidor.a(rol == 'agente' ? cola : consultas), isEmpty);
        if (rol == 'supervisor') expect(p.servidor.a(cola), isEmpty);
        p.sinAvisos();
      });
    }

    conReloj('intervalo null desactiva incluso el sondeo inicial', (t) async {
      final p = Prueba(t, 'revisor');
      await p.abrir(periodo: null);
      await p.ingresarAlInicio();
      await p.avanzar(const Duration(seconds: 45));
      expect(p.servidor.a(cola), isEmpty);
      expect(find.text(T.pendientes), findsOneWidget);
      p.sinAvisos();
    });

    conReloj('vibrar null mantiene el aviso y admite cero confirmado', (t) async {
      final p = Prueba(t, 'revisor');
      p.servidor.rutas[cola] = (_) => colaCon([]);
      await p.abrir(conVibracion: false);
      await p.ingresarAlInicio();
      expect(find.text(numero(0)), findsOneWidget);
      p.servidor.rutas[cola] = (_) => colaCon([caso1]);
      await p.avanzar();
      p.aviso(ala03, veces: 0);
    });

    for (final (nombre, respuesta) in [
      ('red', red),
      ('HTTP 503', errorApi(503, 'SERVICIO_NO_DISPONIBLE', 'No disponible')),
      ('cuerpo incompatible', const Resp(200, {'revisiones': 'inválido'})),
    ]) {
      conReloj('ALA-04 por $nombre conserva la hora y recupera novedades', (t) async {
        final p = Prueba(t, 'revisor');
        await p.iniciar();
        p.servidor.rutas[cola] = (_) => respuesta;
        await p.avanzar();
        expect(find.text('$ala04 Última actualización: 11:04'), findsOneWidget);
        expect(find.text(T.pendientes), findsOneWidget);
        expect(find.text(numero(0)), findsNothing);
        expect(find.text(numero(1)), findsNothing);
        expect(find.text(H.vacia), findsNothing);
        expect(find.bySemanticsLabel(cerrarAviso), findsNothing);
        expect(p.vibraciones, 0);
        p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2]);
        await p.avanzar();
        expect(find.textContaining(ala04), findsNothing);
        expect(find.text(numero(2)), findsOneWidget);
        p.aviso(ala03, veces: 1);
      });
    }

    conReloj('primer fallo del agente: ALA-02 sin hora ni vibración', (t) async {
      final p = Prueba(t, 'agente');
      p.servidor.rutas[consultas] = (_) => red;
      await p.iniciar();
      expect(find.text(ala02), findsOneWidget);
      expect(find.textContaining('Última actualización:'), findsNothing);
      expect(find.bySemanticsLabel(cerrarAviso), findsNothing);
      expect(p.vibraciones, 0);
    });

    conReloj('corta a los 10 s e ignora resultados tardíos', (t) async {
      final p = Prueba(t, 'revisor');
      final lenta = Completer<Resp>();
      p.servidor.rutas[cola] = (_) => lenta.future;
      await p.iniciar();
      expect(find.text(T.pendientes), findsOneWidget);
      expect(find.text(numero(0)), findsNothing);
      await p.avanzar(const Duration(seconds: 9));
      expect(p.sondeos, hasLength(1));
      expect(find.textContaining(ala04), findsNothing);
      await p.avanzar(const Duration(seconds: 1));
      expect(find.text(ala04), findsOneWidget);
      expect(find.text(H.vacia), findsNothing);
      expect(p.sondeos, hasLength(1));
      p.servidor.rutas[cola] = (_) => colaCon([caso2]);
      lenta.complete(colaCon([]));
      await p.avanzar(const Duration(seconds: 1));
      expect(find.text(ala04), findsOneWidget);
      expect(find.text(numero(0)), findsNothing);
      await p.avanzar(const Duration(seconds: 5));
      expect(p.sondeos, hasLength(2));
      expect(find.text(numero(1)), findsOneWidget);
      p.sinAvisos();
    });

    conReloj('un intervalo inferior a 10 s no superpone sondeos', (t) async {
      final p = Prueba(t, 'revisor');
      final lenta = Completer<Resp>();
      p.servidor.rutas[cola] = (_) => lenta.future;
      await p.abrir(periodo: const Duration(seconds: 3));
      await p.ingresarAlInicio();
      expect(p.sondeos, hasLength(1));
      await p.avanzar(const Duration(seconds: 3));
      await p.avanzar(const Duration(seconds: 3));
      expect(p.sondeos, hasLength(1));
      lenta.complete(colaCon([caso1]));
      await esperarTexto(t, numero(1));
      await p.avanzar(const Duration(seconds: 3));
      expect(p.sondeos, hasLength(2));
      p.sinAvisos();
    });

    conReloj('403 automático: ALA-04 persistente sin número hasta un nuevo ingreso', (t) async {
      final p = Prueba(t, 'revisor');
      await p.iniciar();
      p.servidor.rutas[cola] = (_) =>
          errorApi(403, 'SIN_PERMISO', 'No tiene permiso para usar esta función');
      await p.avanzar();
      expect(p.sondeos, hasLength(2));
      expect(find.text(T.rolRevisor), findsOneWidget);
      expect(find.text(T.sinPermiso), findsNothing);
      expect(find.text('$ala04 Última actualización: 11:04'), findsOneWidget);
      expect(find.text(T.pendientes), findsOneWidget);
      expect(find.text(numero(1)), findsNothing);
      await p.avanzar(const Duration(seconds: 45));
      await p.segundoPlano();
      await p.volver();
      expect(p.sondeos, hasLength(2));
      expect(find.textContaining(ala04), findsOneWidget);
      expect(p.vibraciones, 0);
      await tocar(t, T.salir);
      p.servidor.rutas[cola] = (_) => colaCon([caso1]);
      await p.ingresarAlInicio();
      expect(p.sondeos, hasLength(3));
      expect(find.text(numero(1)), findsOneWidget);
      p.sinAvisos();
    });

    conReloj('401 automático lleva a AUTH-03 y corta el sondeo', (t) async {
      final p = Prueba(t, 'revisor');
      await p.iniciar();
      p.servidor.rutas[cola] = (_) =>
          errorApi(401, 'SESION_VENCIDA', 'Su sesión se cerró por inactividad');
      await p.avanzar();
      await esperarTexto(t, T.inactividad);
      expect(find.text(numero(1)), findsNothing);
      expect(p.entorno.almacen.datos, isEmpty);
      final antes = p.sondeos.length;
      await p.avanzar(const Duration(seconds: 45));
      expect(p.sondeos, hasLength(antes));
      p.sinAvisos();
    });

    for (final rol in ['revisor', 'agente']) {
      conReloj('$rol: pausa el sondeo y al volver avisa una vez', (t) async {
        final p = Prueba(t, rol);
        await p.iniciar();
        await p.segundoPlano();
        p.servidor.rutas[cola] = (_) => colaCon([caso2, caso3]);
        p.servidor.rutas[consultas] = (_) => consultasCon([revisada1]);
        await p.avanzar(const Duration(seconds: 45));
        expect(p.sondeos, hasLength(1));
        expect(p.vibraciones, 0);
        await p.volver();
        expect(p.sondeos, hasLength(2));
        p.aviso(rol == 'revisor' ? nuevos(2) : revisada(cid1), veces: 1);
        await p.avanzar();
        expect(p.sondeos, hasLength(3));
        expect(p.vibraciones, 1);
      });
    }

    conReloj('Salir corta la consulta y borra los avisos', (t) async {
      final p = Prueba(t, 'revisor');
      await p.iniciar();
      p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2]);
      await p.avanzar();
      p.aviso(ala03, veces: 1);
      await tocar(t, T.salir);
      await esperarTexto(t, T.ingresar);
      final llamadas = p.sondeos.length;
      await p.avanzar(const Duration(seconds: 45));
      expect(p.sondeos, hasLength(llamadas));
      expect(find.text(ala03), findsNothing);
      expect(find.text(numero(2)), findsNothing);
    });
  });

  group('§4 · revisor', () {
    conReloj('REV-01 vacía: al fallar retira el cero y el mensaje de lista vacía', (t) async {
      final p = Prueba(t, 'revisor');
      p.servidor.rutas[cola] = (_) => colaCon([]);
      await p.iniciar();
      await tocar(t, numero(0));
      await esperarTexto(t, H.vacia);
      p.servidor.rutas[cola] = (_) => red;
      await p.avanzar();
      expect(find.textContaining(ala04), findsOneWidget);
      expect(find.text(numero(0)), findsNothing);
      expect(find.text(H.vacia), findsNothing);
    });

    conReloj('ALA-03 acumula solo nuevos pendientes, vibra una vez y abre la lista', (t) async {
      final p = Prueba(t, 'revisor');
      await p.iniciar();
      p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2, caso3]);
      await p.avanzar();
      p.aviso(nuevos(2), veces: 1);
      expect(find.text(numero(3)), findsOneWidget);
      expect(find.textContaining(personas['agente']!.nombre), findsNothing);
      expect(find.textContaining(corto(cid2)), findsNothing);
      expect(p.servidor.a('GET /v1/revisiones/$rid2'), isEmpty);
      expect(p.servidor.a('POST /v1/revisiones/$rid2/decision'), isEmpty);
      await p.avanzar();
      p.aviso(nuevos(2), veces: 1);
      p.servidor.rutas[cola] = (_) => colaCon([caso1, caso3]);
      await p.avanzar();
      p.aviso(ala03, veces: 1);
      await tocar(t, ala03);
      await esperar(t, find.textContaining(corto(cid3)));
      expect(find.text(numero(2)), findsOneWidget);
      expect(find.bySemanticsLabel(cerrarAviso), findsNothing);
      expect(find.textContaining('Revisar ${corto(cid3)}'), findsNothing);
    });

    conReloj('cerrar ALA-03 y retirar el último pendiente nuevo', (t) async {
      final p = Prueba(t, 'revisor');
      await p.iniciar();
      p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2]);
      await p.avanzar();
      p.aviso(ala03, veces: 1);
      await tocarEtiqueta(t, cerrarAviso);
      expect(find.text(ala03), findsNothing);
      expect(find.text(T.rolRevisor), findsOneWidget);
      await p.avanzar();
      expect(find.text(ala03), findsNothing);
      p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2, caso3]);
      await p.avanzar();
      p.aviso(ala03, veces: 2);
      p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2]);
      await p.avanzar();
      expect(find.text(ala03), findsNothing);
      expect(p.vibraciones, 2);
    });

    conReloj('REV-01 actualiza tarjetas sin Cargando, conserva desplazamiento y datos al fallar', (
      t,
    ) async {
      final p = Prueba(t, 'revisor');
      final filas = [
        caso1,
        for (var i = 10; i < 27; i++)
          pendiente(
            'b22ea000-0000-4000-8000-0000000000$i',
            '0d6f3a2e-0000-4000-8000-0000000010$i',
            fecha2,
          ),
      ];
      p.servidor.rutas[cola] = (_) => colaCon(filas);
      await p.iniciar();
      await tocar(t, numero(filas.length));
      await esperar(t, find.textContaining(corto(cid1)));
      final lista = find.byType(Scrollable).first;
      await t.drag(lista, const Offset(0, -400));
      await asentar(t);
      final pos = t.state<ScrollableState>(lista).position.pixels;
      expect(pos, greaterThan(0));
      final nuevaRespuesta = Completer<Resp>();
      p.servidor.rutas[cola] = (_) => nuevaRespuesta.future;
      await p.avanzar();
      expect(find.text(T.cargando), findsNothing);
      nuevaRespuesta.complete(colaCon([...filas, caso3]));
      await asentar(t);
      expect(find.text(T.cargando), findsNothing);
      expect(find.text(numero(filas.length + 1)), findsOneWidget);
      expect(t.state<ScrollableState>(lista).position.pixels, closeTo(pos, 1));
      p.servidor.rutas[cola] = (_) => red;
      await p.avanzar();
      expect(find.textContaining(ala04), findsOneWidget);
      expect(find.text(numero(filas.length + 1)), findsNothing);
      expect(find.text(H.vacia), findsNothing);
      expect(t.state<ScrollableState>(lista).position.pixels, closeTo(pos, 1));
      await t.scrollUntilVisible(find.textContaining(corto(cid3)), 400, scrollable: lista);
      expect(find.textContaining(corto(cid3)).hitTestable(), findsOneWidget);
    });

    conReloj('primera carga de REV-01 fallida conserva Reintentar y se recupera sola', (t) async {
      final p = Prueba(t, 'revisor');
      p.servidor.rutas[cola] = (_) => red;
      await p.iniciar();
      await tocar(t, T.pendientes);
      await esperarTexto(t, T.reintentar);
      expect(find.textContaining(ala04), findsNothing);
      expect(find.text(H.vacia), findsNothing);
      p.servidor.rutas[cola] = (_) => colaCon([caso1]);
      await p.avanzar();
      await esperar(t, find.textContaining(corto(cid1)));
      expect(find.text(T.reintentar), findsNothing);
      expect(find.text(numero(1)), findsOneWidget);
    });

    conReloj('REV-02: ALA-03 informa y mantiene motivo, foco, opción e imágenes', (t) async {
      final p = Prueba(t, 'revisor');
      await p.iniciar();
      await p.abrirRevision();
      dosLadoALado(t);
      await tocar(t, H.descartar);
      const motivo = 'Motivo sintético de comparación';
      await escribir(t, H.motivoDecision, motivo);
      final campoAntes = editable(t, H.motivoDecision);
      expect(campoAntes.focusNode.hasFocus, isTrue);
      p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2]);
      await p.avanzar();
      p.aviso(ala03, veces: 1);
      await p.tocarInformativo(ala03);
      expect(find.textContaining('Revisar ${corto(cid1)}'), findsOneWidget);
      expect(valor(t, H.motivoDecision), motivo);
      expect(editable(t, H.motivoDecision).focusNode.hasFocus, isTrue);
      dosLadoALado(t);
      expect(p.servidor.a('GET /v1/revisiones/$rid1/captura'), hasLength(1));
      expect(p.servidor.a('GET /v1/revisiones/$rid1/referencia/1'), hasLength(1));
      final decisiones = p.servidor.a('POST /v1/revisiones/$rid1/decision');
      expect(decisiones, isEmpty);
      p.servidor.rutas['POST /v1/revisiones/$rid1/decision'] = (_) =>
          const Resp(200, {'revision_id': rid1, 'decision': 'descartar', 'decidida_en': fecha3});
      await tocar(t, H.guardar);
      await esperarTexto(t, H.registrada);
      expect(p.servidor.a('POST /v1/revisiones/$rid1/decision').single.cuerpoMapa, {
        'decision': 'descartar',
        'motivo': motivo,
      });
    });

    for (final guardarVisible in [true, false]) {
      final situacion = guardarVisible ? 'visible' : 'fuera de vista';
      conReloj('REV-02 con teclado: llega ALA-03 con Guardar $situacion', (t) async {
        t.view.devicePixelRatio = 1;
        t.view.physicalSize = const Size(412, 915);
        addTearDown(t.view.reset);

        final p = Prueba(t, 'revisor');
        await p.iniciar();
        await p.abrirRevision();
        await tocar(t, H.descartar);
        const motivo = 'Motivo sintético de comparación';
        final editableMotivo = campo(H.motivoDecision);
        await t.ensureVisible(editableMotivo);
        await escribir(t, H.motivoDecision, motivo);
        t.view.viewInsets = const FakeViewPadding(bottom: 320);
        await asentar(t);

        final controlMotivo = find.ancestor(of: editableMotivo, matching: find.byType(TextField)).first;
        final guardar = find
            .ancestor(
              of: find.text(H.guardar),
              matching: find.byWidgetPredicate((w) => w is ButtonStyleButton),
            )
            .first;
        final alinear = guardarVisible ? guardar : controlMotivo;
        await Scrollable.ensureVisible(t.element(alinear), alignment: 1);
        await asentar(t);

        expect(editable(t, H.motivoDecision).focusNode.hasFocus, isTrue);
        expect(t.testTextInput.isVisible, isTrue);
        visibleEnteroSobreTeclado(t, controlMotivo, H.motivoDecision);
        if (guardarVisible) {
          visibleEnteroSobreTeclado(t, guardar, H.guardar);
        } else {
          expect(guardar.hitTestable(at: const Alignment(0, -0.98)), findsNothing);
        }

        p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2]);
        await p.avanzar();
        p.aviso(ala03, veces: 1);
        expect(valor(t, H.motivoDecision), motivo);
        expect(editable(t, H.motivoDecision).focusNode.hasFocus, isTrue);
        expect(t.testTextInput.isVisible, isTrue);
        visibleEnteroSobreTeclado(t, controlMotivo, H.motivoDecision);
        if (guardarVisible) visibleEnteroSobreTeclado(t, guardar, H.guardar);

        const rutaDecision = 'POST /v1/revisiones/$rid1/decision';
        expect(p.servidor.a(rutaDecision), isEmpty);
        p.servidor.rutas[rutaDecision] = (_) =>
            const Resp(200, {'revision_id': rid1, 'decision': 'descartar', 'decidida_en': fecha3});
        if (!guardarVisible) await t.ensureVisible(guardar);
        await t.tap(guardar);
        await esperarTexto(t, H.registrada);
        expect(p.servidor.a(rutaDecision).single.cuerpoMapa, {
          'decision': 'descartar',
          'motivo': motivo,
        });
      });
    }
  });

  group('§4 · agente', () {
    conReloj('ALA-01 agrupa cierres, ofrece el más antiguo y ← vuelve a VER-01', (t) async {
      final p = Prueba(t, 'agente');
      await p.iniciar();
      p.detalleAgente(revisada1);
      p.detalleAgente(vencida2);
      p.servidor.rutas[consultas] = (_) => consultasCon([vencida2, revisada1]);
      await p.avanzar();
      p.aviso(revisada(cid1), veces: 1);
      expect(find.text(vencida(cid2)), findsNothing);
      expect(find.textContaining(H.revDescartada), findsNothing);
      expect(p.servidor.a('GET /v1/consultas/$cid1'), isEmpty);
      await tocar(t, revisada(cid1));
      await esperar(t, find.textContaining(H.revDescartada));
      expect(p.servidor.a('GET /v1/consultas/$cid1'), isNotEmpty);
      await atras(t);
      await esperarTexto(t, T.misVerif);
      p.aviso(vencida(cid2), veces: 1);
      await tocar(t, vencida(cid2));
      await esperar(t, find.textContaining(H.vencidaFila));
      expect(p.servidor.a('GET /v1/consultas/$cid2'), isNotEmpty);
      await atras(t);
      await esperarTexto(t, T.misVerif);
      expect(find.bySemanticsLabel(cerrarAviso), findsNothing);
    });

    conReloj('VER-01 y VER-02 conservan el último estado en ALA-02 y se recuperan', (t) async {
      final p = Prueba(t, 'agente');
      p.servidor.rutas[consultas] = (_) => consultasCon([pendiente2, pendiente1]);
      p.detalleAgente(pendiente1);
      await p.iniciar();
      await tocar(t, T.misVerif);
      await esperar(t, find.textContaining(corto(cid1)));
      p.servidor.rutas[consultas] = (_) => red;
      await p.avanzar();
      expect(find.text('$ala02 Última actualización: 11:04'), findsOneWidget);
      expect(find.textContaining(H.pendRev), findsWidgets);
      expect(find.textContaining(H.revisada), findsNothing);
      expect(p.vibraciones, 0);
      await t.tap(find.textContaining(corto(cid1)).hitTestable().first);
      await esperar(t, find.textContaining(H.estadoPend));
      expect(find.textContaining(ala02), findsOneWidget);
      p.detalleAgente(revisada1);
      p.detalleAgente(vencida2);
      p.servidor.rutas[consultas] = (_) => consultasCon([vencida2, revisada1]);
      await p.avanzar();
      expect(find.textContaining(ala02), findsNothing);
      await esperar(t, find.textContaining(H.revDescartada));
      p.aviso(revisada(cid1), veces: 1);
      await tocarEtiqueta(t, cerrarAviso);
      p.aviso(vencida(cid2), veces: 1);
      await tocar(t, vencida(cid2));
      await esperar(t, find.textContaining(H.vencidaFila));
      expect(p.servidor.a('GET /v1/consultas/$cid2'), isNotEmpty);
    });

    for (final pantalla in ['placa', 'cámara', 'rostro']) {
      conReloj('ALA-01 solo informa en $pantalla y se puede abrir al volver al inicio', (t) async {
        final p = Prueba(t, 'agente');
        await p.iniciar();
        p.detalleAgente(revisada1);
        if (pantalla == 'rostro') {
          await tocar(t, T.rostro);
          await esperarTexto(t, T.motivo);
        } else {
          await tocar(t, T.consultarPlaca);
          await esperar(t, campo(T.placa));
          await escribir(t, T.placa, 'ZZA-101');
          if (pantalla == 'cámara') {
            await tocarEtiqueta(t, T.camara);
            await esperarTexto(t, T.encuadre);
          }
        }
        p.servidor.rutas[consultas] = (_) => consultasCon([revisada1]);
        await p.avanzar();
        p.aviso(revisada(cid1), veces: 1);
        await p.tocarInformativo(revisada(cid1));
        expect(p.servidor.a('GET /v1/consultas/$cid1'), isEmpty);
        if (pantalla == 'placa') expect(valor(t, T.placa), 'ZZA-101');
        if (pantalla == 'cámara') {
          expect(find.text(T.encuadre), findsOneWidget);
          await tocarEtiqueta(t, T.cerrar);
          await esperar(t, campo(T.placa));
          expect(valor(t, T.placa), 'ZZA-101');
        }
        if (pantalla == 'rostro') expect(find.text(T.motivo), findsWidgets);
        await atras(t);
        await esperarTexto(t, T.rolAgente);
        await tocar(t, revisada(cid1));
        await esperar(t, find.textContaining(H.revDescartada));
        await atras(t);
        await esperarTexto(t, T.misVerif);
      });
    }

    conReloj('ALA-01 solo informa mientras está abierto el aviso simulado al 105', (t) async {
      final p = Prueba(t, 'agente');
      const placa = 'ZZA-101';
      p.servidor.rutas['POST /v1/consultas/placa'] = (_) => const Resp(200, {
        'consulta_id': cidP,
        'placa': placa,
        'resultado': 'con_requisitoria',
        'motivo': {'codigo': 'control_vehicular', 'texto': null},
        'consultado_en': fecha,
      });
      final aviso105 = AvisoFalso(p.servidor, cidP, tipo: 'placa', mensaje: mensajePlaca(placa))
        ..instalar();
      p.detalleAgente(revisada1);
      await p.iniciar();
      await tocar(t, T.consultarPlaca);
      await esperar(t, campo(T.placa));
      await escribir(t, T.placa, placa);
      await elegirMotivo(t, 'Control vehicular');
      await tocar(t, T.consultar);
      await esperarTexto(t, A.avisar);
      await tocar(t, A.avisar);
      await esperarTexto(t, A.simulacion);
      p.servidor.rutas[consultas] = (_) => consultasCon([revisada1]);
      await p.avanzar();
      p.aviso(revisada(cid1), veces: 1);
      await p.tocarInformativo(revisada(cid1));
      expect(find.text(A.simulacion), findsOneWidget);
      expect(aviso105.posts, isEmpty);
      expect(p.servidor.a('GET /v1/consultas/$cid1'), isEmpty);
      await tocar(t, A.cancelar);
      await atras(t);
      if (find.text(T.rolAgente).evaluate().isEmpty) await atras(t);
      await esperarTexto(t, T.rolAgente);
      await tocar(t, revisada(cid1));
      await esperar(t, find.textContaining(H.revDescartada));
    });
  });

  group('Adenda 2 · vista previa del 105', () {
    conReloj('VER-02 confirmada por sondeo: GET automático sin pedir ubicación', (t) async {
      final p = Prueba(t, 'agente', inactividad: 35);
      final av = p.instalarVistaPrevia();
      await p.iniciar();
      await p.abrirVerificacion1(pendiente1);
      expect(av.gets, isEmpty);
      p.confirmarPorSondeo();
      await p.avanzar();
      await esperarTexto(t, A.avisar);
      expect(cabeceraAutomatica(av.gets.single), '1');
      expect(av.posts, isEmpty);
      p.sinUbicacion();
      await p.avanzar();
      expect(p.sondeos, hasLength(3));
      await p.avanzar(const Duration(seconds: 8));
      await esperarTexto(t, T.inactividad);
      expect(find.text(A.avisar), findsNothing);
      expect(av.gets, hasLength(1));
      p.sinUbicacion();
    });

    conReloj('VER-02 abierta por la persona: GET y POST al 105 sin cabecera automática', (t) async {
      final p = Prueba(t, 'agente');
      p.ubicacion.leera(null);
      final av = p.instalarVistaPrevia();
      p.confirmarPorSondeo();
      await p.abrir();
      await p.ingresarAlInicio();
      await p.abrirVerificacion1(confirmada1);
      await esperarTexto(t, A.avisar);
      expect(cabeceraAutomatica(av.gets.single), isNull);
      p.sinUbicacion();
      await tocar(t, A.avisar);
      await esperarTexto(t, A.simulacion);
      await esperarTexto(t, A.noDisponible);
      expect(p.ubicacion.llamadasLectura, 1);
      expect(p.ubicacion.llamadasPermiso, 1);
      await tocarH(t, A.registrar);
      await esperarQue(t, () => av.posts.length == 1);
      expect(cabeceraAutomatica(av.posts.single), isNull);
      expect(av.gets, hasLength(1));
    });

    conReloj('vista previa automática: conserva 15 s y A13 sin interrumpir el sondeo', (t) async {
      final p = Prueba(t, 'agente');
      final av = p.instalarVistaPrevia();
      final pendiente = Completer<Resp>();
      av.respuestaGet = (_) => pendiente.future;
      await p.iniciar();
      await p.abrirVerificacion1(pendiente1);
      p.confirmarPorSondeo();
      await p.avanzar();
      await esperarQue(t, () => av.gets.isNotEmpty);
      expect(cabeceraAutomatica(av.gets.single), '1');
      await p.avanzar(const Duration(seconds: 11));
      expect(find.text(A.prepararVer02), findsNothing);
      expect(find.text(A.avisar), findsNothing);
      await p.avanzar(const Duration(seconds: 5));
      await esperarTexto(t, A.prepararVer02);
      expect(p.sondeos, hasLength(2), reason: 'el sondeo que coincide con la vista previa se salta');
      pendiente.complete(Resp(200, av.vista));
      await asentar(t);
      expect(find.text(A.prepararVer02), findsOneWidget);
      expect(find.text(A.avisar), findsNothing);
      await p.avanzar();
      expect(find.bySemanticsLabel(A.reintentarEtiqueta), findsOneWidget);
      expect(find.textContaining(H.resultadoInicial), findsOneWidget);
      expect(find.textContaining(ala02), findsNothing);
      expect(find.text(T.sinPermiso), findsNothing);
      expect(find.text(A.simulacion), findsNothing);
      expect(p.sondeos, hasLength(3));
      expect(av.posts, isEmpty);
      p.sinUbicacion();
    });

    for (final (estado, codigo) in [
      (401, 'SESION_VENCIDA'),
      (403, 'SIN_PERMISO'),
      (503, 'FUENTE_NO_DISPONIBLE'),
    ]) {
      conReloj('vista previa automática: HTTP $estado sigue la adenda', (t) async {
        final p = Prueba(t, 'agente');
        final av = p.instalarVistaPrevia();
        av.respuestaGet = (_) => errorApi(estado, codigo, 'Respuesta de prueba');
        await p.iniciar();
        await p.abrirVerificacion1(pendiente1);
        p.confirmarPorSondeo();
        await p.avanzar();
        expect(cabeceraAutomatica(av.gets.single), '1');
        if (estado == 401) {
          await esperarTexto(t, T.inactividad);
          expect(p.entorno.almacen.datos, isEmpty);
          expect(p.sondeos, hasLength(2));
        } else {
          await esperarTexto(t, A.prepararVer02);
          await p.avanzar();
          expect(find.textContaining(H.resultadoInicial), findsOneWidget);
          expect(find.text(T.sinPermiso), findsNothing);
          expect(p.sondeos, hasLength(3));
        }
        expect(find.textContaining(ala02), findsNothing);
        expect(find.text(A.simulacion), findsNothing);
        expect(av.posts, isEmpty);
        p.sinUbicacion();
      });
    }
  });

  group('§5 · sesión', () {
    for (final rol in ['revisor', 'agente']) {
      conReloj('$rol: los sondeos no prolongan la inactividad local', (t) async {
        final p = Prueba(t, rol, inactividad: 35);
        await p.iniciar();
        await p.avanzar();
        await p.avanzar();
        expect(p.sondeos, hasLength(3));
        await p.avanzar(const Duration(seconds: 6));
        await esperarTexto(t, T.inactividad);
        expect(find.text(p.inicio), findsNothing);
        expect(find.text(numero(1)), findsNothing);
        expect(p.entorno.almacen.datos, isEmpty);
        await p.avanzar(const Duration(seconds: 45));
        expect(p.sondeos, hasLength(3));
        p.sinAvisos();
      });
    }

    conReloj('vencida en segundo plano: AUTH-03 sin avisos, nuevo ingreso fija un nuevo estado', (
      t,
    ) async {
      final p = Prueba(t, 'revisor', inactividad: 35);
      await p.iniciar();
      await p.segundoPlano();
      p.servidor.rutas[cola] = (_) => colaCon([caso2, caso3]);
      await p.avanzar(const Duration(seconds: 40));
      expect(p.sondeos, hasLength(1));
      await p.volver();
      await esperarTexto(t, T.inactividad);
      expect(p.sondeos, hasLength(1));
      p.sinAvisos();
      await p.ingresarAlInicio();
      expect(p.sondeos, hasLength(2));
      expect(find.text(numero(2)), findsOneWidget);
      p.sinAvisos();
    });

    conReloj('al vencer en REV-02 se borran imágenes, formulario y novedad', (t) async {
      final p = Prueba(t, 'revisor', inactividad: 35);
      await p.iniciar();
      await p.abrirRevision();
      dosLadoALado(t);
      p.servidor.rutas[cola] = (_) => colaCon([caso1, caso2]);
      await p.avanzar();
      p.aviso(ala03, veces: 1);
      await p.avanzar(const Duration(seconds: 36));
      await esperarTexto(t, T.inactividad);
      expect(find.byType(Image), findsNothing);
      expect(campo(H.motivoDecision), findsNothing);
      expect(find.text(ala03), findsNothing);
      expect(find.text(numero(2)), findsNothing);
      expect(p.entorno.almacen.datos, isEmpty);
    });

    conReloj('escribir en AUTH-01 no inicia actividad autenticada', (t) async {
      final p = Prueba(t, 'agente');
      await p.abrir();
      await escribir(t, T.usuario, 'agente1');
      await p.avanzar(const Duration(seconds: 65));
      await escribir(t, T.usuario, 'agente');
      expect(valor(t, T.usuario), 'agente');
      expect(p.servidor.llamadas, isEmpty);
    });

    for (final etiqueta in [T.placa, T.describa, T.placaLeida, H.motivoDecision]) {
      conReloj('escribir y borrar en "$etiqueta" conserva texto y prolonga la sesión', (t) async {
        final revisor = etiqueta == H.motivoDecision;
        final p = Prueba(t, revisor ? 'revisor' : 'agente', inactividad: 90);
        await p.abrir();
        await p.ingresarAlInicio();
        if (revisor) {
          await p.abrirRevision();
        } else {
          await tocar(t, T.consultarPlaca);
          await esperar(t, campo(T.placa));
          if (etiqueta == T.describa) await elegirMotivo(t, 'Otro');
          if (etiqueta == T.placaLeida) {
            await tocarEtiqueta(t, T.camara);
            await esperarTexto(t, T.encuadre);
            await tocar(t, T.capturar);
            await esperar(t, campo(T.placaLeida));
          }
        }
        final usaPlaca = etiqueta == T.placa || etiqueta == T.placaLeida;
        final original = usaPlaca ? 'ZZA-101' : 'Motivo de prueba';
        final recortado = original.substring(0, original.length - 1);
        await escribir(t, etiqueta, recortado);
        for (final texto in [original, recortado]) {
          final antes = p.servidor.a(refresh).where((l) => !automatica(l)).length;
          await p.avanzar(const Duration(seconds: 65));
          // El teclado envía el cambio sin toques sobre la app.
          t.testTextInput.enterText(texto);
          await asentar(t);
          expect(p.servidor.a(refresh).where((l) => !automatica(l)).length, greaterThan(antes));
        }
        await p.avanzar(const Duration(seconds: 28));
        expect(find.text(T.inactividad), findsNothing);
        expect(valor(t, etiqueta), recortado);
      });
    }

    conReloj('escribir durante refresh automático se comunica al servidor sin otro toque', (t) async {
      final p = Prueba(t, 'agente', inactividad: 150, vigencia: 90);
      final renovacion = Completer<Resp>();
      p.servidor.rutas[refresh] = (l) => automatica(l)
          ? renovacion.future
          : Resp(200, p.servidor.darSesion('agente', inactividadS: 150));
      await p.iniciar();
      await tocar(t, T.consultarPlaca);
      await esperar(t, campo(T.placa));
      await t.showKeyboard(campo(T.placa));
      expect(valor(t, T.placa), isEmpty);
      for (var i = 0; i < 5 && p.servidor.a(refresh).where(automatica).isEmpty; i++) {
        await p.avanzar();
      }
      expect(p.servidor.a(refresh).where(automatica), hasLength(1));
      final antes = p.servidor.a(refresh).where((l) => !automatica(l)).length;
      t.testTextInput.enterText('ZZA-101');
      await t.pump();
      renovacion.complete(Resp(200, p.servidor.darSesion('agente', inactividadS: 150)));
      await asentar(t);
      await esperarQue(
        t,
        () => p.servidor.a(refresh).where((l) => !automatica(l)).length > antes,
        razon: 'la actividad debe llegar al servidor tras la renovación automática',
      );
      expect(valor(t, T.placa), 'ZZA-101');
    });
  });
}
