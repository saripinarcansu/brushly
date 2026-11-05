import 'package:flutter/material.dart';

import '../theme/tokens.dart';

/// Tam ekran yağlıboya "Akşam Gölü" tablosu (assets/images/tuval.jpg). Bütün ekranların arkasında durur.
class PaintBackground extends StatelessWidget {
  const PaintBackground({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        const ColoredBox(color: BrushlyColors.twilight), // görsel yüklenene kadar
        Image.asset(
          'assets/images/tuval.jpg',
          fit: BoxFit.cover,
          alignment: Alignment.topCenter,
          errorBuilder: (_, _, _) => const SizedBox.shrink(),
        ),
        child,
      ],
    );
  }
}
