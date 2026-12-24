import 'dart:async';
import 'dart:math' as math;

import 'package:clock/clock.dart';
import 'package:flutter/foundation.dart';

import '../api/cliente_api.dart';
import '../api/modelos.dart';
import '../bordes/bordes.dart';
import 'novedades.dart';

/// Pantalla que muestra la app. 'placa' = PLA-01 a PLA-08 y OCR-01 a OCR-04 (HU-03, HU-04);
/// 'rostro' = ROS-01 a ROS-09 (HU-05); 'bitacora' = BIT-01 y BIT-02 (HU-07).
/// 'revision' = REV-01 a REV-04 y 'verificaciones' = VER-01 y VER-02 (HU-06).
enum Pantalla { cargando, login, inicio, sinPermiso, placa, rostro, revision, verificaciones, bitacora }

/// Aviso que muestra el login al volver (AUTH-03) o al fallar (AUTH-02, AUTH-04, otro error).
enum TipoAviso { vacios, inactividad, credenciales, bloqueo, error }

class Aviso {
  const Aviso(this.tipo, {this.hasta});
  final TipoAviso tipo;

  /// `bloqueado_hasta` (ISO) de AUTH-04.
  final String? hasta;
}

class _Sesion {
  _Sesion({
    required this.tokenAcceso,
    required this.tokenRenovacion,
    required this.venceAcceso,
    required this.inactividadMs,
    required this.ultimaInteraccion,
    required this.ultimoContacto,
  });

  String tokenAcceso;
  String tokenRenovacion;

  /// ms epoch en que vence el token de acceso.
  int venceAcceso;
  int inactividadMs;
  int ultimaInteraccion;
  int ultimoContacto;
  int? ultimaEscritura;

  int get margenServidor => math.min(60000, inactividadMs ~/ 3);
}

/// Claves internas del almacenamiento seguro (ADR-0013). Nada más se guarda en el dispositivo.
const _claveAcceso = 'sesion.token_acceso';
const _claveRenovacion = 'sesion.token_renovacion';

/// Ciclo de la sesión en la app (CONTRATO-HU-01 §4, ADR-0011, ADR-0013) y estado mínimo en
/// memoria (perfil y pantalla). Uno por montaje de `MovilBuscadorApp`.
///
/// - Inactividad: un temporizador de `inactividad_s` (lo da la API, no está fijo en el código)
///   se reinicia con cada interacción. Al vencer, o ante un 401 SESION_VENCIDA, se cierra la
///   sesión con el aviso de AUTH-03.
/// - Renovación: mientras haya interacción, se renueva el token antes de que venza y con la
///   frecuencia suficiente para que el servidor no vea la sesión inactiva.
/// - Cierre: se borran el almacenamiento seguro, el estado y los tokens en memoria; el
///   temporizador se cancela y ninguna respuesta pendiente de la sesión anterior se usa.
class ControladorSesion extends ChangeNotifier {
  ControladorSesion(this._api, this._almacen, {this.intervaloNovedades, this.vibrar});

  final ClienteApi _api;
  final AlmacenSeguro _almacen;
  final Duration? intervaloNovedades;
  final Future<void> Function()? vibrar;

  // --- estado visible --------------------------------------------------------------------------

  Pantalla _pantalla = Pantalla.cargando;
  Perfil? _perfil;
  Aviso? _aviso;
  int _generacionLogin = 0;

  Pantalla get pantalla => _pantalla;
  Perfil? get perfil => _perfil;
  Aviso? get aviso => _aviso;

  /// Cambia en cada cierre de sesión: el login se vuelve a montar vacío.
  int get generacionLogin => _generacionLogin;

  // La explicación de ML Kit de OCR-01 y ROS-02 es a pedido y no deja ninguna marca de "visto"
  // (CONTRATO-HU-04 v9 §3, CONTRATO-HU-05 v1.7 §6): vive solo en el estado de cada pantalla.

  // --- estado interno --------------------------------------------------------------------------

  _Sesion? _sesion;
  int _generacion = 0;
  Timer? _temporizador;
  Timer? _actividadPendiente;
  Future<RespuestaApi?>? _renovacionHumana;
  Future<RespuestaApi?>? _renovacionAutomatica;
  bool _desechado = false;
  final List<bool Function()> _manejadoresAtras = [];

  int get _ahora => clock.now().millisecondsSinceEpoch;

  void _avisar() {
    if (!_desechado) notifyListeners();
  }

  @override
  void dispose() {
    _desechado = true;
    _generacion += 1;
    _cancelarTemporizador();
    _cancelarActividadPendiente();
    _detenerNovedades();
    _sesion = null;
    _manejadoresAtras.clear();
    super.dispose();
  }

  // --- navegación ------------------------------------------------------------------------------

  void mostrar(Pantalla pantalla) {
    if (pantalla == Pantalla.revision) _novedades.cerrarAvisoRevisor();
    _pantalla = pantalla;
    _avisar();
  }

  void avisar(Aviso? aviso) {
    _aviso = aviso;
    _avisar();
  }

  /// VER-02 de una consulta al abrir "Mis verificaciones" desde ROS-05 (HU-06 §5). Se usa una vez.
  String? _verificacionPedida;
  int _aperturaVerificacion = 0;
  int get aperturaVerificacion => _aperturaVerificacion;

  void abrirVerificacion(String consultaId) {
    _verificacionPedida = consultaId;
    _aperturaVerificacion += 1;
    mostrar(Pantalla.verificaciones);
  }

  String? tomarVerificacionPedida() {
    final pedida = _verificacionPedida;
    _verificacionPedida = null;
    return pedida;
  }

  /// Permiso de ubicación ya pedido por consulta (HU-09 A6: a lo sumo una vez por consulta). Solo en
  /// memoria de este montaje. Valor null = el sistema no respondió (cuenta como pedido).
  final Map<String, PermisoUbicacion?> permisosUbicacionPorConsulta = {};

  void _entrar(Perfil perfil) {
    _perfil = perfil;
    _aviso = null;
    _pantalla = Pantalla.inicio;
    _avisar();
    _iniciarNovedades();
  }

  /// Las pantallas con "atrás" propio lo registran (como `BackHandler` en Expo).
  void registrarAtras(bool Function() manejador) => _manejadoresAtras.add(manejador);

  void quitarAtras(bool Function() manejador) => _manejadoresAtras.remove(manejador);

  /// "Atrás" del sistema. true = la app lo manejó; false = lo maneja el sistema (no hay pantalla
  /// anterior a la que volver).
  bool atras() {
    for (final manejador in _manejadoresAtras.reversed.toList()) {
      if (manejador()) return true;
    }
    if (_pantalla == Pantalla.sinPermiso && _perfil != null) {
      mostrar(Pantalla.inicio);
      return true;
    }
    return false;
  }

  // --- temporizador de inactividad -------------------------------------------------------------

  void _cancelarTemporizador() {
    _temporizador?.cancel();
    _temporizador = null;
  }

  void _cancelarActividadPendiente() {
    _actividadPendiente?.cancel();
    _actividadPendiente = null;
  }

  void _programarInactividad() {
    _cancelarTemporizador();
    final sesion = _sesion;
    if (sesion == null) return;
    final restante = sesion.ultimaInteraccion + sesion.inactividadMs - _ahora;
    final actual = _generacion;
    _temporizador = Timer(Duration(milliseconds: math.max(0, restante)), () {
      if (actual == _generacion) unawaited(cerrarSesion(const Aviso(TipoAviso.inactividad)));
    });
  }

  void _abrir(RespuestaSesion datos) {
    final ahora = _ahora;
    _sesion = _Sesion(
      tokenAcceso: datos.tokenAcceso,
      tokenRenovacion: datos.tokenRenovacion,
      venceAcceso: ahora + datos.expiraEn * 1000,
      inactividadMs: datos.inactividadS * 1000,
      ultimaInteraccion: ahora,
      ultimoContacto: ahora,
    );
    _programarInactividad();
  }

  /// Cola del almacenamiento seguro: cada escritura o borrado empieza cuando terminó el anterior,
  /// en el orden en que se pidieron. Así un borrado pedido al cerrar la sesión siempre corre
  /// después de una escritura que ya estaba en curso (R8, HU-01 AUTH-03).
  Future<void> _colaAlmacen = Future<void>.value();

  Future<void> _enCola(Future<void> Function() operacion) {
    final resultado = _colaAlmacen.then((_) => operacion());
    _colaAlmacen = resultado.catchError((Object _) {});
    return resultado;
  }

  /// Guarda los tokens de la sesión de la generación `generacion`. Si esa sesión ya se cerró
  /// (login o renovación que terminan después de "Salir" o del cierre por inactividad), no
  /// escribe nada: una escritura tardía nunca vuelve a guardar una clave borrada.
  Future<void> _guardarTokens(int generacion, String acceso, String renovacion) {
    return _enCola(() async {
      if (generacion != _generacion) return;
      await _almacen.escribir(_claveAcceso, acceso);
      if (generacion != _generacion) return;
      await _almacen.escribir(_claveRenovacion, renovacion);
    });
  }

  /// Borra todas las claves de la sesión. Nunca falla.
  Future<void> _borrarTokens() {
    return _enCola(() async {
      for (final clave in [_claveAcceso, _claveRenovacion]) {
        try {
          await _almacen.borrar(clave);
        } catch (_) {
          // se sigue con la otra clave
        }
      }
    });
  }

  // --- ciclo de la sesión ----------------------------------------------------------------------

  /// Cierra la sesión local. `aviso` = lo que muestra el login (null = sin mensaje).
  ///
  /// Primero invalida la sesión en memoria y borra las claves del almacén; recién después muestra
  /// el login. Así, cuando se ve el login, el almacén ya está vacío (HU-01 AUTH-03, HU-05 §5 R8).
  Future<void> cerrarSesion(Aviso? aviso) async {
    if (_desechado) return;
    _generacion += 1;
    final actual = _generacion;
    _cancelarTemporizador();
    _cancelarActividadPendiente();
    _detenerNovedades();
    _novedades = Novedades();
    _novedadesProhibidas = false;
    _sesion = null;
    _renovacionHumana = null;
    _renovacionAutomatica = null;
    _perfil = null;
    _verificacionPedida = null;
    permisosUbicacionPorConsulta.clear();
    _pantalla = Pantalla.cargando;
    _avisar();
    await _borrarTokens();
    // Otro cierre que empezó mientras se borraba ya muestra su propio login.
    if (_desechado || actual != _generacion) return;
    _aviso = aviso;
    _pantalla = Pantalla.login;
    _generacionLogin += 1;
    _avisar();
  }

  /// "Salir": cierra sin mensaje y avisa a la API (CONTRATO-HU-02 §3).
  Future<void> salir() async {
    final token = _sesion?.tokenAcceso;
    await cerrarSesion(null);
    if (token != null) {
      try {
        await _api.llamar('/v1/auth/logout', metodo: 'POST', token: token);
      } catch (_) {
        // la sesión local ya está cerrada; el servidor la vencerá por inactividad
      }
    }
  }

  /// GET /v1/me tras abrir la sesión. Si falla, `vencida` dice si fue un 401 SESION_VENCIDA: ese
  /// 401 muestra AUTH-03 venga de la solicitud que venga (CONTRATO-HU-01 §4).
  Future<({Perfil? perfil, bool vencida})> _cargarPerfil(int actual) async {
    final sesion = _sesion;
    if (sesion == null) return (perfil: null, vencida: false);
    final respuesta = await _api.llamar('/v1/me', token: sesion.tokenAcceso);
    if (actual != _generacion) return (perfil: null, vencida: false);
    if (respuesta.estado == 200) {
      final perfil = Perfil.desde(respuesta.cuerpo);
      if (perfil != null) return (perfil: perfil, vencida: false);
    }
    final vencida = respuesta.estado == 401 && respuesta.codigo == 'SESION_VENCIDA';
    return (perfil: null, vencida: vencida);
  }

  /// Login completo: POST /v1/auth/login y luego GET /v1/me (el menú sale de /v1/me).
  Future<void> ingresar(String usuario, String clave) async {
    final actual = _generacion;
    try {
      final respuesta = await _api.llamar(
        '/v1/auth/login',
        metodo: 'POST',
        cuerpo: {'usuario': usuario, 'clave': clave},
      );
      if (actual != _generacion) return;
      final datos = respuesta.estado == 200 ? RespuestaSesion.desde(respuesta.cuerpo) : null;
      if (datos != null) {
        _abrir(datos);
        await _guardarTokens(actual, datos.tokenAcceso, datos.tokenRenovacion);
        if (actual != _generacion) return;
        final r = await _cargarPerfil(actual);
        if (actual != _generacion) return;
        if (r.perfil != null) {
          _entrar(r.perfil!);
          return;
        }
        await cerrarSesion(Aviso(r.vencida ? TipoAviso.inactividad : TipoAviso.error));
        return;
      }
      final codigo = respuesta.codigo;
      final hasta = respuesta.objeto?['bloqueado_hasta'];
      if (respuesta.estado == 401 && codigo == 'CREDENCIALES_INVALIDAS') {
        avisar(const Aviso(TipoAviso.credenciales));
      } else if (respuesta.estado == 423 && codigo == 'CUENTA_BLOQUEADA' && hasta is String) {
        avisar(Aviso(TipoAviso.bloqueo, hasta: hasta));
      } else {
        avisar(const Aviso(TipoAviso.error));
      }
    } catch (_) {
      if (actual != _generacion) return;
      if (_sesion != null) {
        await cerrarSesion(const Aviso(TipoAviso.error));
      } else {
        avisar(const Aviso(TipoAviso.error));
      }
    }
  }

  /// Al abrir la app (CONTRATO-MIGRACION-FLUTTER §1.2, v1.1): con un token de renovación guardado,
  /// primero POST /v1/auth/refresh y después GET /v1/me con el token nuevo; sin token, AUTH-01 sin
  /// ninguna solicitud.
  Future<void> restaurar() async {
    final actual = _generacion;
    String? tokenRenovacion;
    try {
      tokenRenovacion = await _almacen.leer(_claveRenovacion);
    } catch (_) {
      tokenRenovacion = null;
    }
    if (actual != _generacion) return;
    if (tokenRenovacion == null || tokenRenovacion.isEmpty) {
      mostrar(Pantalla.login);
      return;
    }
    try {
      final respuesta = await _api.llamar(
        '/v1/auth/refresh',
        metodo: 'POST',
        cuerpo: {'token_renovacion': tokenRenovacion},
      );
      if (actual != _generacion) return;
      final datos = respuesta.estado == 200 ? RespuestaSesion.desde(respuesta.cuerpo) : null;
      if (datos != null) {
        _abrir(datos);
        await _guardarTokens(actual, datos.tokenAcceso, datos.tokenRenovacion);
        if (actual != _generacion) return;
        final r = await _cargarPerfil(actual);
        if (actual != _generacion) return;
        if (r.perfil != null) {
          _entrar(r.perfil!);
          return;
        }
        await cerrarSesion(r.vencida ? const Aviso(TipoAviso.inactividad) : null);
        return;
      }
      final vencida = respuesta.estado == 401 && respuesta.codigo == 'SESION_VENCIDA';
      await cerrarSesion(vencida ? const Aviso(TipoAviso.inactividad) : null);
    } catch (_) {
      if (actual == _generacion) await cerrarSesion(null);
    }
  }

  Future<RespuestaApi?> _renovar({Completer<void>? automatica}) {
    final humana = _renovacionHumana;
    if (humana != null) return humana;
    final enCurso = _renovacionAutomatica;
    final actual = _generacion;
    if (automatica != null) {
      if (enCurso != null) return enCurso;
      final futura = _hacerRenovacion(actual, automatica: automatica).whenComplete(() {
        if (actual == _generacion) _renovacionAutomatica = null;
      });
      return _renovacionAutomatica = futura;
    }
    _cancelarActividadPendiente();
    final cancelar = _consultaEnCurso?.future;
    final futura = () async {
      // Una interacción ocurrida durante una renovación automática necesita su propia renovación.
      if (enCurso != null) {
        if (cancelar == null) {
          await enCurso;
        } else {
          await Future.any<void>([enCurso.then((_) {}), cancelar]);
        }
      }
      return _hacerRenovacion(actual);
    }().whenComplete(() {
      if (actual == _generacion) _renovacionHumana = null;
    });
    return _renovacionHumana = futura;
  }

  Future<RespuestaApi?> _hacerRenovacion(int actual, {Completer<void>? automatica}) async {
    final sesion = _sesion;
    if (actual != _generacion || sesion == null) return null;
    final inicio = _ahora;
    try {
      final respuesta = await _api.llamar(
        '/v1/auth/refresh',
        metodo: 'POST',
        cuerpo: {'token_renovacion': sesion.tokenRenovacion},
        cancelarAutomatica: automatica?.future,
      );
      if (actual != _generacion || (automatica?.isCompleted ?? false)) return null;
      final datos = respuesta.estado == 200 ? RespuestaSesion.desde(respuesta.cuerpo) : null;
      if (datos != null) {
        sesion
          ..tokenAcceso = datos.tokenAcceso
          ..tokenRenovacion = datos.tokenRenovacion
          ..venceAcceso = _ahora + datos.expiraEn * 1000
          ..inactividadMs = datos.inactividadS * 1000;
        if (automatica == null) {
          sesion.ultimoContacto = math.max(sesion.ultimoContacto, inicio);
          _programarActividadEscrita(sesion);
        }
        await _guardarTokens(actual, datos.tokenAcceso, datos.tokenRenovacion);
        if (actual == _generacion) _programarInactividad();
        return respuesta;
      }
      if (automatica == null && respuesta.estado == 401) await _cerrarPor401(respuesta);
      // Un 200 sin datos de sesión válidos también es una renovación fallida.
      return respuesta.estado == 200 ? null : respuesta;
    } catch (_) {
      return null;
    }
  }

  Future<void> _cerrarPor401(RespuestaApi respuesta) {
    final vencida = respuesta.codigo == 'SESION_VENCIDA';
    return cerrarSesion(vencida ? const Aviso(TipoAviso.inactividad) : null);
  }

  bool _vencio(_Sesion sesion) => _ahora - sesion.ultimaInteraccion >= sesion.inactividadMs;

  /// Tanto un toque como escribir o borrar texto cuentan como interacción.
  void registrarInteraccion({bool escritura = false}) {
    final sesion = _sesion;
    if (sesion == null || _perfil == null) return;
    if (_vencio(sesion)) {
      unawaited(cerrarSesion(const Aviso(TipoAviso.inactividad)));
      return;
    }
    final ahora = _ahora;
    sesion.ultimaInteraccion = ahora;
    if (escritura) sesion.ultimaEscritura = ahora;
    _programarInactividad();
    final margenToken = math.min(60000, (sesion.venceAcceso - sesion.ultimoContacto) / 3);
    if (_renovacionAutomatica != null ||
        ahora - sesion.ultimoContacto >= sesion.margenServidor ||
        sesion.venceAcceso - ahora <= margenToken) {
      unawaited(_renovar());
    } else if (escritura) {
      _programarActividadEscrita(sesion);
    }
  }

  void _programarActividadEscrita(_Sesion sesion) {
    if (_actividadPendiente != null || (sesion.ultimaEscritura ?? 0) <= sesion.ultimoContacto) return;
    // Un cambio aislado también llega al servidor, al cumplirse el intervalo entre renovaciones.
    final espera = math.max(0, sesion.ultimoContacto + sesion.margenServidor - _ahora);
    _actividadPendiente = Timer(Duration(milliseconds: espera), () {
      _actividadPendiente = null;
      if ((sesion.ultimaEscritura ?? 0) > sesion.ultimoContacto && !_vencio(sesion)) {
        unawaited(_renovar());
      }
    });
  }

  Novedades _novedades = Novedades();
  Novedades get novedades => _novedades;

  bool _enPrimerPlano = true;
  Timer? _temporizadorNovedades;
  Completer<void>? _consultaEnCurso;
  Completer<void>? _transporteTerminado;
  bool _consultarAlTerminar = false;
  bool _novedadesProhibidas = false;

  void cambiarPrimerPlano(bool activa) {
    if (_enPrimerPlano == activa) return;
    _enPrimerPlano = activa;
    if (!activa) {
      _detenerNovedades();
      return;
    }
    final sesion = _sesion;
    if (sesion != null && _vencio(sesion)) {
      unawaited(cerrarSesion(const Aviso(TipoAviso.inactividad)));
      return;
    }
    _iniciarNovedades();
  }

  void _iniciarNovedades() {
    final intervalo = intervaloNovedades;
    final rol = _perfil?.rol;
    if (intervalo == null || rol == null || !_enPrimerPlano || _novedadesProhibidas ||
        (rol != 'agente' && rol != 'revisor')) {
      return;
    }
    _consultarAlTerminar = _consultaEnCurso != null;
    _temporizadorNovedades?.cancel();
    _temporizadorNovedades = Timer.periodic(intervalo, (_) => unawaited(_consultarNovedades(rol)));
    unawaited(_consultarNovedades(rol));
  }

  void _detenerNovedades() {
    _temporizadorNovedades?.cancel();
    _temporizadorNovedades = null;
    _consultarAlTerminar = false;
    final consulta = _consultaEnCurso;
    if (consulta != null && !consulta.isCompleted) consulta.complete();
  }

  void descartarAvisoRevisor() {
    if (_novedades.casosNuevos == 0) return;
    _novedades.cerrarAvisoRevisor();
    _avisar();
  }

  void descartarAvisoAgente() {
    _novedades.cerrarAvisoAgente();
    _avisar();
  }

  Future<void> _consultarNovedades(String rol) async {
    final sesion = _sesion;
    if (sesion == null || _consultaEnCurso != null) return;
    if (_vencio(sesion)) {
      await cerrarSesion(const Aviso(TipoAviso.inactividad));
      return;
    }
    final cancelar = Completer<void>();
    _consultaEnCurso = cancelar;
    _transporteTerminado = Completer<void>();
    final plazo = Timer(const Duration(seconds: 10), () {
      if (cancelar.isCompleted) return;
      cancelar.complete();
      _falloNovedades();
    });
    try {
      final ruta = rol == 'revisor' ? '/v1/revisiones' : '/v1/consultas?tipo=rostro';
      final respuesta = await _llamarAutomatico(ruta, sesion, cancelar);
      if (cancelar.isCompleted) return;
      switch (respuesta.estado) {
        case 401:
          await _cerrarPor401(respuesta);
        case 403:
          _novedadesProhibidas = true;
          _detenerNovedades();
          _falloNovedades();
        case 200:
          final hayNovedades = _novedades.actualizar(rol, respuesta.objeto, clock.now());
          _avisar();
          if (hayNovedades && vibrar != null) unawaited(_vibrarUnaVez());
        default:
          _falloNovedades();
      }
    } catch (_) {
      if (!cancelar.isCompleted) _falloNovedades();
    } finally {
      plazo.cancel();
      // Aunque un cliente HTTP no aborte en origen, su respuesta tardía se descarta y
      // ninguna otra consulta automática se envía hasta que termina la anterior.
      _liberarConsultaAutomatica();
    }
  }

  Future<RespuestaApi> _llamarAutomatico(String ruta, _Sesion sesion, Completer<void> cancelar) async {
    if (sesion.venceAcceso - _ahora < 30000) {
      final renovacion = await _renovar(automatica: cancelar);
      if (cancelar.isCompleted) throw const FormatException('Consulta cancelada');
      if (renovacion?.estado != 200) return renovacion ?? const RespuestaApi(503, null);
    }
    return _api.llamar(ruta, token: sesion.tokenAcceso, cancelarAutomatica: cancelar.future);
  }

  void _liberarConsultaAutomatica() {
    _transporteTerminado?.complete();
    _transporteTerminado = null;
    _consultaEnCurso = null;
    if (_consultarAlTerminar) _iniciarNovedades();
  }

  /// Vista previa de HU-09 montada por una novedad en VER-02. Sus fallas pertenecen a A13.
  Future<RespuestaApi?> cargarVistaPreviaAutomatica(String ruta, Duration limite) {
    final cancelar = Completer<void>();
    return _vistaPreviaAutomatica(ruta, cancelar).timeout(limite, onTimeout: () {
      if (!cancelar.isCompleted) cancelar.complete();
      throw TimeoutException('Vista previa no disponible', limite);
    });
  }

  Future<RespuestaApi?> _vistaPreviaAutomatica(String ruta, Completer<void> cancelar) async {
    final sesion = _sesion;
    while (_transporteTerminado != null && !cancelar.isCompleted && _enPrimerPlano && sesion == _sesion) {
      await _transporteTerminado!.future;
    }
    if (sesion == null || sesion != _sesion) return null;
    if (cancelar.isCompleted || !_enPrimerPlano) throw const FormatException('Consulta cancelada');
    _consultaEnCurso = cancelar;
    _transporteTerminado = Completer<void>();
    try {
      final respuesta = await _llamarAutomatico(ruta, sesion, cancelar);
      if (cancelar.isCompleted) throw const FormatException('Consulta cancelada');
      if (respuesta.estado == 401) {
        await _cerrarPor401(respuesta);
        return null;
      }
      return respuesta;
    } finally {
      _liberarConsultaAutomatica();
    }
  }

  Future<void> _vibrarUnaVez() async {
    try {
      await vibrar!();
    } catch (_) {
      // La disponibilidad de la vibración no afecta el estado confirmado ni el aviso.
    }
  }

  void _falloNovedades() {
    if (_novedades.sinActualizar) return;
    _novedades.sinActualizar = true;
    _avisar();
  }

  /// Llamada autenticada para las pantallas. Maneja 401 (sesión vencida o no autenticada) y
  /// 403 SIN_PERMISO (ERR-01): en esos casos devuelve null. El resto lo decide quien llama.
  /// Un error de red lanza: nunca se convierte en un resultado (regla 7).
  Future<RespuestaApi?> llamarAutenticado(String ruta, {String metodo = 'GET', Object? cuerpo}) =>
      _autenticado((token) => _api.llamar(ruta, metodo: metodo, cuerpo: cuerpo, token: token));

  /// Igual que [llamarAutenticado], con un formulario multipart y un JPEG (consulta de rostro).
  Future<RespuestaApi?> enviarFormularioAutenticado(
    String ruta, {
    required Map<String, String> campos,
    required String campoArchivo,
    required Uint8List archivo,
    required Duration limite,
  }) =>
      _autenticado((token) => _api.enviarFormulario(
            ruta,
            campos: campos,
            campoArchivo: campoArchivo,
            archivo: archivo,
            token: token,
            limite: limite,
          ));

  Future<RespuestaApi?> _autenticado(Future<RespuestaApi> Function(String token) llamada) async {
    if (_sesion == null) return null;
    final actual = _generacion;
    if (_sesion!.venceAcceso - _ahora < 30000) await _renovar();
    final sesion = _sesion;
    if (sesion == null || actual != _generacion) return null;
    final inicio = _ahora;
    final respuesta = await llamada(sesion.tokenAcceso);
    if (actual != _generacion) return null;
    sesion.ultimoContacto = math.max(sesion.ultimoContacto, inicio);
    if (respuesta.estado == 401) {
      await _cerrarPor401(respuesta);
      return null;
    }
    if (respuesta.estado == 403 && respuesta.codigo == 'SIN_PERMISO') {
      mostrar(Pantalla.sinPermiso);
      return null;
    }
    return respuesta;
  }
}
