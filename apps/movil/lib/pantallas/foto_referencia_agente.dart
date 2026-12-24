import 'dart:async';
import 'dart:ui' as ui;

import 'package:material_ui/material_ui.dart';

import '../api/modelos.dart';
import '../sesion/ambito.dart';
import 'comunes.dart';

const _verFoto = 'Ver foto de referencia';
const _cargandoFoto = 'Cargando foto de referencia…';
const _rotuloFoto = 'Foto de referencia';
const _errorFoto = 'No se pudo cargar la foto de referencia; intente nuevamente';
const _limite = Duration(seconds: 15);

/// Una apertura en VER-02, ligada a la consulta y al candidato por la clave del widget.
class FotoReferenciaAgente extends StatefulWidget {
  const FotoReferenciaAgente({
    super.key,
    required this.consultaId,
    required this.candidato,
    required this.ignorarToque,
    required this.rotuloSemantico,
  });

  final String consultaId;
  final CandidatoAviso105 candidato;
  final bool Function() ignorarToque;
  final String? rotuloSemantico;

  @override
  State<FotoReferenciaAgente> createState() => _EstadoFotoReferenciaAgente();
}

class _EstadoFotoReferenciaAgente extends State<FotoReferenciaAgente> {
  final _focoFoto = FocusNode();
  final _focoBoton = FocusNode();
  ui.Image? _foto;
  bool _cargando = false;
  bool _error = false;

  @override
  void initState() {
    super.initState();
    _focoFoto.addListener(_cambioFoco);
    _focoBoton.addListener(_cambioFoco);
  }

  void _cambioFoco() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _foto?.dispose();
    _focoFoto.dispose();
    _focoBoton.dispose();
    super.dispose();
  }

  Future<ui.Image?> _leerFoto() async {
    final id = Uri.encodeComponent(widget.consultaId);
    final orden = widget.candidato.orden;
    final respuesta = await AmbitoSesion.leer(context)
        .llamarAutenticado('/v1/consultas/$id/referencia/$orden');
    final bytes = respuesta?.imagen;
    if (!mounted || respuesta?.estado != 200 || bytes == null || bytes.isEmpty) return null;
    final codec = await ui.instantiateImageCodec(bytes);
    try {
      if (!mounted) return null;
      return (await codec.getNextFrame()).image;
    } finally {
      codec.dispose();
    }
  }

  Future<void> _abrir() async {
    if (_cargando || _foto != null || widget.ignorarToque()) return;
    setState(() => _cargando = true);
    ui.Image? foto;
    var vencio = false;
    try {
      foto = await _leerFoto().then((imagen) {
        if (!vencio) return imagen;
        imagen?.dispose();
        return null;
      }).timeout(_limite, onTimeout: () {
        vencio = true;
        return null;
      });
    } catch (_) {
      // Transporte, respuesta inválida o imagen ilegible usan el mismo estado de error.
    }
    if (!mounted) {
      foto?.dispose();
      return;
    }
    setState(() {
      _foto = foto;
      _error = foto == null;
      _cargando = false;
    });
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted && !_cargando) (_foto == null ? _focoBoton : _focoFoto).requestFocus();
    });
  }

  String _conCandidato(String texto) {
    final rotulo = widget.rotuloSemantico;
    return rotulo == null ? texto : '$texto, $rotulo';
  }

  @override
  Widget build(BuildContext context) {
    final foto = _foto;
    if (foto != null) {
      return Focus(
        focusNode: _focoFoto,
        includeSemantics: false,
        child: Semantics(
          container: true,
          focusable: true,
          focused: _focoFoto.hasFocus,
          image: true,
          liveRegion: true,
          label: '${_conCandidato(_rotuloFoto)}, código de requisitoria ${widget.candidato.codigoRequisitoria}',
          excludeSemantics: true,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(_rotuloFoto, style: TextStyle(fontSize: 16, color: Colores.texto)),
              const SizedBox(height: 4),
              DecoratedBox(
                position: DecorationPosition.foreground,
                decoration: BoxDecoration(border: Border.all(color: Colores.borde)),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxHeight: 360),
                  child: RawImage(image: foto, fit: BoxFit.contain),
                ),
              ),
            ],
          ),
        ),
      );
    }

    final texto = _cargando ? _cargandoFoto : (_error ? 'Reintentar' : _verFoto);
    final etiqueta = _error && !_cargando ? 'Reintentar, foto de referencia' : texto;
    void alTocar() => unawaited(_abrir());
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_error)
          Semantics(
            key: ValueKey(_cargando),
            liveRegion: !_cargando,
            child: Container(
              padding: const EdgeInsets.all(14),
              margin: const EdgeInsets.only(bottom: 12),
              decoration: BoxDecoration(
                color: Colores.neutro,
                border: Border.all(color: Colores.neutroBorde),
                borderRadius: BorderRadius.circular(8),
              ),
              child: const Text(
                _errorFoto,
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 16, color: Colores.texto),
              ),
            ),
          ),
        Semantics(
          label: _conCandidato(etiqueta),
          liveRegion: _cargando,
          button: true,
          enabled: !_cargando,
          focusable: !_cargando,
          focused: _focoBoton.hasFocus,
          excludeSemantics: true,
          onTap: _cargando ? null : alTocar,
          child: Boton(
            texto: texto,
            textoReserva: _cargandoFoto,
            variante: VarianteBoton.secundario,
            alTocar: alTocar,
            deshabilitado: _cargando,
            colorTextoDeshabilitado: Colores.tenue,
            focusNode: _focoBoton,
          ),
        ),
      ],
    );
  }
}
