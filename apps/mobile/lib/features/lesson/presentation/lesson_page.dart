import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/tokens.dart';
import '../../../core/widgets/glass.dart';
import '../../../core/widgets/paint_background.dart';

/// Adım ekranı — ŞİMDİLİK YER TUTUCU. Phase 2'de GuidePainter ile gerçek adım ekranına dönüşecek.
class LessonPage extends StatelessWidget {
  const LessonPage({super.key, required this.lessonId});

  final String lessonId;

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
                padding: const EdgeInsets.all(16),
                child: Column(
                  children: [
                    GlassPanel(
                      radius: BrushlyRadii.bar,
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                      child: Row(children: [
                        IconButton(
                          tooltip: 'Geri',
                          icon: const Icon(Icons.arrow_back_rounded, color: BrushlyColors.ink),
                          onPressed: () => context.go('/'),
                        ),
                        const Expanded(
                          child: Text('Armut ve Fincan',
                              style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600, color: BrushlyColors.ink)),
                        ),
                      ]),
                    ),
                    const Spacer(),
                    const GlassPanel(
                      padding: EdgeInsets.all(20),
                      child: Text(
                        'Adım ekranı yakında burada olacak.\nRehber çizgileri, katman seçici ve adım kartı Phase 2\'de geliyor.',
                        textAlign: TextAlign.center,
                        style: TextStyle(fontSize: 15, height: 1.4, color: BrushlyColors.ink2),
                      ),
                    ),
                    const Spacer(),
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
