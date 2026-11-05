import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../core/widgets/glass.dart';
import '../../../core/widgets/paint_background.dart';

/// Ana ekran (tasarım: Ana.dc.html / previews/ana.jpg).
/// Şimdilik sabit örnek veri; Phase 3+'ta sunucudan gelecek.
class HomePage extends StatelessWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.transparent,
      body: PaintBackground(
        child: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 480), // geniş ekranda (Chrome) telefon gibi dursun
              child: const Padding(
                padding: EdgeInsets.fromLTRB(16, 10, 16, 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    _TopBar(),
                    Expanded(child: _Greeting()),
                    _PaintingCredit(),
                    SizedBox(height: 12),
                    _TodayLessonCard(),
                    SizedBox(height: 12),
                    _QuickActions(),
                    SizedBox(height: 12),
                    _BottomTabs(),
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

class _TopBar extends StatelessWidget {
  const _TopBar();

  @override
  Widget build(BuildContext context) {
    return GlassPanel(
      radius: BrushlyRadii.bar,
      padding: const EdgeInsets.fromLTRB(18, 8, 8, 8),
      child: Row(
        children: [
          const Icon(Icons.brush_rounded, color: BrushlyColors.periwinkle, size: 26),
          const SizedBox(width: 10),
          const Flexible(
            child: Text('Brushly',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
          ),
          const Spacer(),
          const GlassPill(
            label: '5 gün',
            filled: true,
            leading: Icon(Icons.local_fire_department_rounded, size: 16, color: BrushlyColors.amber),
          ),
          const SizedBox(width: 10),
          Container(
            width: 44,
            height: 44,
            alignment: Alignment.center,
            decoration: const BoxDecoration(
              shape: BoxShape.circle,
              gradient: LinearGradient(colors: [BrushlyColors.ctaTop, BrushlyColors.ctaBottom], begin: Alignment.topLeft, end: Alignment.bottomRight),
            ),
            child: const Text('C', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: BrushlyColors.ctaText)),
          ),
        ],
      ),
    );
  }
}

class _Greeting extends StatelessWidget {
  const _Greeting();

  @override
  Widget build(BuildContext context) {
    const shadow = [Shadow(color: Color(0x88231D58), blurRadius: 14, offset: Offset(0, 2))];
    return Padding(
      padding: const EdgeInsets.fromLTRB(8, 28, 8, 0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('MERHABA, CANSU', style: BrushlyTheme.mono(size: 13, color: BrushlyColors.butter, spacing: 3)),
          const SizedBox(height: 8),
          const Text(
            'Bugün ne çizmek\nistersin?',
            style: TextStyle(fontSize: 34, height: 1.12, fontWeight: FontWeight.w700, color: BrushlyColors.ivory, shadows: shadow),
          ),
        ],
      ),
    );
  }
}

class _PaintingCredit extends StatelessWidget {
  const _PaintingCredit();

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.centerLeft,
      child: GlassPanel(
        radius: BrushlyRadii.pill,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(width: 8, height: 8, decoration: const BoxDecoration(color: BrushlyColors.sun, shape: BoxShape.circle)),
            const SizedBox(width: 8),
            const Flexible(
              child: Text.rich(
                TextSpan(children: [
                  TextSpan(text: 'Akşam Gölü', style: TextStyle(fontWeight: FontWeight.w600, color: BrushlyColors.ink)),
                  TextSpan(text: ' · Brushly Atölyesi', style: TextStyle(color: BrushlyColors.inkMuted)),
                ]),
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(fontSize: 13),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _TodayLessonCard extends StatelessWidget {
  const _TodayLessonCard();

  @override
  Widget build(BuildContext context) {
    return GlassPanel(
      padding: const EdgeInsets.all(14),
      child: Column(
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const _LessonThumb(),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('BUGÜNÜN DERSİ', style: BrushlyTheme.mono(size: 11, color: BrushlyColors.inkMuted)),
                    const SizedBox(height: 4),
                    const Text('Armut ve Fincan',
                        style: TextStyle(fontSize: 21, fontWeight: FontWeight.w700, color: BrushlyColors.ink)),
                    const SizedBox(height: 8),
                    const Wrap(spacing: 6, runSpacing: 6, children: [
                      GlassPill(label: 'Orta'),
                      GlassPill(label: '7 adım'),
                      GlassPill(label: '~25 dk'),
                    ]),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          Row(
            children: [
              // Dar ekranda "Kurşun kalem" kısalır, düğme her zaman tam görünür.
              const Expanded(
                child: Row(children: [
                  Icon(Icons.auto_awesome_outlined, size: 16, color: BrushlyColors.amber),
                  SizedBox(width: 6),
                  Flexible(
                    child: Text('Kurşun kalem',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(color: BrushlyColors.inkMuted, fontSize: 14)),
                  ),
                ]),
              ),
              const SizedBox(width: 8),
              CtaButton(label: 'Derse başla', onPressed: () => context.go('/lesson/demo')),
            ],
          ),
        ],
      ),
    );
  }
}

/// Ders küçük görseli. Gerçek ders görseli gelene kadar çizilmiş basit bir natürmort.
class _LessonThumb extends StatelessWidget {
  const _LessonThumb();

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(18),
      child: SizedBox(
        width: 84,
        height: 84,
        child: CustomPaint(painter: _StillLifePainter()),
      ),
    );
  }
}

class _StillLifePainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size s) {
    canvas.drawRect(Offset.zero & s, Paint()..color = BrushlyColors.lavender);
    canvas.drawRect(Rect.fromLTWH(0, s.height * .62, s.width, s.height * .38), Paint()..color = const Color(0xFFC7A88A));
    final pear = Path()
      ..moveTo(s.width * .38, s.height * .22)
      ..cubicTo(s.width * .52, s.height * .30, s.width * .62, s.height * .70, s.width * .40, s.height * .82)
      ..cubicTo(s.width * .18, s.height * .80, s.width * .16, s.height * .52, s.width * .38, s.height * .22);
    canvas.drawPath(pear, Paint()..color = const Color(0xFF9DB054));
    canvas.drawCircle(Offset(s.width * .56, s.height * .78), s.width * .07, Paint()..color = BrushlyColors.periwinkle);
    canvas.drawRRect(
      RRect.fromRectAndRadius(Rect.fromLTWH(s.width * .66, s.height * .52, s.width * .2, s.height * .26), const Radius.circular(4)),
      Paint()..color = BrushlyColors.ivory,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _QuickActions extends StatelessWidget {
  const _QuickActions();

  @override
  Widget build(BuildContext context) {
    Widget tile(IconData icon, String label) => Expanded(
          child: GlassPanel(
            padding: const EdgeInsets.symmetric(vertical: 14),
            child: Column(children: [
              Icon(icon, color: BrushlyColors.periwinkle, size: 26),
              const SizedBox(height: 6),
              Text(label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w500, color: BrushlyColors.ink)),
            ]),
          ),
        );
    return Row(children: [
      tile(Icons.photo_camera_outlined, 'Fotoğraf çek'),
      const SizedBox(width: 10),
      tile(Icons.upload_rounded, 'Görsel yükle'),
      const SizedBox(width: 10),
      tile(Icons.grid_view_rounded, 'Kütüphane'),
    ]);
  }
}

class _BottomTabs extends StatelessWidget {
  const _BottomTabs();

  @override
  Widget build(BuildContext context) {
    Widget tab(IconData icon, String label, {bool active = false}) => Expanded(
          child: Container(
            padding: const EdgeInsets.symmetric(vertical: 8),
            decoration: active
                ? BoxDecoration(
                    borderRadius: BorderRadius.circular(BrushlyRadii.pill),
                    gradient: const LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [BrushlyColors.ctaTop, BrushlyColors.ctaMid, BrushlyColors.ctaBottom],
                    ),
                  )
                : null,
            child: Column(children: [
              Icon(icon, size: 24, color: active ? BrushlyColors.ctaText : BrushlyColors.inkMuted),
              const SizedBox(height: 2),
              Text(label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(fontSize: 12, color: active ? BrushlyColors.ctaText : BrushlyColors.inkMuted, fontWeight: FontWeight.w500)),
            ]),
          ),
        );
    return GlassPanel(
      radius: BrushlyRadii.bottomBar,
      padding: const EdgeInsets.all(8),
      child: Row(children: [
        tab(Icons.home_outlined, 'Ana', active: true),
        tab(Icons.grid_view_rounded, 'Kütüphane'),
        tab(Icons.history_rounded, 'Geçmiş'),
        tab(Icons.person_outline_rounded, 'Profil'),
      ]),
    );
  }
}
