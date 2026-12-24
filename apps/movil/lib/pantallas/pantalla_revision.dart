import 'dart:async';
import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:material_ui/material_ui.dart';

import '../api/modelos.dart';
import '../sesion/ambito.dart';
import '../sesion/controlador_sesion.dart';
import 'comunes.dart';

/// Revisión humana, REV-01 a REV-04 (CONTRATO-HU-06 v1.1 §1 a §3 y §5). Solo el revisor.
///
/// - Sin score y sin datos de la persona de referencia: solo las dos fotos (decisiones 3 y 4).
/// - Las imágenes se decodifican directo a `ui.Image` desde la memoria: no pasan por la caché de
///   imágenes de Flutter, ni por el disco, ni por el almacenamiento seguro, y se liberan al salir de
///   REV-02. Cada apertura de la captura queda registrada en la API (`CAPTURA_VISTA`).
/// - Sin las dos imágenes no se puede decidir (decisión 12). Ninguna opción viene preseleccionada.
/// - La consulta automática solo actualiza los pendientes y sus avisos.

const _mensajeError = 'No se pudo completar la operación; intente nuevamente';
const _mensajeImagen = 'No se pudo cargar la imagen; intente nuevamente';
const _textoSinMotivo = 'Escriba el motivo de su decisión.';
const _textoSinDecision = 'Elija una decisión';
const _motivoMinimo = 10;
const _margenRevision = 16.0;
const _decisiones = {
  'confirmar': 'Confirmar coincidencia',
  'descartar': 'Descartar',
  'no_concluyente': 'No concluyente',
};

enum _Vista { cargando, lista, revisar, errorImagen, registrada, noPendiente, error }

class PantallaRevision extends StatefulWidget {
  const PantallaRevision({super.key});

  @override
  State<PantallaRevision> createState() => _EstadoPantallaRevision();
}

class _EstadoPantallaRevision extends State<PantallaRevision> {
  late final ControladorSesion _sesion;
  _Vista _vista = _Vista.cargando;
  List<RevisionPendiente> _lista = const [];
  List<RevisionPendiente>? _ultimaListaAutomatica;

  // REV-02
  RevisionPendiente? _abierta;
  List<int> _ordenes = const [];
  int _indice = 0;
  ui.Image? _captura;
  ui.Image? _referencia;
  bool _cargandoImagen = false;
  String? _decision;
  final _motivo = TextEditingController();
  final _focoMotivo = FocusNode();
  final _campoMotivo = GlobalKey();
  final _motivoYGuardado = GlobalKey();
  final _progresoGuardado = GlobalKey();
  final _desplazamientoRevision = ScrollController();
  double? _altoRevision;
  double? _espacioDespues;
  String? _errorDecision;
  String? _errorMotivo;
  bool _guardando = false;
  int _generacion = 0;

  // REV-04
  String? _decididaEn;

  /// Qué reintentar desde el error general.
  VoidCallback? _reintento;

  @override
  void initState() {
    super.initState();
    _sesion = AmbitoSesion.leer(context);
    _sesion.registrarAtras(_atras);
    _sesion.addListener(_actualizarPendientes);
    _desplazamientoRevision.addListener(_registrarDesplazamiento);
    unawaited(_cargarLista());
  }

  @override
  void dispose() {
    _generacion += 1;
    _soltarImagenes();
    _sesion.quitarAtras(_atras);
    _sesion.removeListener(_actualizarPendientes);
    _motivo.dispose();
    _focoMotivo.dispose();
    _desplazamientoRevision.dispose();
    super.dispose();
  }

  void _soltarImagenes() {
    _captura?.dispose();
    _referencia?.dispose();
    _captura = null;
    _referencia = null;
  }

  void _ver(_Vista vista) {
    if (mounted) setState(() => _vista = vista);
  }

  bool _atras() {
    switch (_vista) {
      case _Vista.lista:
      case _Vista.cargando:
        _sesion.mostrar(Pantalla.inicio);
      default:
        if (!_guardando) unawaited(_cargarLista());
    }
    return true;
  }

  Future<void> _cargarLista() async {
    _sesion.descartarAvisoRevisor();
    final actual = ++_generacion;
    _ultimaListaAutomatica = _sesion.novedades.revisiones;
    _soltarImagenes();
    _abierta = null;
    _reintento = () => unawaited(_cargarLista());
    _ver(_Vista.cargando);
    try {
      final r = await _sesion.llamarAutenticado('/v1/revisiones');
      if (!mounted || actual != _generacion || r == null) return;
      final cuerpo = r.objeto?['revisiones'];
      if (r.estado == 200 && cuerpo is List) {
        final lista = cuerpo.map(RevisionPendiente.desde).toList();
        if (!lista.contains(null)) {
          setState(() {
            _lista = lista.cast<RevisionPendiente>();
            _vista = _Vista.lista;
          });
          return;
        }
      }
    } catch (_) {
      // red caída: error
    }
    if (actual != _generacion) return;
    final confirmadas = _sesion.novedades.revisiones;
    if (mounted && confirmadas != null && _sesion.novedades.sinActualizar) {
      setState(() {
        _lista = confirmadas;
        _vista = _Vista.lista;
      });
    } else {
      _ver(_Vista.error);
    }
  }

  void _actualizarPendientes() {
    final confirmadas = _sesion.novedades.revisiones;
    if (_abierta != null || confirmadas == null || identical(confirmadas, _ultimaListaAutomatica)) return;
    _ultimaListaAutomatica = confirmadas;
    final porId = {for (final p in confirmadas) p.revisionId: p};
    final conservadas = _vista == _Vista.lista
        ? [for (final p in _lista) if (porId.containsKey(p.revisionId)) porId.remove(p.revisionId)!]
        : <RevisionPendiente>[];
    _generacion += 1;
    setState(() {
      _lista = [...conservadas, ...porId.values];
      _vista = _Vista.lista;
    });
  }

  /// Abre REV-02: el detalle (los órdenes de los candidatos) y las dos imágenes.
  Future<void> _abrir(RevisionPendiente p) async {
    final actual = ++_generacion;
    _altoRevision = null;
    _espacioDespues = null;
    _soltarImagenes();
    _motivo.clear();
    setState(() {
      _abierta = p;
      _decision = null;
      _errorDecision = null;
      _errorMotivo = null;
      _indice = 0;
      _vista = _Vista.cargando;
    });
    _reintento = () => unawaited(_abrir(p));
    try {
      final r = await _sesion.llamarAutenticado('/v1/revisiones/${p.revisionId}');
      if (!mounted || actual != _generacion || r == null) return;
      final candidatos = r.objeto?['candidatos'];
      if (r.estado == 200 && candidatos is List) {
        final ordenes = [for (final c in candidatos) if (c is Map && c['orden'] is int) c['orden'] as int];
        if (ordenes.isNotEmpty && ordenes.length == candidatos.length) {
          _ordenes = ordenes;
          final captura = await _traerImagen('/v1/revisiones/${p.revisionId}/captura', actual);
          final referencia = await _traerImagen('/v1/revisiones/${p.revisionId}/referencia/${ordenes.first}', actual);
          if (!mounted || actual != _generacion) {
            captura?.dispose();
            referencia?.dispose();
            return;
          }
          if (captura != null && referencia != null) {
            setState(() {
              _captura = captura;
              _referencia = referencia;
              _vista = _Vista.revisar;
            });
            return;
          }
          captura?.dispose();
          referencia?.dispose();
          _ver(_Vista.errorImagen);
          return;
        }
      }
      if (r.estado == 404) {
        _ver(_Vista.noPendiente);
        return;
      }
    } catch (_) {
      // red caída: error
    }
    if (mounted && actual == _generacion) _ver(_Vista.error);
  }

  /// Una imagen de la API, decodificada en memoria. null si no se pudo (410, 503, red…).
  Future<ui.Image?> _traerImagen(String ruta, int actual) async {
    try {
      final r = await _sesion.llamarAutenticado(ruta);
      final bytes = r?.imagen;
      if (r == null || r.estado != 200 || bytes == null || actual != _generacion) return null;
      return await _decodificar(bytes);
    } catch (_) {
      return null;
    }
  }

  static Future<ui.Image> _decodificar(Uint8List bytes) {
    final completado = Completer<ui.Image>();
    ui.decodeImageFromList(bytes, completado.complete);
    return completado.future;
  }

  /// Otro candidato: solo cambia la referencia (la captura no se vuelve a pedir).
  Future<void> _cambiarCandidato(int nuevo) async {
    final p = _abierta;
    if (p == null || _cargandoImagen || nuevo < 0 || nuevo >= _ordenes.length) return;
    final actual = _generacion;
    setState(() => _cargandoImagen = true);
    final referencia = await _traerImagen('/v1/revisiones/${p.revisionId}/referencia/${_ordenes[nuevo]}', actual);
    if (!mounted || actual != _generacion) {
      referencia?.dispose();
      return;
    }
    if (referencia == null) {
      _soltarImagenes();
      setState(() {
        _cargandoImagen = false;
        _vista = _Vista.errorImagen;
      });
      return;
    }
    setState(() {
      _referencia?.dispose();
      _referencia = referencia;
      _indice = nuevo;
      _cargandoImagen = false;
    });
  }

  Future<void> _guardar() async {
    final p = _abierta;
    if (p == null || _guardando) return;
    final motivo = _motivo.text.trim();
    setState(() {
      _errorDecision = _decision == null ? _textoSinDecision : null;
      _errorMotivo = motivo.length < _motivoMinimo ? _textoSinMotivo : null;
    });
    if (_errorDecision != null || _errorMotivo != null) {
      if (_errorMotivo != null) _focoMotivo.requestFocus();
      return; // REV-03: no se envía nada
    }
    setState(() => _guardando = true);
    final actual = _generacion;
    try {
      final r = await _sesion.llamarAutenticado(
        '/v1/revisiones/${p.revisionId}/decision',
        metodo: 'POST',
        cuerpo: {'decision': _decision, 'motivo': motivo},
      );
      if (!mounted || actual != _generacion || r == null) return;
      final decidida = r.objeto?['decidida_en'];
      if (r.estado == 200 && decidida is String) {
        _soltarImagenes();
        setState(() {
          _guardando = false;
          _decididaEn = decidida;
          _vista = _Vista.registrada;
        });
        return;
      }
      if (r.estado == 409 || r.estado == 404) {
        _soltarImagenes();
        setState(() {
          _guardando = false;
          _vista = _Vista.noPendiente;
        });
        return;
      }
      if (r.estado == 422) {
        setState(() {
          _guardando = false;
          if (r.codigo == 'DECISION_REQUERIDA') _errorDecision = _textoSinDecision;
          if (r.codigo == 'MOTIVO_REQUERIDO') _errorMotivo = _textoSinMotivo;
        });
        return;
      }
    } catch (_) {
      // red caída
    }
    if (!mounted || actual != _generacion) return;
    _soltarImagenes();
    _reintento = () => unawaited(_abrir(p));
    setState(() {
      _guardando = false;
      _vista = _Vista.error;
    });
  }

  // --- vistas ----------------------------------------------------------------------------------

  Widget _marco({required String titulo, required Widget cuerpo}) {
    final entrandoALista = _abierta == null && (_vista == _Vista.cargando || _vista == _Vista.error);
    final puedeAbrirPendientes = _vista == _Vista.registrada || _vista == _Vista.noPendiente || _vista == _Vista.error;
    return Scaffold(
      backgroundColor: Colores.fondo,
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          FranjaPrototipo(
            abrirPendientes: puedeAbrirPendientes ? () => unawaited(_cargarLista()) : null,
            ocultarFalla: entrandoALista && _sesion.novedades.revisiones == null,
          ),
          Encabezado(titulo: titulo, alVolver: () => _atras()),
          Expanded(child: cuerpo),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final novedades = AmbitoSesion.de(context).novedades;
    final p = _abierta;
    final titulo = p == null ? 'Pendientes de revisión' : 'Revisar ${numeroCorto(p.consultaId)}';
    switch (_vista) {
      case _Vista.cargando:
        return _marco(titulo: titulo, cuerpo: const Espera());
      case _Vista.lista:
        final n = novedades.pendientes;
        return _marco(
          titulo: n == null ? 'Pendientes de revisión' : 'Pendientes de revisión (${_lista.length})',
          cuerpo: _vistaLista(),
        );
      case _Vista.revisar:
        return _marco(
          titulo: titulo,
          cuerpo: NotificationListener<ScrollMetricsNotification>(
            onNotification: _ajustarDesplazamientoRevision,
            child: _vistaRevisar(p!),
          ),
        );
      case _Vista.errorImagen:
        return _marco(
          titulo: titulo,
          cuerpo: _aviso(_mensajeImagen, [
            Boton(texto: 'Reintentar', alTocar: p == null ? null : () => unawaited(_abrir(p))),
            const SizedBox(height: 12),
            Boton(texto: 'Volver', variante: VarianteBoton.secundario, alTocar: () => unawaited(_cargarLista())),
          ]),
        );
      case _Vista.registrada:
        return _marco(titulo: 'Pendientes de revisión', cuerpo: _vistaRegistrada(p!));
      case _Vista.noPendiente:
        return _marco(
          titulo: 'Pendientes de revisión',
          cuerpo: _aviso('Esta revisión ya no está pendiente.', [
            Boton(texto: 'Volver a pendientes', alTocar: () => unawaited(_cargarLista())),
          ]),
        );
      case _Vista.error:
        return _marco(
          titulo: titulo,
          cuerpo: _aviso(_mensajeError, [Boton(texto: 'Reintentar', alTocar: _reintento)]),
        );
    }
  }

  Widget _aviso(String mensaje, List<Widget> botones) {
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
              child: Column(
                children: [
                  const ExcludeSemantics(child: Text('⚠', style: TextStyle(fontSize: 36))),
                  const SizedBox(height: 8),
                  Text(mensaje, textAlign: TextAlign.center, style: const TextStyle(fontSize: 17, color: Colores.texto)),
                ],
              ),
            ),
          ),
          ...botones,
        ],
      ),
    );
  }

  // REV-01
  Widget _vistaLista() {
    if (_lista.isEmpty) {
      if (_sesion.novedades.sinActualizar) return const SizedBox.shrink();
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text(
            'No hay coincidencias pendientes',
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
        final p = _lista[i];
        return Material(
          key: ValueKey(p.revisionId),
          color: Colores.fondo,
          shape: RoundedRectangleBorder(
            side: const BorderSide(color: Colores.borde),
            borderRadius: BorderRadius.circular(8),
          ),
          child: InkWell(
            borderRadius: BorderRadius.circular(8),
            onTap: () => unawaited(_abrir(p)),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '⏳ ${numeroCorto(p.consultaId)} · ${fechaHoraCorta(p.creadaEn)}',
                    style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: Colores.texto),
                  ),
                  const SizedBox(height: 4),
                  Text('Usuario: ${p.agente}', style: const TextStyle(fontSize: 15, color: Colores.texto)),
                  Text('Motivo: ${motivoLegible(p.motivoCodigo, p.motivoTexto)}', style: const TextStyle(fontSize: 15, color: Colores.texto)),
                ],
              ),
            ),
          ),
        );
      },
    );
  }

  Widget _imagen(String etiqueta, ui.Image? imagen) {
    return Expanded(
      child: Column(
        children: [
          Text(etiqueta, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w700, color: Colores.tenue)),
          const SizedBox(height: 6),
          AspectRatio(
            aspectRatio: 3 / 4,
            child: DecoratedBox(
              decoration: BoxDecoration(
                color: Colores.neutro,
                border: Border.all(color: Colores.borde),
                borderRadius: BorderRadius.circular(6),
              ),
              child: imagen == null
                  ? const Espera()
                  : Semantics(
                      image: true,
                      label: etiqueta,
                      child: RawImage(image: imagen, fit: BoxFit.contain),
                    ),
            ),
          ),
        ],
      ),
    );
  }

  void _registrarDesplazamiento() {
    final posicion = _desplazamientoRevision.position;
    if (posicion.hasContentDimensions && posicion.viewportDimension == _altoRevision) {
      _espacioDespues = posicion.extentAfter;
    }
  }

  bool _ajustarDesplazamientoRevision(ScrollMetricsNotification aviso) {
    if (aviso.depth != 0 || !_desplazamientoRevision.hasClients) return false;
    final altoAnterior = _altoRevision;
    final espacioAnterior = _espacioDespues;
    final medidas = aviso.metrics;
    _altoRevision = medidas.viewportDimension;
    _espacioDespues = medidas.extentAfter;
    if (altoAnterior == null || espacioAnterior == null || medidas.viewportDimension >= altoAnterior) return false;
    final novedades = _sesion.novedades;
    if (!novedades.sinActualizar && novedades.casosNuevos == 0) return false;

    final grupo = _motivoYGuardado.currentContext?.size;
    final progreso = _progresoGuardado.currentContext?.size;
    final espacioFinal = _margenRevision + (progreso?.height ?? 0);
    // Al reducirse el espacio, conserva el botón que ya estaba entero si también cabe el motivo.
    if (grupo != null && espacioAnterior <= espacioFinal && grupo.height <= medidas.viewportDimension) {
      final espacio = math.max(espacioAnterior, espacioFinal + grupo.height - medidas.viewportDimension);
      final posicion = _desplazamientoRevision.position;
      final destino = math.max(posicion.minScrollExtent, posicion.maxScrollExtent - espacio);
      if (posicion.pixels < destino) posicion.jumpTo(destino);
    } else if (_focoMotivo.hasFocus) {
      final campo = _campoMotivo.currentContext;
      if (campo != null) {
        unawaited(Scrollable.ensureVisible(campo, alignmentPolicy: ScrollPositionAlignmentPolicy.keepVisibleAtEnd));
      }
    }
    return false;
  }

  // REV-02 y REV-03
  Widget _vistaRevisar(RevisionPendiente p) {
    const estiloEtiqueta = TextStyle(fontSize: 15, color: Colores.texto, fontWeight: FontWeight.w600);
    return SingleChildScrollView(
      padding: const EdgeInsets.all(_margenRevision),
      controller: _desplazamientoRevision,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text('Motivo de la consulta:', style: estiloEtiqueta),
          Text(
            '${motivoLegible(p.motivoCodigo, p.motivoTexto)} · ${p.agente} · ${hora(p.creadaEn)}',
            style: const TextStyle(fontSize: 15, color: Colores.texto),
          ),
          const SizedBox(height: 12),
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _imagen('CAPTURA', _captura),
              const SizedBox(width: 10),
              _imagen('REFERENCIA', _cargandoImagen ? null : _referencia),
            ],
          ),
          if (_ordenes.length > 1)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Text('Candidato', style: TextStyle(fontSize: 15, color: Colores.texto)),
                  BotonIcono(
                    etiqueta: 'Candidato anterior',
                    simbolo: '‹',
                    deshabilitado: _indice == 0 || _cargandoImagen,
                    alTocar: () => unawaited(_cambiarCandidato(_indice - 1)),
                    estilo: const TextStyle(fontSize: 24, color: Colores.primario),
                  ),
                  Text('${_indice + 1} de ${_ordenes.length}', style: const TextStyle(fontSize: 15, color: Colores.texto)),
                  BotonIcono(
                    etiqueta: 'Candidato siguiente',
                    simbolo: '›',
                    deshabilitado: _indice == _ordenes.length - 1 || _cargandoImagen,
                    alTocar: () => unawaited(_cambiarCandidato(_indice + 1)),
                    estilo: const TextStyle(fontSize: 24, color: Colores.primario),
                  ),
                ],
              ),
            ),
          const SizedBox(height: 16),
          const Text('Decisión *', style: estiloEtiqueta),
          const SizedBox(height: 6),
          Container(
            decoration: BoxDecoration(
              border: Border.all(
                color: _errorDecision != null ? Colores.errorBorde : Colores.borde,
                width: _errorDecision != null ? 2 : 1,
              ),
              borderRadius: BorderRadius.circular(6),
            ),
            child: Column(
              children: [
                for (final e in _decisiones.entries)
                  OpcionMotivo(
                    descripcion: e.value,
                    elegido: _decision == e.key,
                    deshabilitado: _guardando,
                    alElegir: () => setState(() {
                      _decision = e.key;
                      _errorDecision = null;
                    }),
                  ),
              ],
            ),
          ),
          if (_errorDecision != null) MensajeCampo(_errorDecision!),
          const SizedBox(height: 16),
          const EtiquetaCampo('Motivo de la decisión *', estilo: estiloEtiqueta),
          const SizedBox(height: 6),
          Column(
            key: _motivoYGuardado,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              CampoTexto(
                key: _campoMotivo,
                etiqueta: 'Motivo de la decisión *',
                controlador: _motivo,
                focusNode: _focoMotivo,
                soloLectura: _guardando,
                conError: _errorMotivo != null,
                lineas: 3,
                alCambiar: (_) {
                  if (_errorMotivo != null) setState(() => _errorMotivo = null);
                },
              ),
              if (_errorMotivo != null) MensajeCampo(_errorMotivo!),
              const SizedBox(height: 20),
              Boton(
                texto: 'Guardar decisión',
                alTocar: () => unawaited(_guardar()),
                deshabilitado: _guardando || _captura == null || _referencia == null,
              ),
            ],
          ),
          if (_guardando)
            Padding(key: _progresoGuardado, padding: const EdgeInsets.only(top: 12), child: const Espera()),
        ],
      ),
    );
  }

  // REV-04 (el ✓ confirma la acción guardada, no un resultado sobre la persona)
  Widget _vistaRegistrada(RevisionPendiente p) {
    final decidida = _decididaEn;
    return Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const ExcludeSemantics(
            child: Text('✓', textAlign: TextAlign.center, style: TextStyle(fontSize: 44, color: Colores.primario)),
          ),
          const SizedBox(height: 8),
          Semantics(
            liveRegion: true,
            child: const Text(
              'Decisión registrada',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700, color: Colores.texto),
            ),
          ),
          const SizedBox(height: 8),
          Text(
            '${numeroCorto(p.consultaId)} · ${_decisiones[_decision] ?? ''} · ${decidida == null ? '' : hora(decidida)}',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 16, color: Colores.texto),
          ),
          const SizedBox(height: 24),
          Boton(texto: 'Volver a pendientes', alTocar: () => unawaited(_cargarLista())),
        ],
      ),
    );
  }
}
