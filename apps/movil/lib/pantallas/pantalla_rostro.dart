import 'dart:async';
import 'dart:typed_data';

import 'package:material_ui/material_ui.dart';

import '../api/modelos.dart';
import '../bordes/bordes.dart';
import '../sesion/ambito.dart';
import '../sesion/controlador_sesion.dart';
import 'comunes.dart';

/// Verificar rostro, ROS-01 a ROS-09 (CONTRATO-HU-05 v1.2 §5 y §6; explicación de ML Kit a pedido
/// con el botón ⓘ, v1.7).
///
/// - El motivo va antes de la cámara: sin motivo (o "Otro" corto) la cámara no se abre.
/// - Una foto por toque de "Capturar", cámara trasera; sin video, sin galería, sin cargar fotos.
/// - La calidad se revisa en el teléfono (ML Kit) antes de enviar nada; a la API viaja solo el
///   recorte con el motivo. La foto y el recorte no se guardan en ningún lado (ADR-0008).
/// - El agente nunca ve el score ni datos del candidato. Ningún error se muestra como resultado
///   (regla 7): 503, 502, red, tiempo agotado o algo inesperado → ROS-08.

const _motivoOtro = 'otro';
const _otroMinimo = 10;
const _textoSinMotivo = 'Indique el motivo de la consulta.';
const _textoOtroCorto = 'Describa el motivo (mínimo 10 caracteres).';
const _mensajeError = 'No se pudo completar la verificación; intente nuevamente';

/// Tiempo máximo de la app para la consulta (decisión 5).
const _limiteConsulta = Duration(seconds: 15);

// Explicación de ML Kit (decisión 12), a pedido con el botón ⓘ desde la v1.7.
const _tituloExplicacion = 'Antes de capturar el rostro';
const _textoExplicacion =
    'Para revisar la calidad de la foto, la app usa ML Kit, una herramienta de Google que funciona '
    'en este teléfono. Según Google, ML Kit no le envía la foto del rostro ni los datos de la '
    'detección, pero sí le envía datos técnicos del teléfono y de uso, y un código de esta '
    'instalación.';

/// Texto de ROS-03 para cada rechazo, en el teléfono o en el servidor.
const _textoRechazoLocal = {
  CalidadRostro.sinRostro: 'No se detectó un rostro',
  CalidadRostro.variosRostros: 'Hay más de una persona en la foto',
  CalidadRostro.noDeFrente: 'Mire de frente',
  CalidadRostro.ojosCerrados: 'Abra los ojos',
  CalidadRostro.rostroPequeno: 'Acérquese más',
};
const _textoRechazoServidor = {
  'sin_rostro': 'No se detectó un rostro',
  'varios_rostros': 'Hay más de una persona en la foto',
  'borrosa': 'Imagen borrosa',
  'exposicion': 'Más luz',
};
const _textoVarios = 'Hay más de una persona en la foto';
const _notaVarios = 'Acérquese a una sola persona y repita la captura.';

enum _Vista { cargando, sinCatalogo, motivo, sinPermiso, camara, rechazo, comparando, resultado, error }

class PantallaRostro extends StatefulWidget {
  const PantallaRostro({super.key});

  @override
  State<PantallaRostro> createState() => _EstadoPantallaRostro();
}

class _EstadoPantallaRostro extends State<PantallaRostro> with WidgetsBindingObserver {
  late final ControladorSesion _sesion;
  Catalogo? _catalogo;
  _Vista _vista = _Vista.cargando;

  final _motivoTexto = TextEditingController();
  final _focoOtro = FocusNode();
  final _focoMotivo = FocusNode();
  String? _motivo;
  String? _errorMotivo;

  bool _pidiendoPermiso = false;
  bool _capturando = false;
  int _intento = 0;
  String? _rechazo;
  ResultadoRostro? _resultado;

  /// La explicación de ML Kit está abierta en ROS-02 (v1.7: solo a pedido, sin marca de "visto").
  bool _explicacion = false;
  final _focoExplicacion = FocusNode();

  @override
  void initState() {
    super.initState();
    _sesion = AmbitoSesion.leer(context);
    _sesion.registrarAtras(_atras);
    WidgetsBinding.instance.addObserver(this);
    unawaited(_cargarCatalogo());
  }

  @override
  void dispose() {
    _intento += 1; // una captura o consulta en curso ya no se usa
    WidgetsBinding.instance.removeObserver(this);
    _sesion.quitarAtras(_atras);
    _motivoTexto.dispose();
    _focoOtro.dispose();
    _focoMotivo.dispose();
    _focoExplicacion.dispose();
    super.dispose();
  }

  CamaraRostro? get _camara => AmbitoSesion.camara(context);

  void _ver(_Vista vista) {
    if (!mounted) return;
    setState(() {
      _vista = vista;
      _explicacion = false; // al volver a ROS-02 nunca aparece sola
    });
  }

  void _abrirExplicacion() {
    if (!_capturando && _vista == _Vista.camara) setState(() => _explicacion = true);
  }

  /// Al cerrar, el foco vuelve al ⓘ (revisión UX PA #31, precisión 5).
  void _cerrarExplicacion() {
    if (!mounted) return;
    setState(() => _explicacion = false);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _focoExplicacion.requestFocus();
    });
  }

  /// Al volver de los ajustes o del segundo plano (E6, E7 y decisión 14): con permiso, ROS-09
  /// pasa a ROS-02 con el mismo motivo; sin permiso, ROS-02 pasa a ROS-09.
  @override
  void didChangeAppLifecycleState(AppLifecycleState estado) {
    if (estado != AppLifecycleState.resumed) return;
    if (_vista != _Vista.sinPermiso && _vista != _Vista.camara) return;
    final camara = _camara;
    if (camara == null) return;
    unawaited(() async {
      try {
        final permiso = await camara.permisoActual();
        if (!mounted) return;
        if (_vista == _Vista.sinPermiso && permiso == PermisoCamara.concedido) _ver(_Vista.camara);
        if (_vista == _Vista.camara && permiso == PermisoCamara.denegado) _ver(_Vista.sinPermiso);
      } catch (_) {
        // se revisa de nuevo al tocar "Capturar"
      }
    }());
  }

  /// Atrás: desde la cámara, un rechazo, un error o un resultado vuelve a ROS-01; desde ROS-01 o
  /// ROS-09, al inicio. Mientras compara, no hace nada.
  /// Con la explicación de ML Kit abierta, solo la cierra y sigue en ROS-02 con el mismo motivo
  /// (v1.7; CONTRATO-HU-04 v9, decisión 7).
  bool _atras() {
    if (_vista == _Vista.camara && _explicacion) {
      _cerrarExplicacion();
      return true;
    }
    switch (_vista) {
      case _Vista.comparando:
        return true;
      case _Vista.camara:
      case _Vista.rechazo:
      case _Vista.error:
      case _Vista.resultado:
        _volverAlMotivo();
        return true;
      default:
        _sesion.mostrar(Pantalla.inicio);
        return true;
    }
  }

  Future<void> _cargarCatalogo() async {
    _ver(_Vista.cargando);
    try {
      final respuesta = await _sesion.llamarAutenticado('/v1/motivos');
      if (!mounted || respuesta == null) return;
      final catalogo = respuesta.estado == 200 ? Catalogo.desde(respuesta.cuerpo) : null;
      if (catalogo != null) {
        setState(() {
          _catalogo = catalogo;
          _vista = _Vista.motivo;
        });
        return;
      }
    } catch (_) {
      // sin red: error, nunca un formulario sin motivos
    }
    _ver(_Vista.sinCatalogo);
  }

  void _volverAlMotivo() {
    _intento += 1;
    setState(() {
      _capturando = false;
      _explicacion = false;
      _vista = _Vista.motivo;
    });
  }

  void _nuevaVerificacion() {
    _motivoTexto.clear();
    setState(() {
      _motivo = null;
      _errorMotivo = null;
      _resultado = null;
      _rechazo = null;
      _vista = _Vista.motivo;
    });
  }

  void _enfocarMotivo() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      if (_motivo == _motivoOtro) {
        _focoOtro.requestFocus();
      } else {
        _focoMotivo.requestFocus();
      }
    });
  }

  /// "Continuar a cámara": primero el motivo; después el permiso (E6 → ROS-09).
  Future<void> _continuar() async {
    String? falta;
    if (_motivo == null) {
      falta = _textoSinMotivo;
    } else if (_motivo == _motivoOtro && _motivoTexto.text.trim().length < _otroMinimo) {
      falta = _textoOtroCorto;
    }
    setState(() => _errorMotivo = falta);
    if (falta != null) {
      _enfocarMotivo();
      return;
    }
    final camara = _camara;
    if (camara == null) {
      _ver(_Vista.error);
      return;
    }
    if (_pidiendoPermiso) return;
    setState(() => _pidiendoPermiso = true);
    _Vista siguiente;
    try {
      final permiso = await camara.asegurarPermisoCamara();
      siguiente = permiso == PermisoCamara.concedido ? _Vista.camara : _Vista.sinPermiso;
    } catch (_) {
      siguiente = _Vista.error;
    }
    if (!mounted) return;
    setState(() {
      _pidiendoPermiso = false;
      _vista = siguiente;
    });
  }

  /// "Capturar": una foto, la calidad en el teléfono y, si pasa, la consulta.
  Future<void> _capturar() async {
    final camara = _camara;
    // Con la explicación abierta, "Capturar" no responde (v1.7).
    if (camara == null || _capturando || _explicacion) return;
    final actual = ++_intento;
    setState(() => _capturando = true);
    CapturaRostro captura;
    try {
      if (await camara.permisoActual() == PermisoCamara.denegado) {
        // E7: el permiso se retiró antes de capturar. No se envía ni se registra nada.
        if (!mounted || actual != _intento) return;
        setState(() {
          _capturando = false;
          _vista = _Vista.sinPermiso;
        });
        return;
      }
      captura = await camara.capturarYEvaluar();
    } catch (_) {
      if (!mounted || actual != _intento) return;
      setState(() {
        _capturando = false;
        _vista = _Vista.error; // la cámara falló: ROS-08, nunca un resultado
      });
      return;
    }
    if (!mounted || actual != _intento) return;
    final recorte = captura.recorte;
    if (captura.calidad != CalidadRostro.aceptada || recorte == null) {
      setState(() {
        _capturando = false;
        _rechazo = _textoRechazoLocal[captura.calidad] ?? _textoRechazoLocal[CalidadRostro.sinRostro];
        _vista = _Vista.rechazo;
      });
      return;
    }
    setState(() {
      _capturando = false;
      _vista = _Vista.comparando;
    });
    await _enviar(recorte, actual);
  }

  Future<void> _enviar(Uint8List recorte, int actual) async {
    final motivo = _motivo;
    if (motivo == null) {
      _volverAlMotivo();
      return;
    }
    try {
      final respuesta = await _sesion.enviarFormularioAutenticado(
        '/v1/consultas/rostro',
        campos: {
          'motivo_codigo': motivo,
          if (motivo == _motivoOtro) 'motivo_texto': _motivoTexto.text.trim(),
        },
        campoArchivo: 'captura',
        archivo: recorte,
        limite: _limiteConsulta,
      );
      if (!mounted || actual != _intento || respuesta == null) return;
      if (respuesta.estado == 200) {
        final resultado = ResultadoRostro.desde(respuesta.cuerpo);
        if (resultado != null) {
          setState(() {
            if (resultado.resultado == 'captura_rechazada') {
              _rechazo = _textoRechazoServidor[resultado.rechazoCodigo];
              _vista = _Vista.rechazo;
            } else {
              _resultado = resultado;
              _vista = _Vista.resultado;
            }
          });
          return;
        }
      }
      final mensaje = respuesta.objeto?['mensaje'];
      if (respuesta.estado == 422 && respuesta.codigo == 'MOTIVO_REQUERIDO' && mensaje is String) {
        setState(() {
          _errorMotivo = '$mensaje.';
          _vista = _Vista.motivo;
        });
        return;
      }
    } catch (_) {
      // red caída o tiempo agotado: ROS-08
    }
    if (mounted && actual == _intento) _ver(_Vista.error);
  }

  void _repetirCaptura() => _ver(_Vista.camara);

  String _textoDelMotivo(String codigo, String? texto) {
    if (codigo == _motivoOtro && texto != null && texto.isNotEmpty) return texto;
    for (final m in _catalogo?.motivos ?? const <Motivo>[]) {
      if (m.codigo == codigo) return m.descripcion;
    }
    return codigo;
  }

  // --- vistas ----------------------------------------------------------------------------------

  Widget _marco({
    required String titulo,
    required VoidCallback alVolver,
    required Widget cuerpo,
    String? paso,
  }) {
    return Scaffold(
      backgroundColor: Colores.fondo,
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const FranjaPrototipo(),
          Encabezado(titulo: titulo, alVolver: alVolver, paso: paso),
          Expanded(child: cuerpo),
        ],
      ),
    );
  }

  Widget _tarjetaAdvertencia(List<Widget> contenido) {
    return Semantics(
      liveRegion: true,
      child: Container(
        padding: const EdgeInsets.all(20),
        margin: const EdgeInsets.only(bottom: 16),
        decoration: BoxDecoration(
          color: Colores.advertencia,
          border: Border.all(color: Colores.advertenciaBorde, width: 2),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Column(children: contenido),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    void alInicio() => _sesion.mostrar(Pantalla.inicio);
    final catalogo = _catalogo;
    switch (_vista) {
      case _Vista.cargando:
        return _marco(titulo: 'Verificar rostro', alVolver: alInicio, cuerpo: const Espera());
      case _Vista.sinCatalogo:
        return _marco(
          titulo: 'Verificar rostro',
          alVolver: alInicio,
          cuerpo: _vistaSinCatalogo(alInicio),
        );
      case _Vista.motivo:
        return _marco(
          titulo: 'Verificar rostro',
          paso: '1 de 2',
          alVolver: alInicio,
          cuerpo: catalogo == null ? const Espera() : _vistaMotivo(catalogo),
        );
      case _Vista.sinPermiso:
        return _marco(titulo: 'Verificar rostro', alVolver: alInicio, cuerpo: _vistaSinPermiso(alInicio));
      case _Vista.camara:
        return _marco(
          titulo: 'Verificar rostro',
          paso: '2 de 2',
          alVolver: _volverAlMotivo,
          cuerpo: _vistaCamara(context),
        );
      case _Vista.rechazo:
        return _marco(titulo: 'Verificar rostro', alVolver: _volverAlMotivo, cuerpo: _vistaRechazo());
      case _Vista.comparando:
        return _marco(titulo: 'Verificar rostro', alVolver: () {}, cuerpo: _vistaComparando());
      case _Vista.resultado:
        final r = _resultado;
        if (r == null) {
          return _marco(titulo: 'Verificar rostro', alVolver: _volverAlMotivo, cuerpo: _vistaError());
        }
        return _marco(titulo: 'Resultado', alVolver: _volverAlMotivo, cuerpo: _vistaResultado(r));
      case _Vista.error:
        return _marco(titulo: 'Verificar rostro', alVolver: _volverAlMotivo, cuerpo: _vistaError());
    }
  }

  Widget _vistaSinCatalogo(VoidCallback alInicio) {
    return Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _tarjetaAdvertencia(const [
            ExcludeSemantics(child: Text('⚠', style: TextStyle(fontSize: 36))),
            SizedBox(height: 8),
            Text(
              'No se pudo completar la consulta; intente nuevamente',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 17, color: Colores.texto),
            ),
          ]),
          Boton(texto: 'Reintentar', alTocar: () => unawaited(_cargarCatalogo())),
          const SizedBox(height: 12),
          Boton(texto: 'Volver', variante: VarianteBoton.secundario, alTocar: alInicio),
        ],
      ),
    );
  }

  // ROS-01
  Widget _vistaMotivo(Catalogo catalogo) {
    const estiloEtiqueta = TextStyle(fontSize: 15, color: Colores.texto, fontWeight: FontWeight.w600);
    final conError = _errorMotivo != null && _motivo != _motivoOtro;
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text('Motivo de consulta *', style: estiloEtiqueta),
          const SizedBox(height: 6),
          Focus(
            focusNode: _focoMotivo,
            child: Container(
              decoration: BoxDecoration(
                border: Border.all(
                  color: conError ? Colores.errorBorde : Colores.borde,
                  width: conError ? 2 : 1,
                ),
                borderRadius: BorderRadius.circular(6),
              ),
              child: Column(
                children: [
                  for (final m in catalogo.motivos)
                    OpcionMotivo(
                      descripcion: m.descripcion,
                      elegido: _motivo == m.codigo,
                      deshabilitado: _pidiendoPermiso,
                      alElegir: () => setState(() {
                        _motivo = m.codigo;
                        _errorMotivo = null;
                      }),
                    ),
                ],
              ),
            ),
          ),
          if (_motivo == _motivoOtro) ...[
            const SizedBox(height: 16),
            const EtiquetaCampo('Describa el motivo *', estilo: estiloEtiqueta),
            const SizedBox(height: 6),
            CampoTexto(
              etiqueta: 'Describa el motivo *',
              controlador: _motivoTexto,
              focusNode: _focoOtro,
              soloLectura: _pidiendoPermiso,
              conError: _errorMotivo != null,
              pista: 'Mínimo 10 caracteres',
            ),
          ],
          if (_errorMotivo != null) MensajeCampo(_errorMotivo!),
          const SizedBox(height: 24),
          Boton(
            texto: 'Continuar a cámara',
            alTocar: () => unawaited(_continuar()),
            deshabilitado: _pidiendoPermiso,
          ),
        ],
      ),
    );
  }

  // ROS-02
  Widget _vistaCamara(BuildContext context) {
    final camara = _camara;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: ColoredBox(
            color: Colors.black,
            child: Stack(
              fit: StackFit.expand,
              children: [
                if (camara != null) camara.visorCamara(activo: true),
                // Óvalo guía: solo visual, no recorta ni detecta.
                IgnorePointer(
                  child: ExcludeSemantics(
                    child: Center(
                      child: FractionallySizedBox(
                        widthFactor: 0.55,
                        child: AspectRatio(
                          aspectRatio: 0.75,
                          child: DecoratedBox(
                            decoration: BoxDecoration(
                              border: Border.all(color: Colors.white, width: 3),
                              borderRadius: const BorderRadius.all(Radius.elliptical(200, 260)),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
                if (_explicacion)
                  // Sobre el visor, solo a pedido; tocar fuera no hace nada (v1.7).
                  TarjetaExplicacionMlkit(
                    titulo: _tituloExplicacion,
                    texto: _textoExplicacion,
                    alCerrar: _cerrarExplicacion,
                  ),
                if (_capturando)
                  IgnorePointer(
                    child: Center(
                      child: Container(
                        width: 76,
                        height: 76,
                        decoration: const BoxDecoration(color: Color(0x8C000000), shape: BoxShape.circle),
                        child: const Espera(color: Colors.white, grande: true),
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
        Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Rostro de frente, buena luz.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 16, color: Colores.texto),
              ),
              const SizedBox(height: 12),
              Row(
                children: [
                  BotonExplicacionMlkit(
                      alTocar: _abrirExplicacion,
                      deshabilitado: _capturando || _explicacion,
                      foco: _focoExplicacion,
                    ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Boton(
                      texto: 'Capturar',
                      icono: '◉',
                      alTocar: () => unawaited(_capturar()),
                      deshabilitado: _capturando || _explicacion,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }

  // ROS-03 (no muestra la foto)
  Widget _vistaRechazo() {
    final motivo = _rechazo ?? _textoRechazoLocal[CalidadRostro.sinRostro]!;
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _tarjetaAdvertencia([
            const ExcludeSemantics(child: Text('⚠', style: TextStyle(fontSize: 36))),
            const SizedBox(height: 8),
            Text(
              motivo,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w700, color: Colores.texto),
            ),
            if (motivo == _textoVarios) ...[
              const SizedBox(height: 8),
              const Text(
                _notaVarios,
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 16, color: Colores.texto),
              ),
            ],
            const SizedBox(height: 12),
            const Text(
              'La captura no se envió a comparar.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 16, color: Colores.tenue),
            ),
          ]),
          Boton(texto: 'Repetir captura', alTocar: _repetirCaptura),
        ],
      ),
    );
  }

  // ROS-04
  Widget _vistaComparando() {
    return const Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Espera(grande: true),
          SizedBox(height: 16),
          Text(
            'Comparando con la lista de prueba…',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 17, color: Colores.texto),
          ),
        ],
      ),
    );
  }

  // ROS-05, ROS-06 y ROS-07 (sin score, sin datos del candidato, sin verde)
  Widget _vistaResultado(ResultadoRostro r) {
    final Color fondo;
    final Color borde;
    final String enunciado;
    final List<String> notas;
    switch (r.resultado) {
      case 'candidato':
        fondo = Colores.ambar;
        borde = Colores.ambarBorde;
        enunciado = 'Posible coincidencia — requiere revisión';
        notas = const [
          'Esto no es una identificación. Un revisor debe validar la coincidencia.',
          'Estado: Pendiente de revisión',
        ];
      case 'no_concluyente':
        fondo = Colores.neutroAzul;
        borde = Colores.neutroAzulBorde;
        enunciado = 'No concluyente — verifique por otros medios';
        notas = const [];
      default:
        fondo = Colores.neutro;
        borde = Colores.neutroBorde;
        enunciado = 'Sin coincidencia en la lista consultada';
        notas = const ['La comparación se hizo solo contra la lista disponible.'];
    }
    const estiloDato = TextStyle(fontSize: 16, color: Colores.texto);
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Semantics(
            liveRegion: true,
            child: Container(
              padding: const EdgeInsets.all(20),
              margin: const EdgeInsets.only(bottom: 16),
              decoration: BoxDecoration(
                color: fondo,
                border: Border.all(color: borde, width: 2),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Text(
                enunciado,
                style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: Colores.texto),
              ),
            ),
          ),
          for (final n in notas) ...[
            Text(n, style: estiloDato),
            const SizedBox(height: 8),
          ],
          Text('Motivo: ${_textoDelMotivo(r.motivoCodigo, r.motivoTexto)}', style: estiloDato),
          const SizedBox(height: 6),
          Text('Consultado: ${fechaHora(r.consultadoEn)}', style: estiloDato),
          const SizedBox(height: 24),
          if (r.resultado == 'candidato') ...[
            // Variante A (HU-06 §5): la revisión la hace otro usuario; aquí solo se sigue el estado.
            Boton(
              texto: 'Ver en mis verificaciones',
              variante: VarianteBoton.secundario,
              alTocar: () => _sesion.abrirVerificacion(r.consultaId),
            ),
            const SizedBox(height: 12),
          ],
          Boton(texto: 'Nueva verificación', alTocar: _nuevaVerificacion),
        ],
      ),
    );
  }

  // ROS-08
  Widget _vistaError() {
    return Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _tarjetaAdvertencia(const [
            ExcludeSemantics(child: Text('⚠', style: TextStyle(fontSize: 36))),
            SizedBox(height: 8),
            Text(
              _mensajeError,
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 17, color: Colores.texto),
            ),
          ]),
          Boton(texto: 'Repetir captura', alTocar: _repetirCaptura),
          const SizedBox(height: 12),
          Boton(texto: 'Volver', variante: VarianteBoton.secundario, alTocar: _volverAlMotivo),
        ],
      ),
    );
  }

  // ROS-09 (E6 y E7). Sin galería ni otra vía de captura; no se envía ni se registra nada.
  Widget _vistaSinPermiso(VoidCallback alInicio) {
    final camara = _camara;
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const SizedBox(height: 24),
          const ExcludeSemantics(
            child: Text('📷', textAlign: TextAlign.center, style: TextStyle(fontSize: 40)),
          ),
          const SizedBox(height: 12),
          const Text(
            'La app no tiene permiso para usar la cámara.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: Colores.texto),
          ),
          const SizedBox(height: 8),
          const Text(
            'Sin ese permiso no se puede verificar el rostro.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 16, color: Colores.texto),
          ),
          const SizedBox(height: 8),
          const Text(
            'Para darlo: Ajustes › Aplicaciones › Movil Buscador › Permisos › Cámara.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 15, color: Colores.tenue),
          ),
          const SizedBox(height: 24),
          Boton(
            texto: 'Abrir ajustes',
            alTocar: camara == null ? null : () => unawaited(camara.abrirAjustes().catchError((Object _) {})),
            deshabilitado: camara == null,
          ),
          const SizedBox(height: 12),
          Boton(texto: 'Volver al inicio', variante: VarianteBoton.secundario, alTocar: alInicio),
        ],
      ),
    );
  }
}
