import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'tokens.dart';

/// Uygulama teması. Yazı tipleri: Inter (arayüz) + JetBrains Mono (etiket, sayaç).
/// [useGoogleFonts] testlerde false verilir (testte internetten yazı tipi indirilmez).
///
/// NOT (Flutter 3.47): google_fonts 9 yeni `material_ui` paketinin TextTheme tipini kullanıyor; uygulama ise
/// `package:flutter/material.dart` kullanıyor. İki TextTheme tipi uyuşmadığı için google_fonts'un
/// `...TextTheme()` fonksiyonları KULLANILMAZ; yalnız yazı tipi ADI (fontFamily) alınır. TextStyle iki tarafta ortak.
abstract final class BrushlyTheme {
  static bool useGoogleFonts = true;

  static ThemeData light() {
    final base = ThemeData(
      useMaterial3: true,
      fontFamily: useGoogleFonts ? GoogleFonts.inter().fontFamily : null,
      colorScheme: ColorScheme.fromSeed(
        seedColor: BrushlyColors.periwinkle,
        primary: BrushlyColors.ink,
        secondary: BrushlyColors.sun,
        surface: BrushlyColors.mist,
        brightness: Brightness.light,
      ),
      scaffoldBackgroundColor: BrushlyColors.twilight,
    );
    return base.copyWith(
      textTheme: base.textTheme.apply(bodyColor: BrushlyColors.ink, displayColor: BrushlyColors.ink),
    );
  }

  /// Küçük etiketler ve sayaçlar için tek aralıklı yazı.
  static TextStyle mono({double size = 12, Color color = BrushlyColors.inkMuted, double spacing = 2.4}) {
    final style = TextStyle(fontSize: size, color: color, letterSpacing: spacing, fontWeight: FontWeight.w500);
    return useGoogleFonts ? GoogleFonts.jetBrainsMono(textStyle: style) : style;
  }
}
