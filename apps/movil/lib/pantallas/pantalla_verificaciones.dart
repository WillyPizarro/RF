import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../api/modelos.dart';
import '../bordes/bordes.dart';
import '../sesion/ambito.dart';
import '../sesion/controlador_sesion.dart';
import 'aviso_105.dart';
import 'comunes.dart';

/// Mis verificaciones del agente, VER-01 y VER-02 (CONTRATO-HU-06 v1.1 §4 y §5).
///
/// - Solo las verificaciones propias que fueron a revisión, las más nuevas primero.
/// - Tras confirmar, el agente puede abrir la foto de referencia de cada candidato (HU-13).
/// - Nunca muestra un estado que no vino de la API (regla 7): cualquier error es un error.

const _mensajeError = 'No se pudo completar la operación; intente nuevamente';
const _textoVencida = 'No concluyente — verifique por otros medios';
const _textoConfirmada =
    'Posible coincidencia confirmada por el revisor. Verifique la identidad con el DNI antes de actuar.';
const _textoRevision = {
  'descartar': 'Revisión: coincidencia descartada por el revisor',
  'no_concluyente': 'Revisión: no concluyente — verifique por otros medios',
};

enum _Vista { cargando, lista, detalle, error }

class PantallaVerificaciones extends StatefulWidget {
  const PantallaVerificaciones({super.key});

  @override
  State<PantallaVerificaciones> createState() => _EstadoPantallaVerificaciones();
}

class _EstadoPantallaVerificaciones extends State<PantallaVerificaciones> {
  late final ControladorSesion _sesion;
  _Vista _vista = _Vista.cargando;
  List<Verificacion> _lista = const [];
  List<Verificacion>? _ultimaListaAutomatica;
  Verificacion? _detalle;
  bool _detalleActualizadoAutomaticamente = false;
  int _generacion = 0;

  /// AVI-01 a AVI-03 abiertos sobre VER-02 confirmada (HU-09).
  (VistaAviso105, PermisoUbicacion?)? _aviso;

  /// Qué reintentar desde el error: la lista o el detalle de este id.
  String? _detallePedido;

  @override
  void initState() {
    super.initState();
    _sesion = AmbitoSesion.leer(context);
    _sesion.registrarAtras(_atras);
    _sesion.addListener(_actualizarVerificaciones);
    final pedida = _sesion.tomarVerificacionPedida();
    if (pedida != null) {
      unawaited(_abrirDetalle(pedida));
    } else {
      unawaited(_cargarLista());
    }
  }

  @override
  void dispose() {
    _sesion.quitarAtras(_atras);
    _sesion.removeListener(_actualizarVerificaciones);
    super.dispose();
  }

  void _ver(_Vista vista) {
    if (mounted) setState(() => _vista = vista);
  }

  bool _atras() {
    if (_vista == _Vista.detalle || (_vista == _Vista.error && _detallePedido != null)) {
      unawaited(_cargarLista());
    } else {
      _sesion.mostrar(Pantalla.inicio);
    }
    return true;
  }

  Future<void> _cargarLista() async {
    final actual = ++_generacion;
    _detallePedido = null;
    _ultimaListaAutomatica = _sesion.novedades.verificaciones;
    _ver(_Vista.cargando);
    try {
      final r = await _sesion.llamarAutenticado('/v1/consultas?tipo=rostro');
      if (!mounted || actual != _generacion || r == null) return;
      final cuerpo = r.objeto?['consultas'];
      if (r.estado == 200 && cuerpo is List) {
        final lista = cuerpo.map(Verificacion.desde).toList();
        if (!lista.contains(null)) {
          setState(() {
            _lista = lista.cast<Verificacion>();
            _vista = _Vista.lista;
          });
          return;
        }
      }
    } catch (_) {
      // red caída: error
    }
    if (actual == _generacion) _ver(_Vista.error);
  }

  Future<void> _abrirDetalle(String consultaId) async {
    final actual = ++_generacion;
    _detallePedido = consultaId;
    _ver(_Vista.cargando);
    try {
      final r = await _sesion.llamarAutenticado('/v1/consultas/${Uri.encodeComponent(consultaId)}');
      if (!mounted || actual != _generacion || r == null) return;
      final detalle = r.estado == 200 ? Verificacion.desde(r.cuerpo) : null;
      if (detalle != null) {
        setState(() {
          _detalle = detalle;
          _detalleActualizadoAutomaticamente = false;
          _aviso = null;
          _vista = _Vista.detalle;
        });
        return;
      }
    } catch (_) {
      // red caída: error
    }
    if (actual == _generacion) _ver(_Vista.error);
  }

  void _actualizarVerificaciones() {
    final confirmadas = _sesion.novedades.verificaciones;
    if (confirmadas == null || identical(confirmadas, _ultimaListaAutomatica)) return;
    _ultimaListaAutomatica = confirmadas;
    if (_detallePedido == null) {
      _generacion += 1;
      setState(() {
        _lista = confirmadas;
        _vista = _Vista.lista;
      });
    } else if (_vista == _Vista.detalle && _detalle!.situacion == SituacionVerificacion.pendiente) {
      final actualizada = confirmadas.where((v) => v.consultaId == _detallePedido).firstOrNull;
      if (actualizada == null || actualizada.situacion == SituacionVerificacion.pendiente) return;
      setState(() {
        _detalle = actualizada;
        _detalleActualizadoAutomaticamente = true;
      });
    }
  }

  void _reintentar() {
    final pedido = _detallePedido;
    if (pedido != null) {
      unawaited(_abrirDetalle(pedido));
    } else {
      unawaited(_cargarLista());
    }
  }

  Widget _marco({required String titulo, required Widget cuerpo}) {
    return Scaffold(
      backgroundColor: Colores.fondo,
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          FranjaPrototipo(abrirVerificacion: _vista == _Vista.lista || _vista == _Vista.detalle),
          Encabezado(titulo: titulo, alVolver: () => _atras()),
          Expanded(child: cuerpo),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    switch (_vista) {
      case _Vista.cargando:
        return _marco(titulo: 'Mis verificaciones', cuerpo: const Espera());
      case _Vista.error:
        return _marco(titulo: 'Mis verificaciones', cuerpo: _vistaError());
      case _Vista.lista:
        return _marco(titulo: 'Mis verificaciones', cuerpo: _vistaLista());
      case _Vista.detalle when _aviso != null:
        final aviso = _aviso!;
        return PantallaAviso105(
          vista: aviso.$1,
          permiso: aviso.$2,
          alVolver: () => setState(() => _aviso = null),
        );
      case _Vista.detalle:
        final d = _detalle!;
        return _marco(titulo: numeroCorto(d.consultaId), cuerpo: _vistaDetalle(d));
    }
  }

  Widget _vistaError() {
    return Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(
            liveRegion: true,
            child: Container(
              padding: const EdgeInsets.all(20),
              margin: const EdgeInsets.only(bottom: 16),
              decoration: BoxDecoration(
                color: Colores.advertencia,
                border: Border.all(color: Colores.advertenciaBorde, width: 2),
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Column(
                children: [
                  ExcludeSemantics(child: Text('⚠', style: TextStyle(fontSize: 36))),
                  SizedBox(height: 8),
                  Text(_mensajeError, textAlign: TextAlign.center, style: TextStyle(fontSize: 17, color: Colores.texto)),
                ],
              ),
            ),
          ),
          Boton(texto: 'Reintentar', alTocar: _reintentar),
        ],
      ),
    );
  }

  // VER-01
  Widget _vistaLista() {
    if (_lista.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text(
            'No tiene verificaciones con posible coincidencia',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 17, color: Colores.tenue),
          ),
        ),
      );
    }
    return ListView.separated(
      padding: const EdgeInsets.all(16),
      itemCount: _lista.length,
      separatorBuilder: (_, _) => const SizedBox(height: 10),
      itemBuilder: (context, i) {
        final v = _lista[i];
        final (simbolo, texto) = switch (v.situacion) {
          SituacionVerificacion.pendiente => ('⏳', 'Pendiente de revisión'),
          SituacionVerificacion.revisada => ('●', 'Revisada'),
          SituacionVerificacion.vencida => ('⌛', _textoVencida),
        };
        return Material(
          color: Colores.fondo,
          shape: RoundedRectangleBorder(
            side: const BorderSide(color: Colores.borde),
            borderRadius: BorderRadius.circular(8),
          ),
          child: InkWell(
            borderRadius: BorderRadius.circular(8),
            onTap: () => unawaited(_abrirDetalle(v.consultaId)),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  ExcludeSemantics(child: Text(simbolo, style: const TextStyle(fontSize: 18))),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      '${numeroCorto(v.consultaId)} · $texto',
                      style: const TextStyle(fontSize: 16, color: Colores.texto),
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }

  // VER-02 (sin el motivo ni el nombre del revisor)
  Widget _vistaDetalle(Verificacion d) {
    const estilo = TextStyle(fontSize: 16, color: Colores.texto);
    const estiloResultado = TextStyle(fontSize: 17, fontWeight: FontWeight.w700, color: Colores.texto);
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            '${numeroCorto(d.consultaId)} · ${fechaHoraCorta(d.consultadoEn)}',
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: Colores.texto),
          ),
          const SizedBox(height: 16),
          const Text('Resultado inicial:', style: estilo),
          const Text(
            'Posible coincidencia — requiere revisión',
            style: estiloResultado,
          ),
          const SizedBox(height: 16),
          ...switch (d.situacion) {
            SituacionVerificacion.pendiente => [const Text('Estado: Pendiente de revisión', style: estilo)],
            SituacionVerificacion.vencida => [const Text(_textoVencida, style: estilo)],
            SituacionVerificacion.revisada => [
                if (d.decision == 'confirmar')
                  const Text(_textoConfirmada, style: estiloResultado)
                else
                  Text(_textoRevision[d.decision]!, style: estilo),
                if (d.decididaEn != null) ...[
                  const SizedBox(height: 4),
                  Text(fechaHoraCorta(d.decididaEn!), style: const TextStyle(fontSize: 15, color: Colores.tenue)),
                ],
                // HU-09 A1: solo con decisión "Confirmar"; la API dice si se muestra (`habilitado`).
                if (d.decision == 'confirmar') ...[
                  const SizedBox(height: 20),
                  SeccionAviso105(
                    key: ValueKey('aviso-105-${d.consultaId}'),
                    consultaId: d.consultaId,
                    mostrarReferencias: true,
                    consultaAutomatica: _detalleActualizadoAutomaticamente,
                    alAbrir: (vista, permiso) => setState(() => _aviso = (vista, permiso)),
                  ),
                ],
              ],
          },
        ],
      ),
    );
  }
}
