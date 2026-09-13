import 'package:flutter/material.dart';

class CyberButton extends StatelessWidget {
  final String label;
  final bool loading;
  final VoidCallback? onPressed;
  final double height;

  /// El tema global fuerza `minimumSize: Size(double.infinity, ...)` en
  /// todo ElevatedButton, para que los botones de formulario ocupen todo
  /// el ancho disponible. Eso rompe cuando este widget se coloca como
  /// hijo no-flexible de un [Row] (le llegan constraints de ancho no
  /// acotado, y pedir "infinito" dentro de "no acotado" es un assert
  /// fatal: "BoxConstraints forces an infinite width"). Pasar
  /// `fullWidth: false` para botones inline dentro de un Row.
  final bool fullWidth;

  const CyberButton({
    super.key,
    required this.label,
    this.loading = false,
    this.onPressed,
    this.height = 52,
    this.fullWidth = true,
  });

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: height,
      child: ElevatedButton(
        onPressed: loading ? null : onPressed,
        style: fullWidth ? null : ElevatedButton.styleFrom(minimumSize: Size.zero),
        child: loading
            ? const SizedBox(
                height: 20,
                width: 20,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                  color: Colors.black,
                ),
              )
            : Text(label),
      ),
    );
  }
}