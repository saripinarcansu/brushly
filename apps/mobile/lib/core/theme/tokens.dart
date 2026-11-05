// Brushly "Canlı Tuval" v3 tasarım jetonları.
// KAYNAK: repo kökündeki design/tokens.json (tek doğruluk kaynağı). Bir değeri değiştirirsen ikisini birlikte değiştir.
import 'dart:ui' show Color;

/// Renk paleti (STATE Bölüm 6.2). Vurgu rengi YALNIZ sıcak sarı; metin her zaman koyu indigo.
abstract final class BrushlyColors {
  static const ink = Color(0xFF2A2460); // ana metin
  static const ink2 = Color(0xFF38326E); // gövde metin
  static const inkMuted = Color(0xFF6E67A8); // ikincil metin
  static const twilight = Color(0xFF4B4A8C); // zemin / yedek
  static const periwinkle = Color(0xFF7C86C9);
  static const lavender = Color(0xFFA99AD6);
  static const mist = Color(0xFFD6D0F0);
  static const butter = Color(0xFFFFE9A8);
  static const sun = Color(0xFFF6CB62);
  static const amber = Color(0xFFE8AE3C);
  static const pine = Color(0xFF3E6A5A);
  static const ivory = Color(0xFFFFF6E6); // rehber çizgisi

  // Ana düğme (CTA) degradesi ve yazısı
  static const ctaTop = Color(0xFFFFF4C8);
  static const ctaMid = Color(0xFFF9D470);
  static const ctaBottom = Color(0xFFEBB041);
  static const ctaText = Color(0xFF33260A);
}

/// Cam (glassmorphism) değerleri (STATE Bölüm 6.4).
abstract final class BrushlyGlass {
  // Açık cam: çubuklar ve kartlar
  static const lightTop = Color(0x94FFFCF6); // #FFFCF6 · 0.58
  static const lightBottom = Color(0x75EEE8FC); // #EEE8FC · 0.46
  static const lightBorder = Color(0x9EFFFFFF); // beyaz · 0.62
  static const lightBlur = 14.0;
  // Koyu cam: sahne içi haplar, katman seçici
  static const dark = Color(0x80342E74); // #342E74 · 0.50
  static const darkBorder = Color(0x57FFFFFF); // beyaz · 0.34
  static const darkBlur = 10.0;
  static const shadow = Color(0x8C2C246E); // rgba(44,36,110,.55)
}

/// Köşe yarıçapları.
abstract final class BrushlyRadii {
  static const card = 26.0;
  static const bar = 28.0;
  static const bottomBar = 34.0;
  static const pill = 999.0;
}

/// Rehber çizgisi dili (STATE Bölüm 6.5) — Phase 2'de GuidePainter kullanacak.
abstract final class BrushlyGuide {
  static const underStroke = Color(0x9E261E60); // #261E60 · 0.62
  static const underWidth = 3.4;
  static const overStroke = Color(0xFFFFF6E6);
  static const overWidth = 1.3;
  static const dash = [5.0, 6.0];
  static const handleSize = 6.0;
  static const glowRadius = 86.0;
  static const glow = Color(0xFFFFE9A8);
  static const glowOuter = Color(0xFFFFCD5A);
  static const sheenSeconds = 3.6;
  static const drawSeconds = 1.1;
}
