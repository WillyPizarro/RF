import '../api/modelos.dart';

/// Últimas listas confirmadas y avisos pendientes de una sesión.
class Novedades {
  List<RevisionPendiente>? revisiones;
  List<Verificacion>? verificaciones;
  final _revisionesVistas = <String>{};
  final _revisionesNuevas = <String>{};
  final _situacionesVistas = <String, SituacionVerificacion>{};
  final _cierres = <Verificacion>[];
  DateTime? ultimaActualizacion;
  bool sinActualizar = false;

  int? get pendientes => sinActualizar ? null : revisiones?.length;
  int get casosNuevos => _revisionesNuevas.length;
  Verificacion? get cierre => _cierres.firstOrNull;

  void cerrarAvisoRevisor() => _revisionesNuevas.clear();

  void cerrarAvisoAgente() {
    if (_cierres.isNotEmpty) _cierres.removeAt(0);
  }

  /// Registra una respuesta completa, o lanza si la lista no es utilizable.
  /// Devuelve si llegaron novedades que requieren una vibración.
  bool actualizar(String rol, Map<String, Object?>? cuerpo, DateTime ahora) {
    final inicial = ultimaActualizacion == null;
    final bool hayNovedades;
    if (rol == 'revisor') {
      final filas = _leerLista(
        cuerpo?['revisiones'], (r) => RevisionPendiente.desde(r, estricta: true), (r) => r.revisionId,
      );
      final ids = filas.map((r) => r.revisionId).toSet();
      final nuevas = inicial ? <String>{} : ids.difference(_revisionesVistas);
      _revisionesVistas.addAll(ids);
      _revisionesNuevas
        ..removeWhere((id) => !ids.contains(id))
        ..addAll(nuevas);
      revisiones = filas;
      hayNovedades = nuevas.isNotEmpty;
    } else {
      final filas = _leerLista(
        cuerpo?['consultas'], (v) => Verificacion.desde(v, estricta: true), (v) => v.consultaId,
      );
      final cierres = <Verificacion>[];
      for (final v in filas) {
        final anterior = _situacionesVistas[v.consultaId];
        if (!inicial &&
            v.situacion != SituacionVerificacion.pendiente &&
            (anterior == null || anterior == SituacionVerificacion.pendiente)) {
          cierres.add(v);
        }
        _situacionesVistas[v.consultaId] = v.situacion;
      }
      cierres.sort((a, b) {
        final orden = DateTime.parse(a.consultadoEn).compareTo(DateTime.parse(b.consultadoEn));
        return orden != 0 ? orden : a.consultaId.compareTo(b.consultaId);
      });
      _cierres.addAll(cierres);
      verificaciones = filas;
      hayNovedades = cierres.isNotEmpty;
    }
    sinActualizar = false;
    ultimaActualizacion = ahora;
    return hayNovedades;
  }

  static List<T> _leerLista<T>(Object? json, T? Function(Object?) leer, String Function(T) id) {
    if (json is! List) throw const FormatException('Falta la lista');
    final elementos = <T>[];
    final ids = <String>{};
    for (final fila in json) {
      final elemento = leer(fila);
      if (elemento == null || id(elemento).isEmpty || !ids.add(id(elemento))) {
        throw const FormatException('Elemento de lista inválido');
      }
      elementos.add(elemento);
    }
    return List.unmodifiable(elementos);
  }
}
