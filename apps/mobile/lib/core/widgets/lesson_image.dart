import 'package:flutter/material.dart';

import '../theme/tokens.dart';

/// Ders görseli: örnek derslerde uygulama içinden (asset), sunucu derslerinde internetten (http) yüklenir.
class LessonImage extends StatelessWidget {
  const LessonImage(this.path, {super.key, this.fit = BoxFit.cover, this.width, this.height, this.gapless = false});

  final String path;
  final BoxFit fit;
  final double? width, height;
  final bool gapless; // katman değişirken eski görsel yenisi gelene kadar kalsın

  @override
  Widget build(BuildContext context) {
    Widget fallback(BuildContext _, Object _, StackTrace? _) =>
        SizedBox(width: width, height: height, child: const ColoredBox(color: BrushlyColors.lavender));
    if (path.startsWith('http')) {
      return Image.network(path, fit: fit, width: width, height: height, gaplessPlayback: gapless, errorBuilder: fallback);
    }
    return Image.asset(path, fit: fit, width: width, height: height, gaplessPlayback: gapless, errorBuilder: fallback);
  }
}
