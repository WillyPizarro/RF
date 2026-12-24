import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../api/modelos.dart';
import '../sesion/ambito.dart';
import '../sesion/controlador_sesion.dart';

/// Colores del prototipo (los mismos de la app Expo).
abstract final class Colores {
  static const fondo = Color(0xFFFFFFFF);

  /// Fondo de la franja "DATOS SINTÉTICOS · PROTOTIPO" y de la zona de la barra de estado.
  static const franja = Color(0xFF1B1F24);
  static const texto = Color(0xFF1B1F24);
  static const tenue = Color(0xFF5B6470);
  static const primario = Color(0xFF0B4F8A);
  static const borde = Color(0xFFC9D1DB);
  static const info = Color(0xFFE7F1FB);
  static const infoBorde = Color(0xFF7AA7D6);
  static const error = Color(0xFFFDECEC);
  static const errorBorde = Color(0xFFD9534F);
  static const advertencia = Color(0xFFFFF4DC);
  static const advertenciaBorde = Color(0xFFE0A526);
  static const neutro = Color(0xFFF1F3F5);
  static const neutroBorde = Color(0xFF9AA4AF);

  /// Gris azulado de PLA-08 (placa no registrada): neutro, distinto del gris de PLA-06.
  static const neutroAzul = Color(0xFFE8EEF4);
  static const neutroAzulBorde = Color(0xFF7D93AB);

  /// Ámbar de ROS-05 (posible coincidencia — requiere revisión). Sin verde en ningún resultado.
  static const ambar = Color(0xFFFFE3A3);
  static const ambarBorde = Color(0xFFB7791F);

  /// Rojo de PLA-05 (tiene requisitoria).
  static const alerta = Color(0xFFB42318);
  static const deshabilitado = Color(0xFFE3E7EC);
  static const textoDeshabilitado = Color(0xFF8A939E);
}

/// Franja fija de todas las pantallas (elemento aprobado por UX, 2026-11-18).
class FranjaPrototipo extends StatelessWidget {
  const FranjaPrototipo({
    super.key,
    this.abrirPendientes,
    this.abrirVerificacion = false,
    this.ocultarFalla = false,
  });

  final VoidCallback? abrirPendientes;
  final bool abrirVerificacion;
  final bool ocultarFalla;

  @override
  Widget build(BuildContext context) {
    final franja = Semantics(
      header: true,
      child: Container(
        width: double.infinity,
        color: Colores.franja,
        // Relleno lateral y texto centrado: con la letra al máximo la franja ocupa dos líneas (obs. 6).
        padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 16),
        alignment: Alignment.center,
        child: const Text(
          'DATOS SINTÉTICOS · PROTOTIPO',
          textAlign: TextAlign.center,
          style: TextStyle(
            color: Color(0xFFFFD54F),
            fontSize: 12,
            fontWeight: FontWeight.w700,
            letterSpacing: 1,
          ),
        ),
      ),
    );
    final sesion = context.dependOnInheritedWidgetOfExactType<AmbitoSesion>()?.notifier;
    if (sesion?.perfil == null) return franja;
    final activa = sesion!;
    final novedades = activa.novedades;
    final revisor = activa.perfil!.rol == 'revisor';
    final inicio = activa.pantalla == Pantalla.inicio;
    final ultima = novedades.ultimaActualizacion;
    final falla = revisor
        ? 'La lista de pendientes no se está actualizando.'
        : 'El estado de sus verificaciones no se está actualizando.';
    final casos = novedades.casosNuevos;
    final cierre = novedades.cierre;
    final vencio = cierre?.situacion == SituacionVerificacion.vencida;
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        franja,
        if (novedades.sinActualizar && !ocultarFalla)
          _FranjaAviso(
            texto: ultima == null ? falla : '$falla Última actualización: ${hora(ultima.toIso8601String())}',
            simbolo: '⚠',
            color: Colores.advertencia,
          ),
        if (casos > 0)
          _FranjaAviso(
            texto: casos == 1 ? 'Nuevo caso pendiente de revisión' : '$casos casos nuevos pendientes de revisión',
            simbolo: '⏳',
            color: Colores.info,
            alAbrir: inicio ? () => activa.mostrar(Pantalla.revision) : abrirPendientes,
            alCerrar: activa.descartarAvisoRevisor,
          ),
        if (cierre != null)
          _FranjaAviso(
            texto: 'Su verificación ${numeroCorto(cierre.consultaId)} '
                '${vencio ? 'venció sin revisión' : 'ya fue revisada'}',
            simbolo: vencio ? '⌛' : '●',
            color: Colores.info,
            alAbrir: inicio || abrirVerificacion
                ? () {
                    activa.descartarAvisoAgente();
                    activa.abrirVerificacion(cierre.consultaId);
                  }
                : null,
            alCerrar: activa.descartarAvisoAgente,
          ),
      ],
    );
  }
}

class _FranjaAviso extends StatefulWidget {
  const _FranjaAviso({
    required this.texto,
    required this.simbolo,
    required this.color,
    this.alAbrir,
    this.alCerrar,
  });

  final String texto;
  final String simbolo;
  final Color color;
  final VoidCallback? alAbrir;
  final VoidCallback? alCerrar;

  @override
  State<_FranjaAviso> createState() => _EstadoFranjaAviso();
}

class _EstadoFranjaAviso extends State<_FranjaAviso> {
  @override
  void initState() {
    super.initState();
    _mantenerCampoVisible();
  }

  @override
  void didUpdateWidget(_FranjaAviso anterior) {
    super.didUpdateWidget(anterior);
    if (anterior.texto != widget.texto) _mantenerCampoVisible();
  }

  void _mantenerCampoVisible() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || MediaQuery.viewInsetsOf(context).bottom == 0) return;
      final editable = FocusManager.instance.primaryFocus?.context?.findAncestorStateOfType<EditableTextState>();
      if (editable != null && editable.mounted) {
        Scrollable.ensureVisible(editable.context, alignmentPolicy: ScrollPositionAlignmentPolicy.keepVisibleAtEnd);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final alAbrir = widget.alAbrir;
    final alCerrar = widget.alCerrar;
    return Material(
      color: widget.color,
      child: Row(
        children: [
          Expanded(
            child: Semantics(
              liveRegion: true,
              button: alAbrir != null,
              label: widget.texto,
              onTap: alAbrir,
              excludeSemantics: true,
              child: InkWell(
                onTap: alAbrir,
                child: Container(
                  constraints: const BoxConstraints(minHeight: 48),
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  child: Row(
                    children: [
                      ExcludeSemantics(child: Text(widget.simbolo)),
                      const SizedBox(width: 8),
                      Expanded(child: Text(widget.texto, style: const TextStyle(fontSize: 15, color: Colores.texto))),
                      if (alAbrir != null)
                        const ExcludeSemantics(child: Text('›', style: TextStyle(fontSize: 24))),
                    ],
                  ),
                ),
              ),
            ),
          ),
          if (alCerrar != null)
            BotonIcono(etiqueta: 'Cerrar aviso', simbolo: '✕', alTocar: alCerrar),
        ],
      ),
    );
  }
}
enum VarianteBoton { primario, opcion, secundario }

/// Botón grande a todo el ancho, pensado para uso en la calle (HOME-01).
class Boton extends StatelessWidget {
  const Boton({
    super.key,
    required this.texto,
    this.alTocar,
    this.deshabilitado = false,
    this.variante = VarianteBoton.primario,
    this.icono,
    this.focusNode,
    this.colorTextoDeshabilitado,
    this.textoReserva,
  });

  /// Para llevar el foco al botón (HU-09 A13: tras un reintento que sale bien).
  final FocusNode? focusNode;

  /// Color del texto desactivado, si el de siempre no es legible (HU-09: "Aviso simulado registrado").
  final Color? colorTextoDeshabilitado;

  /// Texto que determina el alto mínimo cuando la acción cambia de etiqueta al cargar.
  final String? textoReserva;

  final String texto;
  final VoidCallback? alTocar;
  final bool deshabilitado;
  final VarianteBoton variante;

  /// Ícono delante del texto, oculto para el lector de pantalla (que lee solo el texto).
  final String? icono;

  @override
  Widget build(BuildContext context) {
    final secundario = variante == VarianteBoton.secundario;
    final accion = deshabilitado ? null : alTocar;
    final colorTexto = deshabilitado
        ? (colorTextoDeshabilitado ?? Colores.textoDeshabilitado)
        : (secundario ? Colores.primario : Colors.white);
    final estiloTexto = TextStyle(
      color: colorTexto,
      fontSize: secundario ? 14 : 18,
      fontWeight: FontWeight.w700,
    );
    final rotulo = Text(texto, textAlign: TextAlign.center, style: estiloTexto);
    final contenido = Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        if (icono != null)
          ExcludeSemantics(
            child: Padding(
              padding: const EdgeInsets.only(right: 12),
              child: Text(icono!, style: const TextStyle(fontSize: 22)),
            ),
          ),
        Flexible(
          child: textoReserva == null
              ? rotulo
              : Stack(
                  alignment: Alignment.center,
                  children: [
                    ExcludeSemantics(
                      child: RichText(
                        text: TextSpan(
                          text: textoReserva,
                          style: DefaultTextStyle.of(context).style.merge(estiloTexto)
                              .copyWith(color: Colors.transparent),
                        ),
                        textAlign: TextAlign.center,
                        textScaler: MediaQuery.textScalerOf(context),
                      ),
                    ),
                    rotulo,
                  ],
                ),
        ),
      ],
    );
    final forma = RoundedRectangleBorder(borderRadius: BorderRadius.circular(8));
    final boton = secundario
        ? OutlinedButton(
            onPressed: accion,
            focusNode: focusNode,
            style: OutlinedButton.styleFrom(
              minimumSize: const Size.fromHeight(48),
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              shape: forma,
              side: BorderSide(color: deshabilitado ? Colores.deshabilitado : Colores.primario),
              backgroundColor: deshabilitado ? Colores.deshabilitado : Colors.transparent,
              disabledBackgroundColor: Colores.deshabilitado,
            ),
            child: contenido,
          )
        : ElevatedButton(
            onPressed: accion,
            focusNode: focusNode,
            style: ElevatedButton.styleFrom(
              minimumSize: const Size.fromHeight(56),
              padding: EdgeInsets.symmetric(
                horizontal: 16,
                vertical: variante == VarianteBoton.opcion ? 24 : 16,
              ),
              shape: forma,
              elevation: 0,
              backgroundColor: Colores.primario,
              disabledBackgroundColor: Colores.deshabilitado,
            ),
            child: contenido,
          );
    if (variante == VarianteBoton.opcion) {
      return Padding(padding: const EdgeInsets.only(bottom: 16), child: boton);
    }
    return boton;
  }
}

/// Botón de solo un símbolo (← ✕ 📷) con su etiqueta de accesibilidad.
class BotonIcono extends StatelessWidget {
  const BotonIcono({
    super.key,
    required this.etiqueta,
    required this.simbolo,
    required this.alTocar,
    this.estilo,
    this.decoracion,
    this.deshabilitado = false,
    this.tamano = 48,
  });

  final String etiqueta;
  final String simbolo;
  final VoidCallback alTocar;
  final TextStyle? estilo;
  final BoxDecoration? decoracion;
  final bool deshabilitado;
  final double tamano;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: etiqueta,
      button: true,
      enabled: !deshabilitado,
      excludeSemantics: true,
      onTap: deshabilitado ? null : alTocar,
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          onTap: deshabilitado ? null : alTocar,
          borderRadius: BorderRadius.circular(6),
          child: Container(
            constraints: BoxConstraints(minWidth: tamano, minHeight: tamano),
            alignment: Alignment.center,
            decoration: decoracion,
            child: Text(simbolo, style: estilo),
          ),
        ),
      ),
    );
  }
}

/// Barra superior de las pantallas internas: flecha atrás y título.
class Encabezado extends StatelessWidget {
  const Encabezado({super.key, required this.titulo, required this.alVolver, this.paso});

  final String titulo;
  final VoidCallback alVolver;

  /// Indicador de pasos, por ejemplo "1 de 2" (ROS-01 y ROS-02).
  final String? paso;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(8),
      decoration: const BoxDecoration(
        border: Border(bottom: BorderSide(color: Colores.borde)),
      ),
      child: Row(
        children: [
          BotonIcono(
            etiqueta: 'Atrás',
            simbolo: '←',
            alTocar: alVolver,
            estilo: const TextStyle(fontSize: 24, color: Colores.primario),
          ),
          Expanded(
            child: Semantics(
              header: true,
              child: Text(
                titulo,
                style: const TextStyle(
                  fontSize: 19,
                  fontWeight: FontWeight.w700,
                  color: Colores.texto,
                ),
              ),
            ),
          ),
          if (paso != null)
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: Text(paso!, style: const TextStyle(fontSize: 15, color: Colores.tenue)),
            ),
        ],
      ),
    );
  }
}

/// Etiqueta visible de un campo. Queda fuera del árbol de accesibilidad: el campo lleva la misma
/// etiqueta (como `accessibilityLabelledBy` en Expo), así el lector no la lee dos veces.
class EtiquetaCampo extends StatelessWidget {
  const EtiquetaCampo(this.texto, {super.key, this.estilo});

  final String texto;
  final TextStyle? estilo;

  @override
  Widget build(BuildContext context) {
    return ExcludeSemantics(
      child: Text(
        texto,
        style: estilo ?? const TextStyle(fontSize: 15, color: Colores.texto),
      ),
    );
  }
}

/// Campo de texto con su etiqueta de accesibilidad (CONTRATO-MIGRACION-FLUTTER §2).
class CampoTexto extends StatelessWidget {
  const CampoTexto({
    super.key,
    required this.etiqueta,
    required this.controlador,
    this.focusNode,
    this.ocultar = false,
    this.mayusculas = false,
    this.soloLectura = false,
    this.conError = false,
    this.pista,
    this.estilo,
    this.teclado,
    this.formateadores,
    this.alEnviar,
    this.alCambiar,
    this.lineas = 1,
  });

  final String etiqueta;
  final TextEditingController controlador;
  final FocusNode? focusNode;
  final bool ocultar;
  final bool mayusculas;
  final bool soloLectura;
  final bool conError;
  final String? pista;
  final TextStyle? estilo;
  final TextInputType? teclado;
  final List<TextInputFormatter>? formateadores;
  final VoidCallback? alEnviar;
  final ValueChanged<String>? alCambiar;

  /// Más de 1: campo de varias líneas (motivo de la decisión, REV-02).
  final int lineas;

  @override
  Widget build(BuildContext context) {
    OutlineInputBorder borde(Color color, double ancho) => OutlineInputBorder(
          borderRadius: BorderRadius.circular(6),
          borderSide: BorderSide(color: color, width: ancho),
        );
    final normal = conError ? borde(Colores.errorBorde, 2) : borde(Colores.borde, 1);
    return Semantics(
      // Nodo propio: la etiqueta queda exacta (el texto de ayuda no se le suma).
      container: true,
      label: etiqueta,
      child: TextField(
        controller: controlador,
        focusNode: focusNode,
        obscureText: ocultar,
        readOnly: soloLectura,
        autocorrect: false,
        enableSuggestions: !ocultar && !mayusculas,
        textCapitalization: mayusculas ? TextCapitalization.characters : TextCapitalization.none,
        keyboardType: teclado,
        inputFormatters: formateadores,
        onSubmitted: alEnviar == null ? null : (_) => alEnviar!(),
        onChanged: (valor) {
          context.getInheritedWidgetOfExactType<AmbitoSesion>()?.notifier?.registrarInteraccion(escritura: true);
          alCambiar?.call(valor);
        },
        minLines: lineas,
        maxLines: lineas,
        style: estilo ?? const TextStyle(fontSize: 17, color: Colores.texto),
        decoration: InputDecoration(
          isDense: true,
          // La ayuda no entra en la etiqueta de accesibilidad: el campo se encuentra por su nombre.
          hint: pista == null
              ? null
              : ExcludeSemantics(
                  child: Text(pista!, style: const TextStyle(fontSize: 15, color: Colores.tenue)),
                ),
          contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
          enabledBorder: normal,
          border: normal,
          focusedBorder: conError ? borde(Colores.errorBorde, 2) : borde(Colores.primario, 2),
        ),
      ),
    );
  }
}

/// Indicador de espera con su etiqueta ("Ingresando" o "Cargando").
class Espera extends StatelessWidget {
  const Espera({super.key, this.etiqueta = 'Cargando', this.color, this.grande = false});

  final String etiqueta;
  final Color? color;
  final bool grande;

  @override
  Widget build(BuildContext context) {
    final indicador = CircularProgressIndicator(
      semanticsLabel: etiqueta,
      color: color ?? Colores.primario,
      strokeWidth: grande ? 4 : 3,
    );
    final lado = grande ? 40.0 : 28.0;
    return Center(child: SizedBox(width: lado, height: lado, child: indicador));
  }
}

String _dos(int n) => n.toString().padLeft(2, '0');

DateTime _local(String iso) => DateTime.parse(iso).toLocal();

/// dd/mm/aaaa hh:mm en hora local.
String fechaHora(String iso) {
  final f = _local(iso);
  return '${_dos(f.day)}/${_dos(f.month)}/${f.year} ${_dos(f.hour)}:${_dos(f.minute)}';
}

/// hh:mm en hora local.
String hora(String iso) {
  final f = _local(iso);
  return '${_dos(f.hour)}:${_dos(f.minute)}';
}

/// Número corto de una consulta: "V-" y los últimos 4 caracteres del id (CONTRATO-HU-06 dec. 11).
String numeroCorto(String consultaId) =>
    'V-${consultaId.length <= 4 ? consultaId : consultaId.substring(consultaId.length - 4)}';

const _etiquetasMotivo = {
  'control_vehicular': 'Control vehicular',
  'intervencion_policial': 'Intervención policial',
  'denuncia': 'Denuncia',
  'operativo': 'Operativo',
  'otro': 'Otro',
};

/// Texto del catálogo inicial de HU-03 cuando la pantalla solo recibe el código.
String motivoLegible(String codigo, String? texto) {
  if (codigo == 'otro' && texto != null && texto.isNotEmpty) return texto;
  final etiqueta = _etiquetasMotivo[codigo];
  if (etiqueta != null) return etiqueta;
  final legible = codigo.replaceAll('_', ' ');
  return legible.isEmpty ? legible : legible[0].toUpperCase() + legible.substring(1);
}

/// dd/mm hh:mm en hora local (tarjetas de BIT-01).
String fechaHoraCorta(String iso) {
  final f = _local(iso);
  return '${_dos(f.day)}/${_dos(f.month)} ${_dos(f.hour)}:${_dos(f.minute)}';
}

/// dd/mm/aaaa hh:mm:ss en hora local (BIT-02).
String fechaHoraCompleta(String iso) => '${fechaHora(iso)}:${_dos(_local(iso).second)}';

/// Mensaje de error de un campo (PLA-02, PLA-03).
class MensajeCampo extends StatelessWidget {
  const MensajeCampo(this.texto, {super.key});

  final String texto;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      liveRegion: true,
      child: Padding(
        padding: const EdgeInsets.only(top: 6),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const ExcludeSemantics(
              child: Padding(
                padding: EdgeInsets.only(right: 6),
                child: Text('⚠', style: TextStyle(color: Colores.errorBorde, fontSize: 15)),
              ),
            ),
            Expanded(
              child: Text(texto, style: const TextStyle(color: Colores.errorBorde, fontSize: 15)),
            ),
          ],
        ),
      ),
    );
  }
}

/// Una opción del selector de motivo (PLA-01; el mismo componente en ROS-01, CONTRATO-HU-05 §6).
class OpcionMotivo extends StatelessWidget {
  const OpcionMotivo({
    super.key,
    required this.descripcion,
    required this.elegido,
    required this.deshabilitado,
    required this.alElegir,
  });

  final String descripcion;
  final bool elegido;
  final bool deshabilitado;
  final VoidCallback alElegir;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      inMutuallyExclusiveGroup: true,
      checked: elegido,
      enabled: !deshabilitado,
      child: Material(
        color: elegido ? Colores.info : Colors.transparent,
        child: InkWell(
          onTap: deshabilitado ? null : alElegir,
          child: Container(
            constraints: const BoxConstraints(minHeight: 48),
            padding: const EdgeInsets.symmetric(horizontal: 12),
            decoration: const BoxDecoration(
              border: Border(bottom: BorderSide(color: Colores.borde, width: 0.5)),
            ),
            child: Row(
              children: [
                ExcludeSemantics(
                  child: Padding(
                    padding: const EdgeInsets.only(right: 10),
                    child: Text(
                      elegido ? '◉' : '○',
                      style: const TextStyle(fontSize: 18, color: Colores.primario),
                    ),
                  ),
                ),
                Expanded(
                  child: Text(descripcion, style: const TextStyle(fontSize: 16, color: Colores.texto)),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Botón ⓘ de la explicación de ML Kit, a la izquierda de "Capturar" en OCR-01 y ROS-02
/// (CONTRATO-HU-04 v9 §3, CONTRATO-HU-05 v1.7 §6, decisión 6). Revisión UX PA #31:
/// 56 × 56 fijo con estilo secundario (1), ícono de tamaño fijo que no crece con la letra (2),
/// no responde con la tarjeta abierta (4), recibe el foco al cerrarla (5) y muestra la etiqueta
/// al dejarlo presionado (6).
class BotonExplicacionMlkit extends StatelessWidget {
  const BotonExplicacionMlkit({
    super.key,
    required this.alTocar,
    this.deshabilitado = false,
    this.foco,
  });

  static const etiqueta = 'Datos que usa ML Kit';

  final VoidCallback alTocar;
  final bool deshabilitado;
  final FocusNode? foco;

  @override
  Widget build(BuildContext context) {
    final color = deshabilitado ? Colores.textoDeshabilitado : Colores.primario;
    return Tooltip(
      message: etiqueta,
      excludeFromSemantics: true, // la etiqueta ya la lee el lector de pantalla
      child: Semantics(
        label: etiqueta,
        button: true,
        enabled: !deshabilitado,
        excludeSemantics: true,
        onTap: deshabilitado ? null : alTocar,
        child: SizedBox(
          width: 56,
          height: 56,
          child: Material(
            type: MaterialType.transparency,
            child: InkWell(
              focusNode: foco,
              onTap: deshabilitado ? null : alTocar,
              borderRadius: BorderRadius.circular(8),
              child: DecoratedBox(
                decoration: BoxDecoration(
                  border: Border.all(color: deshabilitado ? Colores.deshabilitado : Colores.primario),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Center(child: Icon(Icons.info_outline, size: 28, color: color)),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Tarjeta de la explicación de ML Kit, sobre el visor, solo a pedido (nunca sola). "Entendido"
/// la cierra; tocar fuera no hace nada (decisión 8). Barra de desplazamiento siempre visible
/// (obs. 5 del UX, letra máxima; precisión 3 de PA #31) y, al abrirse, el foco va al título
/// (precisión 5).
class TarjetaExplicacionMlkit extends StatefulWidget {
  const TarjetaExplicacionMlkit({
    super.key,
    required this.titulo,
    required this.texto,
    required this.alCerrar,
  });

  final String titulo;
  final String texto;
  final VoidCallback alCerrar;

  @override
  State<TarjetaExplicacionMlkit> createState() => _EstadoTarjetaExplicacionMlkit();
}

class _EstadoTarjetaExplicacionMlkit extends State<TarjetaExplicacionMlkit> {
  final _desplazamiento = ScrollController();

  @override
  void dispose() {
    _desplazamiento.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: const Color(0x99000000),
      child: Center(
        child: Scrollbar(
          controller: _desplazamiento,
          thumbVisibility: true,
          child: SingleChildScrollView(
            controller: _desplazamiento,
            padding: const EdgeInsets.all(20),
            child: Semantics(
              liveRegion: true,
              child: Container(
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  color: Colores.fondo,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Focus(
                      autofocus: true,
                      child: Semantics(
                        header: true,
                        child: Text(
                          widget.titulo,
                          style: const TextStyle(
                            fontSize: 19,
                            fontWeight: FontWeight.w700,
                            color: Colores.texto,
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 10),
                    Text(
                      widget.texto,
                      style: const TextStyle(fontSize: 16, height: 1.44, color: Colores.texto),
                    ),
                    const SizedBox(height: 12),
                    Boton(texto: 'Entendido', alTocar: widget.alCerrar),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
