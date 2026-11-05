import 'package:flutter/material.dart';

import '../theme/app_theme.dart';
import '../theme/tokens.dart';
import 'glass.dart';
import 'paint_background.dart';
import 'tab_bar.dart';

/// Sekme sayfalarının ortak iskeleti: tablo arka planı, cam başlık çubuğu, içerik, alt sekme çubuğu.
class TabPage extends StatelessWidget {
  const TabPage({super.key, required this.tab, required this.title, required this.kicker, required this.child});

  final BrushlyTab tab;
  final String title; // ör. "Kütüphane"
  final String kicker; // küçük üst yazı, ör. "3 DERS"
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: PaintBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480),
              child: Padding(
                padding: const EdgeInsets.fromLTRB(16, 10, 16, 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    GlassPanel(
                      radius: BrushlyRadii.bar,
                      padding: const EdgeInsets.fromLTRB(20, 12, 20, 12),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(kicker, maxLines: 1, overflow: TextOverflow.ellipsis, style: BrushlyTheme.mono(size: 10, spacing: 1.6)),
                          const SizedBox(height: 2),
                          Text(title,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
                        ],
                      ),
                    ),
                    const SizedBox(height: 12),
                    Expanded(child: child),
                    const SizedBox(height: 12),
                    BrushlyTabBar(current: tab),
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

/// Boş durum kartı (ör. "Henüz ders yok").
class EmptyCard extends StatelessWidget {
  const EmptyCard({super.key, required this.icon, required this.title, required this.text, this.action});

  final IconData icon;
  final String title, text;
  final Widget? action;

  @override
  Widget build(BuildContext context) {
    return GlassPanel(
      padding: const EdgeInsets.all(22),
      child: Column(children: [
        Icon(icon, size: 36, color: BrushlyColors.periwinkle),
        const SizedBox(height: 10),
        Text(title,
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
        const SizedBox(height: 6),
        Text(text, textAlign: TextAlign.center, style: const TextStyle(fontSize: 14, height: 1.4, color: BrushlyColors.ink2)),
        if (action != null) ...[const SizedBox(height: 14), action!],
      ]),
    );
  }
}
