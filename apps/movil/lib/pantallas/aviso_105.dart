import 'dart:async';

import 'package:clock/clock.dart';
import 'package:flutter/semantics.dart';
import 'package:material_ui/material_ui.dart';

import '../api/modelos.dart';
import '../bordes/bordes.dart';
import '../sesion/ambito.dart';
import '../sesion/controlador_sesion.dart';
import 'comunes.dart';
import 'foto_referencia_agente.dart';

/// Aviso simulado al 105 (HU-09, CONTRATO-HU-09 §3; ADR-0016; wireframes HU-09).
///
/// - [SeccionAviso105] va dentro de PLA-05 y de VER-02 confirmada: pide `GET …/aviso-105` y
///   muestra el botón, el botón desactivado con la hora del aviso, nada (no habilitada) o el bloque
///   de error (A13). Al pulsar pide el permiso de ubicación (a lo sumo una vez por consulta) y abre
///   AVI-01.
/// - [PantallaAviso105] es AVI-01 (vista previa), AVI-02 (registrado) y AVI-03 (no se pudo).
/// - **Nada automático**: el aviso solo se registra con "Registrar aviso simulado". La vista previa,
///   "Cancelar", "✕" y Atrás no registran nada.
/// - Las coordenadas viven solo en el estado de AVI-01: no se guardan, no se escriben en logs y no
///   viajan a la API (A14). La API solo recibe `ubicacion_disponible`.
/// - No se llama, envía ni contacta nada fuera de la API.

const textoBotonAviso = 'Avisar al 105 (simulado)';
const _textoErrorVista = 'No se pudo preparar el aviso simulado al 105; intente nuevamente';
const _textoErrorVerificacion =
    'No se pudieron cargar los datos de la persona ni el aviso simulado al 105; intente nuevamente';
const _textoNoRegistrado = 'No se pudo registrar el aviso simulado; intente nuevamente.';
const _sinUbicacion = 'Ubicación no disponible.';
const _sinPermiso = 'Ubicación no disponible: la app no tiene permiso de ubicación.';

/// Tiempo máximo de la lectura de ubicación (ADR-0016 punto 2, provisional; decisión 5).
const tiempoMaximoUbicacion = Duration(seconds: 10);

/// Tiempo máximo del GET y del POST del aviso (A19): el GET va a A13 y el POST a A12.
const _limite = Duration(seconds: 15);

String _ruta(String consultaId) => '/v1/consultas/${Uri.encodeComponent(consultaId)}/aviso-105';

String _dos(int n) => n.toString().padLeft(2, '0');

/// Número corto de la consulta en el mensaje: "C-…" para placa y "V-…" para rostro (wireframes).
String numeroAviso(VistaAviso105 vista) {
  final corto = numeroCorto(vista.consultaId);
  return vista.tipo == 'placa' ? 'C-${corto.substring(2)}' : corto;
}

// --- botón en el resultado (PLA-05, VER-02) -------------------------------------------------------

enum _EstadoSeccion { cargando, error, oculto, boton, registrado }

/// El botón "Avisar al 105 (simulado)" de PLA-05 y VER-02 (A1, A3, A13).
///
/// [consultaId] null = la respuesta no trajo el id: bloque de error (nunca se oculta en silencio).
class SeccionAviso105 extends StatefulWidget {
  const SeccionAviso105({
    super.key,
    required this.consultaId,
    required this.alAbrir,
    this.consultaAutomatica = false,
    this.mostrarReferencias = false,
  });

  final String? consultaId;
  final bool consultaAutomatica;
  final bool mostrarReferencias;

  /// Abre AVI-01 con la vista previa y el permiso ya resuelto (null = sin borde de ubicación o el
  /// sistema no respondió).
  final void Function(VistaAviso105 vista, PermisoUbicacion? permiso) alAbrir;

  @override
  State<SeccionAviso105> createState() => _EstadoSeccionAviso105();
}

class _EstadoSeccionAviso105 extends State<SeccionAviso105> {
  late final ControladorSesion _sesion;
  _EstadoSeccion _estado = _EstadoSeccion.cargando;
  VistaAviso105? _vista;
  bool _pidiendoPermiso = false;
  Timer? _pausaRecuperacion;
  bool _ignorarToques = false;

  bool _toquesEnPausa() => _ignorarToques;

  /// A13 (v1.2): "Reintentar" en curso ("Comprobando…", botón desactivado).
  bool _reintentando = false;

  /// A13 (v1.2): el bloque se anuncia (`liveRegion`) solo si un "Reintentar" vuelve a fallar.
  bool _anunciarError = false;

  /// A13 (v1.2): si el reintento sale bien, el foco pasa al botón "Avisar al 105 (simulado)".
  final _focoBoton = FocusNode(debugLabel: 'aviso-105');

  @override
  void initState() {
    super.initState();
    _sesion = AmbitoSesion.leer(context);
    unawaited(_cargar());
  }

  @override
  void dispose() {
    _pausaRecuperacion?.cancel();
    _focoBoton.dispose();
    super.dispose();
  }

  void _poner(_EstadoSeccion estado, [VistaAviso105? vista]) {
    if (!mounted) return;
    setState(() {
      _estado = estado;
      _vista = vista;
    });
  }

  /// GET de la vista previa (A1, A13). Cualquier falla es un error, nunca "sin botón".
  Future<void> _cargar({bool reintento = false}) async {
    final id = widget.consultaId;
    if (reintento) {
      if (_reintentando) return;
      setState(() => _reintentando = true); // el bloque se queda, con "Comprobando…"
    } else {
      _poner(_EstadoSeccion.cargando);
    }
    VistaAviso105? vista;
    if (id != null) {
      try {
        final ruta = _ruta(id);
        final r = widget.consultaAutomatica && !reintento
            ? await _sesion.cargarVistaPreviaAutomatica(ruta, _limite)
            : await _sesion.llamarAutenticado(ruta).timeout(_limite);
        if (!mounted || r == null) return;
        final leida = r.estado == 200 ? VistaAviso105.desde(r.cuerpo) : null;
        if (leida != null && leida.consultaId == id &&
            (!widget.mostrarReferencias || _referenciasValidas(leida))) {
          vista = leida;
        }
      } catch (_) {
        // red caída o tiempo agotado: error (A13, A19)
      }
    }
    if (!mounted) return;
    if (vista == null) {
      setState(() {
        _reintentando = false;
        _anunciarError = reintento;
        _estado = _EstadoSeccion.error;
        _vista = null;
      });
      return;
    }
    final estado = vista.registradoEn != null
        ? _EstadoSeccion.registrado
        : (vista.habilitado ? _EstadoSeccion.boton : _EstadoSeccion.oculto);
    setState(() {
      _reintentando = false;
      _anunciarError = false;
      _estado = estado;
      _vista = vista;
    });
    if (reintento) {
      // La pausa empieza cuando se presentan los botones recuperados en VER-02.
      _ignorarToques = widget.mostrarReferencias;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted) return;
        if (_ignorarToques) {
          _pausaRecuperacion = Timer(const Duration(milliseconds: 500), () => _ignorarToques = false);
        }
        if (estado == _EstadoSeccion.boton) _focoBoton.requestFocus();
      });
    }
  }

  bool _referenciasValidas(VistaAviso105 vista) {
    final candidatos = vista.candidatos;
    return vista.tipo == 'rostro' &&
        candidatos != null &&
        candidatos.map((c) => c.orden).toSet().length == candidatos.length;
  }

  /// A4 y A6: el permiso se pide solo al pulsar y a lo sumo una vez por consulta.
  Future<void> _alPulsar() async {
    final vista = _vista;
    if (vista == null || _pidiendoPermiso || _toquesEnPausa()) return;
    final ubicacion = AmbitoSesion.ubicacionAviso(context);
    PermisoUbicacion? permiso;
    if (ubicacion != null) {
      final memoria = _sesion.permisosUbicacionPorConsulta;
      if (memoria.containsKey(vista.consultaId)) {
        permiso = memoria[vista.consultaId];
      } else {
        setState(() => _pidiendoPermiso = true);
        try {
          permiso = await ubicacion.asegurarPermisoUbicacion();
        } catch (_) {
          permiso = null; // el sistema no respondió: "Ubicación no disponible."
        }
        memoria[vista.consultaId] = permiso;
        if (!mounted) return;
        setState(() => _pidiendoPermiso = false);
      }
    }
    if (!mounted) return;
    widget.alAbrir(vista, permiso);
  }

  @override
  Widget build(BuildContext context) {
    final aviso = _accionAviso();
    final candidatos = widget.mostrarReferencias ? _vista?.candidatos : null;
    if (candidatos == null) return aviso;
    final varios = candidatos.length > 1;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (varios)
          const Text(
            'Hay varias posibles coincidencias. El revisor no señaló cuál.',
            style: TextStyle(fontSize: 16, color: Colores.texto),
          ),
        for (final (i, candidato) in candidatos.indexed)
          _BloqueCandidato(
            candidato: candidato,
            rotulo: varios ? 'Candidato ${i + 1} de ${candidatos.length}' : null,
            pie: FotoReferenciaAgente(
              key: ValueKey((_vista!.consultaId, candidato.orden, candidato.codigoRequisitoria, candidato.nombre)),
              consultaId: _vista!.consultaId,
              candidato: candidato,
              ignorarToque: _toquesEnPausa,
              rotuloSemantico: varios ? 'candidato ${i + 1} de ${candidatos.length}' : null,
            ),
          ),
        const SizedBox(height: 16),
        aviso,
      ],
    );
  }

  Widget _accionAviso() {
    switch (_estado) {
      case _EstadoSeccion.cargando:
        return const Padding(padding: EdgeInsets.symmetric(vertical: 8), child: Espera());
      case _EstadoSeccion.oculto:
        return const SizedBox.shrink();
      case _EstadoSeccion.error:
        return _BloqueErrorVista(
          mensaje: widget.mostrarReferencias ? _textoErrorVerificacion : _textoErrorVista,
          anunciar: _anunciarError,
          reintentando: _reintentando,
          alReintentar: () => unawaited(_cargar(reintento: true)),
        );
      case _EstadoSeccion.registrado:
        return Boton(
          texto: 'Aviso simulado registrado · ${hora(_vista!.registradoEn!)}',
          variante: VarianteBoton.secundario,
          deshabilitado: true,
          colorTextoDeshabilitado: Colores.tenue, // contraste legible (revisión UX, M-5)
        );
      case _EstadoSeccion.boton:
        return Boton(
          texto: textoBotonAviso,
          variante: VarianteBoton.secundario,
          deshabilitado: _pidiendoPermiso,
          focusNode: _focoBoton,
          alTocar: () => unawaited(_alPulsar()),
        );
    }
  }
}

/// A13 (CONTRATO-HU-09 v1.2): en lugar del botón, el bloque gris con "Reintentar". El resultado de
/// la consulta se sigue viendo igual.
class _BloqueErrorVista extends StatelessWidget {
  const _BloqueErrorVista({
    required this.mensaje,
    required this.anunciar,
    required this.reintentando,
    required this.alReintentar,
  });

  /// `liveRegion` solo si un "Reintentar" volvió a fallar; en la carga inicial, no.
  final bool anunciar;
  final String mensaje;
  final bool reintentando;
  final VoidCallback alReintentar;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Semantics(
          liveRegion: anunciar,
          child: Container(
            padding: const EdgeInsets.all(14),
            margin: const EdgeInsets.only(bottom: 12),
            decoration: BoxDecoration(
              color: Colores.neutro,
              border: Border.all(color: Colores.neutroBorde),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(
              mensaje,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 16, color: Colores.texto),
            ),
          ),
        ),
        if (reintentando)
          Semantics(
            liveRegion: true,
            child: const Padding(
              padding: EdgeInsets.only(bottom: 8),
              child: Text(
                'Comprobando…',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 16, color: Colores.texto),
              ),
            ),
          ),
        Semantics(
          label: 'Reintentar, aviso al 105 (simulado)',
          button: true,
          enabled: !reintentando,
          excludeSemantics: true,
          onTap: reintentando ? null : alReintentar,
          child: ConstrainedBox(
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            child: Boton(
              texto: 'Reintentar',
              variante: VarianteBoton.secundario,
              deshabilitado: reintentando,
              alTocar: alReintentar,
            ),
          ),
        ),
      ],
    );
  }
}

// --- AVI-01, AVI-02, AVI-03 -----------------------------------------------------------------------

enum _Paso { vistaPrevia, registrando, registrado, fallo }

enum _Ubicacion { leyendo, lectura, noDisponible, sinPermiso }

class PantallaAviso105 extends StatefulWidget {
  const PantallaAviso105({
    super.key,
    required this.vista,
    required this.permiso,
    required this.alVolver,
  });

  final VistaAviso105 vista;
  final PermisoUbicacion? permiso;

  /// Vuelve al resultado (PLA-05 o VER-02), que vuelve a pedir la vista previa.
  final VoidCallback alVolver;

  @override
  State<PantallaAviso105> createState() => _EstadoPantallaAviso105();
}

class _EstadoPantallaAviso105 extends State<PantallaAviso105> {
  late final ControladorSesion _sesion;
  _Paso _paso = _Paso.vistaPrevia;
  _Ubicacion _ubicacion = _Ubicacion.leyendo;

  /// La lectura vive solo aquí, en memoria, mientras AVI-01 está en pantalla (A14).
  LecturaUbicacion? _lectura;

  /// Fecha y hora del mensaje: cuando se abre la vista previa.
  late final DateTime _abierta;
  String? _registradoEn;
  bool _ubicacionDisponibleEnviada = false;

  @override
  void initState() {
    super.initState();
    _sesion = AmbitoSesion.leer(context);
    _sesion.registrarAtras(_atras);
    _abierta = clock.now();
    final ubicacion = AmbitoSesion.ubicacionAviso(context);
    if (ubicacion == null || widget.permiso == null) {
      _ubicacion = _Ubicacion.noDisponible;
    } else if (widget.permiso == PermisoUbicacion.denegado) {
      _ubicacion = _Ubicacion.sinPermiso;
    } else {
      unawaited(_leer(ubicacion));
    }
  }

  @override
  void dispose() {
    _sesion.quitarAtras(_atras);
    _lectura = null;
    super.dispose();
  }

  /// A9: Atrás en AVI-01 (y en AVI-02/AVI-03) vuelve al resultado. Mientras registra, nada.
  bool _atras() {
    if (_paso != _Paso.registrando) widget.alVolver();
    return true;
  }

  /// A5 y A7: UNA lectura por apertura, con tiempo máximo. Una excepción cuenta como null.
  Future<void> _leer(UbicacionAviso ubicacion) async {
    LecturaUbicacion? lectura;
    try {
      lectura = await ubicacion
          .leerUnaVez(tiempoMaximo: tiempoMaximoUbicacion)
          .timeout(tiempoMaximoUbicacion, onTimeout: () => null);
    } catch (_) {
      lectura = null;
    }
    if (!mounted) return;
    setState(() {
      _lectura = lectura;
      _ubicacion = lectura == null ? _Ubicacion.noDisponible : _Ubicacion.lectura;
    });
  }

  Future<void> _registrar() async {
    if (_paso == _Paso.registrando || _ubicacion == _Ubicacion.leyendo) return;
    final disponible = _paso == _Paso.fallo ? _ubicacionDisponibleEnviada : _lectura != null;
    _ubicacionDisponibleEnviada = disponible;
    setState(() => _paso = _Paso.registrando);
    try {
      final r = await _sesion
          .llamarAutenticado(
            _ruta(widget.vista.consultaId),
            metodo: 'POST',
            cuerpo: {'ubicacion_disponible': disponible},
          )
          .timeout(_limite);
      if (!mounted || r == null) return;
      if (r.estado == 201) {
        final registro = RegistroAviso105.desde(r.cuerpo);
        if (registro != null) {
          setState(() {
            _lectura = null;
            _registradoEn = registro.registradoEn;
            _paso = _Paso.registrado;
          });
          return;
        }
      }
      // A11: ya tiene aviso → el resultado lo muestra como A3 (no es un error).
      // AVISO_NO_HABILITADO: la consulta ya no permite el aviso → el resultado, sin botón.
      if (r.estado == 409 &&
          (r.codigo == 'AVISO_YA_REGISTRADO' || r.codigo == 'AVISO_NO_HABILITADO')) {
        widget.alVolver();
        return;
      }
    } catch (_) {
      // sin red o tiempo agotado: AVI-03
    }
    if (!mounted) return;
    setState(() {
      _lectura = null; // AVI-03: las coordenadas ya no se muestran (A14)
      _paso = _Paso.fallo;
    });
  }

  @override
  Widget build(BuildContext context) {
    final contenido = switch (_paso) {
      _Paso.vistaPrevia || _Paso.registrando => _vistaPrevia(),
      _Paso.registrado => _registrado(),
      _Paso.fallo => _fallo(),
    };
    return Scaffold(
      backgroundColor: Colores.fondo,
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const FranjaPrototipo(),
          _EncabezadoAviso(
            alCerrar: _paso == _Paso.registrando ? null : widget.alVolver,
          ),
          Expanded(child: contenido),
        ],
      ),
    );
  }

  // AVI-01
  Widget _vistaPrevia() {
    final registrando = _paso == _Paso.registrando;
    final v = widget.vista;
    const estilo = TextStyle(fontSize: 16, color: Colores.texto);
    const estiloFuerte = TextStyle(fontSize: 16, color: Colores.texto, fontWeight: FontWeight.w700);
    final candidatos = v.candidatos ?? const <CandidatoAviso105>[];
    return SingleChildScrollView(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const _TarjetaSimulacion(),
          const SizedBox(height: 16),
          const Text('Mensaje que se enviaría', style: estiloFuerte),
          const SizedBox(height: 8),
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              border: Border.all(color: Colores.borde),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Ubicación del dispositivo', style: estiloFuerte),
                const SizedBox(height: 4),
                ..._bloqueUbicacion(estilo),
                const SizedBox(height: 12),
                if (v.tipo == 'placa' && v.placa != null) Text('Placa: ${v.placa}', style: estilo),
                if (v.tipo == 'rostro') ...[
                  const Text('Posible coincidencia — requiere revisión', style: estiloFuerte),
                  for (final (i, c) in candidatos.indexed)
                    _BloqueCandidato(
                      candidato: c,
                      rotulo: candidatos.length > 1 ? 'Candidato ${i + 1} de ${candidatos.length}' : null,
                    ),
                ],
                const SizedBox(height: 8),
                Text('ID de la consulta: ${numeroAviso(v)}', style: estilo),
                Text(
                  'Fecha y hora: ${_dos(_abierta.day)}/${_dos(_abierta.month)} '
                  '${_dos(_abierta.hour)}:${_dos(_abierta.minute)}',
                  style: estilo,
                ),
                const SizedBox(height: 8),
                const Text('No incluye fotos.', style: estilo),
              ],
            ),
          ),
          const SizedBox(height: 24),
          Boton(
            texto: 'Registrar aviso simulado',
            deshabilitado: registrando || _ubicacion == _Ubicacion.leyendo,
            alTocar: () => unawaited(_registrar()),
          ),
          const SizedBox(height: 12),
          Boton(
            texto: 'Cancelar',
            variante: VarianteBoton.secundario,
            deshabilitado: registrando,
            alTocar: widget.alVolver,
          ),
          if (registrando) const Padding(padding: EdgeInsets.only(top: 16), child: Espera()),
        ],
      ),
    );
  }

  List<Widget> _bloqueUbicacion(TextStyle estilo) {
    switch (_ubicacion) {
      case _Ubicacion.leyendo:
        return [Semantics(liveRegion: true, child: Text('Obteniendo ubicación…', style: estilo))];
      case _Ubicacion.sinPermiso:
        return [Text(_sinPermiso, style: estilo)];
      case _Ubicacion.noDisponible:
        return [Text(_sinUbicacion, style: estilo)];
      case _Ubicacion.lectura:
        final l = _lectura!;
        final h = l.hora.toLocal();
        return [
          Text('${l.latitud.toStringAsFixed(5)}, ${l.longitud.toStringAsFixed(5)}', style: estilo),
          Text('(± ${l.precisionM.round()} m) · ${_dos(h.hour)}:${_dos(h.minute)}', style: estilo),
        ];
    }
  }

  // AVI-02
  Widget _registrado() {
    final registrado = _registradoEn!;
    return _Desenlace(
      simbolo: '✓',
      titulo: 'Aviso simulado registrado',
      texto: 'No se envió nada a ninguna central. Quedó en la bitácora.',
      detalle: '${numeroAviso(widget.vista)} · ${hora(registrado)}',
      fondo: Colores.info,
      borde: Colores.infoBorde,
      botones: [Boton(texto: 'Volver al resultado', alTocar: widget.alVolver)],
    );
  }

  // AVI-03 (gris): nunca dice que se registró.
  Widget _fallo() {
    return _Desenlace(
      simbolo: '⚠',
      titulo: null,
      texto: _textoNoRegistrado,
      fondo: Colores.neutro,
      borde: Colores.neutroBorde,
      botones: [
        Boton(texto: 'Reintentar', alTocar: () => unawaited(_registrar())),
        const SizedBox(height: 12),
        Boton(texto: 'Volver', variante: VarianteBoton.secundario, alTocar: widget.alVolver),
      ],
    );
  }
}

/// "✕  Aviso al 105 (simulado)": el ✕ a la izquierda (wireframe AVI-01). El título igual es lo
/// primero que se lee (A15): orden de lectura título → ✕.
class _EncabezadoAviso extends StatelessWidget {
  const _EncabezadoAviso({required this.alCerrar});

  final VoidCallback? alCerrar;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(8),
      decoration: const BoxDecoration(border: Border(bottom: BorderSide(color: Colores.borde))),
      child: Semantics(
        container: true,
        explicitChildNodes: true,
        child: Row(
          children: [
            Semantics(
              sortKey: const OrdinalSortKey(1),
              child: BotonIcono(
                etiqueta: 'Cerrar',
                simbolo: '✕',
                deshabilitado: alCerrar == null,
                alTocar: alCerrar ?? () {},
                estilo: const TextStyle(fontSize: 22, color: Colores.primario),
              ),
            ),
            Expanded(
              child: Semantics(
                sortKey: const OrdinalSortKey(0),
                header: true,
                child: const Padding(
                  padding: EdgeInsets.only(left: 4),
                  child: Text(
                    'Aviso al 105 (simulado)',
                    style: TextStyle(fontSize: 19, fontWeight: FontWeight.w700, color: Colores.texto),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Tarjeta informativa "SIMULACIÓN" (azul, sin rojo ni sirena), antes del mensaje (A8, A15).
class _TarjetaSimulacion extends StatelessWidget {
  const _TarjetaSimulacion();

  @override
  Widget build(BuildContext context) {
    return Semantics(
      container: true,
      child: Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: Colores.info,
          border: Border.all(color: Colores.infoBorde),
          borderRadius: BorderRadius.circular(8),
        ),
        child: const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                ExcludeSemantics(child: Text('ⓘ ', style: TextStyle(fontSize: 17, color: Colores.primario))),
                Text(
                  'SIMULACIÓN',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: Colores.primario),
                ),
              ],
            ),
            SizedBox(height: 6),
            Text(
              'Esto no llama ni envía nada al 105 ni a ninguna central. Solo se muestra en este celular.',
              style: TextStyle(fontSize: 16, color: Colores.texto),
            ),
          ],
        ),
      ),
    );
  }
}

class _BloqueCandidato extends StatelessWidget {
  const _BloqueCandidato({required this.candidato, required this.rotulo, this.pie});

  final CandidatoAviso105 candidato;
  final String? rotulo;
  final Widget? pie;

  @override
  Widget build(BuildContext context) {
    const estilo = TextStyle(fontSize: 16, color: Colores.texto);
    return Container(
      margin: const EdgeInsets.only(top: 8),
      padding: const EdgeInsets.only(left: 10),
      decoration: const BoxDecoration(border: Border(left: BorderSide(color: Colores.borde, width: 3))),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (rotulo != null)
            Text(rotulo!, style: const TextStyle(fontSize: 15, color: Colores.tenue, fontWeight: FontWeight.w700)),
          Text('Código de requisitoria: ${candidato.codigoRequisitoria}', style: estilo),
          Text('Persona: ${candidato.nombre}', style: estilo),
          if (pie != null) ...[
            const SizedBox(height: 8),
            SizedBox(width: double.infinity, child: pie),
          ],
        ],
      ),
    );
  }
}

/// AVI-02 y AVI-03.
class _Desenlace extends StatelessWidget {
  const _Desenlace({
    required this.simbolo,
    required this.titulo,
    required this.texto,
    required this.fondo,
    required this.borde,
    required this.botones,
    this.detalle,
  });

  final String simbolo;
  final String? titulo;
  final String texto;
  final String? detalle;
  final Color fondo;
  final Color borde;
  final List<Widget> botones;

  @override
  Widget build(BuildContext context) {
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
              child: Column(
                children: [
                  ExcludeSemantics(child: Text(simbolo, style: const TextStyle(fontSize: 36))),
                  const SizedBox(height: 8),
                  if (titulo != null) ...[
                    Text(
                      titulo!,
                      textAlign: TextAlign.center,
                      style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w700, color: Colores.texto),
                    ),
                    const SizedBox(height: 8),
                  ],
                  Text(texto, textAlign: TextAlign.center, style: const TextStyle(fontSize: 17, color: Colores.texto)),
                  if (detalle != null) ...[
                    const SizedBox(height: 8),
                    Text(detalle!, style: const TextStyle(fontSize: 16, color: Colores.tenue)),
                  ],
                ],
              ),
            ),
          ),
          ...botones,
        ],
      ),
    );
  }
}
