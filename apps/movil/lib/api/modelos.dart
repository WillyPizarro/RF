/// Modelos de la app, escritos a mano desde `contratos/api/openapi.json` (ADR-0007; el contrato
/// de la API no cambia). Solo los campos que la app usa. `desde` devuelve null si el cuerpo no
/// tiene la forma esperada: quien llama lo trata como error, nunca como resultado (regla 7).
library;

String? _texto(Object? v) => v is String ? v : null;
int? _entero(Object? v) => v is int ? v : (v is num ? v.toInt() : null);

/// Schema `Perfil` (GET /v1/me).
class Perfil {
  const Perfil({required this.id, required this.usuario, required this.nombre, required this.rol});

  final String id;
  final String usuario;
  final String nombre;

  /// 'agente' | 'revisor' | 'supervisor'.
  final String rol;

  static Perfil? desde(Object? json) {
    if (json is! Map) return null;
    final id = _texto(json['id']);
    final usuario = _texto(json['usuario']);
    final nombre = _texto(json['nombre']);
    final rol = _texto(json['rol']);
    if (id == null || usuario == null || nombre == null || rol == null) return null;
    return Perfil(id: id, usuario: usuario, nombre: nombre, rol: rol);
  }
}

/// Schema `RespuestaSesion` (login y refresh).
class RespuestaSesion {
  const RespuestaSesion({
    required this.tokenAcceso,
    required this.tokenRenovacion,
    required this.expiraEn,
    required this.inactividadS,
  });

  final String tokenAcceso;
  final String tokenRenovacion;
  final int expiraEn;
  final int inactividadS;

  static RespuestaSesion? desde(Object? json) {
    if (json is! Map) return null;
    final acceso = _texto(json['token_acceso']);
    final renovacion = _texto(json['token_renovacion']);
    final expira = _entero(json['expira_en']);
    final inactividad = _entero(json['inactividad_s']);
    if (acceso == null || renovacion == null || expira == null || inactividad == null) return null;
    return RespuestaSesion(
      tokenAcceso: acceso,
      tokenRenovacion: renovacion,
      expiraEn: expira,
      inactividadS: inactividad,
    );
  }
}

/// Schemas `Motivo` y `FormatoPlaca` (GET /v1/motivos).
class Motivo {
  const Motivo(this.codigo, this.descripcion);
  final String codigo;
  final String descripcion;
}

class FormatoPlaca {
  const FormatoPlaca(this.regex, this.descripcion);
  final String regex;
  final String descripcion;
}

class Catalogo {
  const Catalogo(this.motivos, this.formato);
  final List<Motivo> motivos;
  final FormatoPlaca formato;

  static Catalogo? desde(Object? json) {
    if (json is! Map) return null;
    final lista = json['motivos'];
    final formato = json['formato_placa'];
    if (lista is! List || formato is! Map) return null;
    final motivos = <Motivo>[];
    for (final m in lista) {
      if (m is! Map) return null;
      final codigo = _texto(m['codigo']);
      final descripcion = _texto(m['descripcion']);
      if (codigo == null || descripcion == null) return null;
      motivos.add(Motivo(codigo, descripcion));
    }
    final regex = _texto(formato['regex']);
    final descripcion = _texto(formato['descripcion']);
    if (regex == null || descripcion == null) return null;
    return Catalogo(motivos, FormatoPlaca(regex, descripcion));
  }
}

/// Schema `RespuestaConsultaPlaca` (POST /v1/consultas/placa).
class ResultadoPlaca {
  const ResultadoPlaca({
    required this.placa,
    required this.resultado,
    required this.motivoCodigo,
    required this.motivoTexto,
    required this.consultadoEn,
    this.consultaId,
  });

  /// `consulta_id`: lo usa el aviso simulado al 105 (HU-09). null si la respuesta no lo trae: PLA-05
  /// muestra entonces el bloque de error en lugar del botón (CONTRATO-HU-09 A13), nunca lo oculta.
  final String? consultaId;

  final String placa;

  /// 'con_requisitoria' | 'sin_requisitoria' | 'placa_no_registrada'.
  final String resultado;
  final String motivoCodigo;
  final String? motivoTexto;
  final String consultadoEn;

  static const resultadosValidos = {'con_requisitoria', 'sin_requisitoria', 'placa_no_registrada'};

  static ResultadoPlaca? desde(Object? json) {
    if (json is! Map) return null;
    final placa = _texto(json['placa']);
    final resultado = _texto(json['resultado']);
    final motivo = json['motivo'];
    final consultado = _texto(json['consultado_en']);
    if (placa == null || resultado == null || consultado == null || motivo is! Map) return null;
    if (!resultadosValidos.contains(resultado)) return null;
    final codigo = _texto(motivo['codigo']);
    if (codigo == null) return null;
    return ResultadoPlaca(
      placa: placa,
      resultado: resultado,
      motivoCodigo: codigo,
      motivoTexto: _texto(motivo['texto']),
      consultadoEn: consultado,
      consultaId: _texto(json['consulta_id']),
    );
  }
}

/// Schema `RespuestaConsultaRostro` (POST /v1/consultas/rostro, CONTRATO-HU-05 §1). Sin score ni
/// datos del candidato: la API no los manda (decisión 2).
class ResultadoRostro {
  const ResultadoRostro({
    required this.consultaId,
    required this.resultado,
    required this.motivoCodigo,
    required this.motivoTexto,
    required this.consultadoEn,
    this.rechazoCodigo,
  });

  final String consultaId;

  /// 'candidato' | 'no_concluyente' | 'sin_coincidencia' | 'captura_rechazada'.
  final String resultado;
  final String motivoCodigo;
  final String? motivoTexto;
  final String consultadoEn;

  /// Con 'captura_rechazada': 'sin_rostro' | 'varios_rostros' | 'borrosa' | 'exposicion'.
  final String? rechazoCodigo;

  static const resultadosValidos = {'candidato', 'no_concluyente', 'sin_coincidencia', 'captura_rechazada'};
  static const rechazosValidos = {'sin_rostro', 'varios_rostros', 'borrosa', 'exposicion'};

  static ResultadoRostro? desde(Object? json) {
    if (json is! Map) return null;
    final consultaId = _texto(json['consulta_id']);
    final resultado = _texto(json['resultado']);
    final motivo = json['motivo'];
    final consultado = _texto(json['consultado_en']);
    if (consultaId == null || resultado == null || consultado == null || motivo is! Map) return null;
    if (!resultadosValidos.contains(resultado)) return null;
    final codigo = _texto(motivo['codigo']);
    if (codigo == null) return null;
    String? rechazo;
    if (resultado == 'captura_rechazada') {
      final r = json['rechazo'];
      rechazo = r is Map ? _texto(r['codigo']) : null;
      if (rechazo == null || !rechazosValidos.contains(rechazo)) return null;
    }
    return ResultadoRostro(
      consultaId: consultaId,
      resultado: resultado,
      motivoCodigo: codigo,
      motivoTexto: _texto(motivo['texto']),
      consultadoEn: consultado,
      rechazoCodigo: rechazo,
    );
  }
}

/// Schema `Registro` (GET /v1/bitacora).
class RegistroBitacora {
  const RegistroBitacora({
    required this.id,
    required this.ocurridoEn,
    required this.usuario,
    required this.tipoEvento,
    required this.motivo,
    required this.placa,
    required this.resultado,
    required this.score,
    required this.capturaId,
    required this.codigoError,
    this.ubicacionDisponible,
    this.consultaId,
    this.tipoConsulta,
  });

  /// `consulta_id` del registro, si es texto.
  final String? consultaId;

  /// `parametros.tipo` de AVISO_105_SIMULADO (HU-09 §2, v1.3): 'placa' | 'rostro' u otro valor.
  final String? tipoConsulta;

  /// `parametros.ubicacion_disponible` de AVISO_105_SIMULADO (HU-09 §2), si es booleano.
  final bool? ubicacionDisponible;

  final String id;
  final String ocurridoEn;
  final String? usuario;
  final String tipoEvento;
  final String? motivo;

  /// `parametros.placa`, si es texto.
  final String? placa;
  final String? resultado;
  final num? score;
  final String? capturaId;
  final String? codigoError;

  static RegistroBitacora? desde(Object? json) {
    if (json is! Map) return null;
    final id = _texto(json['id']);
    final ocurrido = _texto(json['ocurrido_en']);
    final tipo = _texto(json['tipo_evento']);
    if (id == null || ocurrido == null || tipo == null) return null;
    final parametros = json['parametros'];
    final score = json['score'];
    return RegistroBitacora(
      id: id,
      ocurridoEn: ocurrido,
      usuario: _texto(json['usuario']),
      tipoEvento: tipo,
      motivo: _texto(json['motivo']),
      placa: parametros is Map ? _texto(parametros['placa']) : null,
      resultado: _texto(json['resultado']),
      score: score is num ? score : null,
      capturaId: _texto(json['captura_id']),
      codigoError: _texto(json['codigo_error']),
      ubicacionDisponible: parametros is Map && parametros['ubicacion_disponible'] is bool
          ? parametros['ubicacion_disponible'] as bool
          : null,
      consultaId: _texto(json['consulta_id']),
      tipoConsulta: parametros is Map ? _texto(parametros['tipo']) : null,
    );
  }
}

/// Schema `RespuestaBitacora`.
class PaginaBitacora {
  const PaginaBitacora(this.registros, this.siguienteCursor);
  final List<RegistroBitacora> registros;
  final String? siguienteCursor;

  static PaginaBitacora? desde(Object? json) {
    if (json is! Map) return null;
    final lista = json['registros'];
    if (lista is! List) return null;
    final registros = <RegistroBitacora>[];
    for (final r in lista) {
      final registro = RegistroBitacora.desde(r);
      if (registro == null) return null;
      registros.add(registro);
    }
    return PaginaBitacora(registros, _texto(json['siguiente_cursor']));
  }
}

/// `mensaje.candidatos[]` de `VistaAviso105` (CONTRATO-HU-09 §1.1). Sin score, referencia ni foto.
class CandidatoAviso105 {
  const CandidatoAviso105({required this.orden, required this.codigoRequisitoria, required this.nombre});

  final int orden;
  final String codigoRequisitoria;
  final String nombre;

  static CandidatoAviso105? desde(Object? json) {
    if (json is! Map) return null;
    final orden = json['orden'];
    final codigo = _texto(json['codigo_requisitoria']);
    final nombre = _texto(json['nombre']);
    if (orden is! int || codigo == null || nombre == null) return null;
    return CandidatoAviso105(orden: orden, codigoRequisitoria: codigo, nombre: nombre);
  }
}

/// Schema `VistaAviso105` (GET /v1/consultas/{id}/aviso-105, CONTRATO-HU-09 §1.1).
class VistaAviso105 {
  const VistaAviso105({
    required this.consultaId,
    required this.tipo,
    required this.habilitado,
    required this.registradoEn,
    required this.placa,
    required this.candidatos,
  });

  final String consultaId;

  /// 'placa' | 'rostro'.
  final String tipo;
  final bool habilitado;
  final String? registradoEn;

  /// `mensaje.placa` (solo placa).
  final String? placa;

  /// `mensaje.candidatos` en su orden (solo rostro).
  final List<CandidatoAviso105>? candidatos;

  static VistaAviso105? desde(Object? json) {
    if (json is! Map) return null;
    final id = _texto(json['consulta_id']);
    final tipo = _texto(json['tipo']);
    final habilitado = json['habilitado'];
    final registrado = json['registrado_en'];
    if (id == null || tipo == null || habilitado is! bool) return null;
    if (tipo != 'placa' && tipo != 'rostro') return null;
    if (registrado != null && (registrado is! String || DateTime.tryParse(registrado) == null)) {
      return null;
    }
    final mensaje = json['mensaje'];
    String? placa;
    List<CandidatoAviso105>? candidatos;
    if (mensaje != null) {
      if (mensaje is! Map) return null;
      if (tipo == 'placa') {
        placa = _texto(mensaje['placa']);
        if (placa == null || mensaje['candidatos'] != null) return null;
      } else {
        final lista = mensaje['candidatos'];
        if (lista is! List || lista.isEmpty || mensaje['placa'] != null) return null;
        final leidos = <CandidatoAviso105>[];
        for (final c in lista) {
          final candidato = CandidatoAviso105.desde(c);
          if (candidato == null) return null;
          leidos.add(candidato);
        }
        leidos.sort((a, b) => a.orden.compareTo(b.orden));
        candidatos = leidos;
      }
    } else if (habilitado || registrado != null) {
      // Habilitada (o ya avisada) sin mensaje: forma inválida; nunca un AVI-01 con datos faltantes.
      return null;
    }
    return VistaAviso105(
      consultaId: id,
      tipo: tipo,
      habilitado: habilitado,
      registradoEn: registrado as String?,
      placa: placa,
      candidatos: candidatos,
    );
  }
}

/// Schema `RespuestaAviso105` (201 de POST /v1/consultas/{id}/aviso-105).
class RegistroAviso105 {
  const RegistroAviso105(this.consultaId, this.registradoEn);

  final String consultaId;
  final String registradoEn;

  static RegistroAviso105? desde(Object? json) {
    if (json is! Map) return null;
    final id = _texto(json['consulta_id']);
    final registrado = _texto(json['registrado_en']);
    if (id == null || registrado == null || DateTime.tryParse(registrado) == null) return null;
    return RegistroAviso105(id, registrado);
  }
}

class RevisionPendiente {
  const RevisionPendiente({
    required this.revisionId,
    required this.consultaId,
    required this.creadaEn,
    required this.agente,
    required this.motivoCodigo,
    required this.motivoTexto,
  });

  final String revisionId;
  final String consultaId;
  final String creadaEn;
  final String agente;
  final String motivoCodigo;
  final String? motivoTexto;

  static RevisionPendiente? desde(Object? json, {bool estricta = false}) {
    if (json is! Map) return null;
    final rid = json['revision_id'];
    final cid = json['consulta_id'];
    final creada = json['creada_en'];
    final agente = json['agente'];
    final motivo = json['motivo'];
    if (rid is! String || cid is! String || creada is! String || DateTime.tryParse(creada) == null || agente is! Map || motivo is! Map) {
      return null;
    }
    final nombre = agente['nombre'];
    final codigo = motivo['codigo'];
    final texto = motivo['texto'];
    if (nombre is! String || codigo is! String || (texto != null && texto is! String)) return null;
    if (estricta) {
      final vence = json['vence_en'];
      final candidatos = json['candidatos'];
      if (cid.isEmpty || vence is! String || DateTime.tryParse(vence) == null ||
          candidatos is! int || candidatos < 0 || !motivo.containsKey('texto')) {
        return null;
      }
    }
    return RevisionPendiente(
      revisionId: rid,
      consultaId: cid,
      creadaEn: creada,
      agente: nombre,
      motivoCodigo: codigo,
      motivoTexto: texto as String?,
    );
  }
}

enum SituacionVerificacion { pendiente, revisada, vencida }

class Verificacion {
  const Verificacion({
    required this.consultaId,
    required this.consultadoEn,
    required this.situacion,
    this.decision,
    this.decididaEn,
  });

  final String consultaId;
  final String consultadoEn;
  final SituacionVerificacion situacion;
  final String? decision;
  final String? decididaEn;

  /// Forma de GET /v1/consultas (cada elemento) y de GET /v1/consultas/{id}. null si no calza.
  static Verificacion? desde(Object? json, {bool estricta = false}) {
    if (json is! Map) return null;
    final id = json['consulta_id'];
    final consultado = json['consultado_en'];
    final estado = json['estado'];
    final revision = json['revision'];
    if (id is! String || consultado is! String || DateTime.tryParse(consultado) == null || estado is! String || revision is! Map) return null;
    final rEstado = revision['estado'];
    final decision = revision['decision'];
    final decidida = revision['decidida_en'];
    if (decidida != null && (decidida is! String || DateTime.tryParse(decidida) == null)) return null;
    SituacionVerificacion situacion;
    if (estado == 'vencida' || rEstado == 'vencida') {
      situacion = SituacionVerificacion.vencida;
    } else if (rEstado == 'decidida' && decision is String && const {'confirmar', 'descartar', 'no_concluyente'}.contains(decision)) {
      situacion = SituacionVerificacion.revisada;
    } else if (rEstado == 'pendiente') {
      situacion = SituacionVerificacion.pendiente;
    } else {
      return null;
    }
    if (estricta) {
      final coherente = switch (situacion) {
        SituacionVerificacion.pendiente => estado == 'pendiente_revision' && decision == null && decidida == null,
        SituacionVerificacion.revisada => estado == 'revisada' && rEstado == 'decidida' && decidida != null,
        SituacionVerificacion.vencida =>
          estado == 'vencida' && rEstado == 'vencida' && decision == null && decidida == null,
      };
      if (!coherente || !revision.containsKey('decision') || !revision.containsKey('decidida_en')) return null;
    }
    return Verificacion(
      consultaId: id,
      consultadoEn: consultado,
      situacion: situacion,
      decision: decision is String ? decision : null,
      decididaEn: decidida is String ? decidida : null,
    );
  }
}
